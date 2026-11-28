"""Bake an MMD Tools rig into four independent Dayo effect folders.

Run with Blender --background --python-exit-code 1 --python bake_motion.py --
See README.md for PMX units, rest pose, and the intended scope.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

import bpy

# 変更可: モデル・振り付け・床の高さなどはコマンドライン引数で指定します。
# 変更不可: 以下の座標変換と保存形式は、読み込むシェーダーとの対応を保ってください。
# Codex 覚書: MMD Tools が FINISHED を返しても、VMD 読込成功とは限りません。
PROJECT = Path(__file__).resolve().parents[1]


def options():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pmx", required=True, type=Path)
    parser.add_argument("--vmd", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New folder")
    parser.add_argument("--end", type=int, required=True, help="Last VMD frame, inclusive")
    parser.add_argument("--poses", nargs=3, type=int, required=True)
    parser.add_argument("--hands", nargs=2, default=["左手首", "右手首"])
    parser.add_argument("--soles", nargs=2, default=["左足底", "右足底"])
    parser.add_argument("--floor", type=float, default=0)
    parser.add_argument("--material", required=True, help="One opaque PMX material with UVs")
    parser.add_argument("--mask", type=Path, help="Opaque RGB PNG. Red = coverage, green = scan position")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.end < 1 or args.poses != sorted(set(args.poses)) or not all(0 <= f <= args.end for f in args.poses):
        parser.error("Use three distinct increasing pose frames between 0 and --end.")
    args.pmx = args.pmx.resolve(strict=True)
    args.vmd = args.vmd.resolve(strict=True)
    args.output = args.output.resolve()
    if args.output.exists():
        parser.error("--output must be a new folder.")
    return args


def register_tools():
    if not hasattr(bpy.types.Object, "mmd_type"):
        bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.mmd_tools")
    if not hasattr(bpy.types.Object, "mmd_type"):
        raise RuntimeError("Enable the MMD Tools Blender extension.")
    from bl_ext.blender_org.mmd_tools.core import pmx
    return pmx


def point(p):
    # MMD Tools imports at scale=1, in Blender X,Z,Y component order.
    return (p.x, p.z, p.y)


def number(value):
    if not math.isfinite(value):
        raise ValueError("Non-finite coordinate in evaluated model.")
    return format(value, ".8g")


def table(kind, name, values):
    def literal(value):
        if isinstance(value, tuple):
            return kind + "(" + ", ".join(map(number, value)) + ")"
        return number(value)
    body = [", ".join(map(literal, values[i:i + 4])) for i in range(0, len(values), 4)]
    return f"static const {kind} {name}[{len(values)}] = {{\n    " + ",\n    ".join(body) + "\n};\n"


def bake(args, pmx):
    paths = args.pmx.resolve(), args.vmd.resolve()
    disk_model = pmx.load(str(paths[0]))
    bpy.context.scene.frame_set(0)
    status = bpy.ops.mmd_tools.import_model(filepath=str(paths[0]), scale=1, clean_model=False,
        remove_doubles=False, fix_bone_order=False, rename_bones=False, log_level="WARNING")
    if status != {"FINISHED"}:
        raise RuntimeError("PMX import failed.")
    arm, = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    mesh, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.parent == arm
             and len(obj.data.vertices) == len(disk_model.vertices)]
    root = arm.parent
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    # filepath だけでは一覧を処理する版の MMD Tools が何も読まないため、両方指定する。
    status = bpy.ops.mmd_tools.import_vmd(filepath=str(paths[1]),
        directory=str(paths[1].parent), files=[{"name": paths[1].name}],
        scale=1, margin=0, bone_mapper="PMX", log_level="WARNING")
    # 成功という戻り値だけを信用すると、静止データを正常な振り付けとして保存してしまう。
    if status != {"FINISHED"} or not arm.animation_data or not arm.animation_data.action:
        raise RuntimeError("VMD import did not create bone animation. Check the VMD and model bone names.")
    bones = {b.mmd_bone.name_j or b.name: b.name for b in arm.pose.bones}
    for name in args.hands + args.soles:
        if name not in bones:
            raise ValueError(f"Missing PMX bone: {name}")
    ranges = []
    first = 0
    for mat in disk_model.materials:
        count = mat.vertex_count // 3
        if mat.name == args.material:
            ranges.append((first, count))
        first += count
    if len(ranges) != 1 or not ranges[0][1]:
        raise ValueError("Choose one nonempty PMX material by its unique Japanese name.")
    first, count = ranges[0]
    faces = [tuple(reversed(tri)) for tri in disk_model.faces]
    # The silhouette baker supports opaque, untextured coverage only. It has
    # no alpha-test stage. Honor hidden materials; report the scope in the guide.
    echo_faces = []
    cursor = 0
    for material in disk_model.materials:
        end = cursor + material.vertex_count // 3
        if material.diffuse[3] >= .999:
            echo_faces.extend(faces[cursor:end])
        cursor = end
    if not echo_faces:
        raise ValueError("No opaque triangles for PoseEcho.")
    pose_ids = sorted({i for tri in echo_faces for i in tri})
    lookup = {vi: i for i, vi in enumerate(pose_ids)}
    echo_faces = [tuple(lookup[i] for i in tri) for tri in echo_faces]
    uv = [tuple(disk_model.vertices[i].uv) for tri in faces[first:first+count] for i in tri]
    tracks = [[], []]
    contacts, pose_vertices, airborne = [], [], [False, False]
    for f in range(args.end + 1):
        bpy.context.scene.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        rig = arm.evaluated_get(graph)
        def sample(name):
            return point(rig.matrix_world @ rig.pose.bones[bones[name]].head)
        for i, name in enumerate(args.hands):
            tracks[i].append(sample(name))
        for i, name in enumerate(args.soles):
            x,y,z = sample(name)
            height = y - args.floor
            if height > .35:
                airborne[i] = True
            elif height <= .1 and airborne[i]:
                contacts.append((f,x,z,1 if i==0 else -1))
                airborne[i] = False
        if f in args.poses:
            obj = mesh.evaluated_get(graph)
            evaluated = obj.to_mesh()
            try:
                if len(evaluated.vertices) != len(disk_model.vertices):
                    raise ValueError("A modifier changed the PMX vertex topology.")
                pose_vertices.extend(point(obj.matrix_world @ evaluated.vertices[i].co) for i in pose_ids)
            finally:
                obj.to_mesh_clear()
    wrist = f"static const int TrackFrames = {args.end + 1};\n"
    wrist += table("float3", "LeftHand", tracks[0]) + table("float3", "RightHand", tracks[1])
    steps = f"static const int ContactCount = {len(contacts)};\n" + table("float4","Contacts",contacts or [(0,0,0,0)])
    pose = f"static const uint PoseFaceCount = {len(echo_faces)};\nstatic const uint PoseVertices = {len(pose_ids)};\n"
    pose += table("uint3","EchoFaces",echo_faces) + table("float","EchoFrames",args.poses) + table("float3","EchoVertices",pose_vertices)
    sleeve = f"static const uint FirstSleeveFace = {first};\nstatic const uint SleeveFaceCount = {count};\n" + table("float2","SleeveUV",uv)
    return {"WristRibbon":("WristTrack.hlsli",wrist), "StepRipple":("Contacts.hlsli",steps),
            "PoseEcho":("EchoMeshes.hlsli",pose), "CostumeEmbroidery":("SleeveUV.hlsli",sleeve)}, len(echo_faces)*9


def main():
    args = options()
    # Use an empty startup scene; all output is written together to a fresh directory.
    if not bpy.app.background:
        raise RuntimeError("Run the baker in a separate Blender background process.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets, index_count = bake(args, register_tools())
    out = args.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        new = Path(tmp) / "effects"
        for effect, (filename, content) in assets.items():
            dest = new / effect
            shutil.copytree(PROJECT/effect, dest)
            (dest/filename).write_text(content, encoding="utf-8")
        if args.mask:
            shutil.copyfile(args.mask, new/"CostumeEmbroidery"/"SleeveMask.png")
        shader = new/"PoseEcho"/"PoseEcho.fxdayo"
        pre, tail = shader.read_text(encoding="utf-8").split("[YRZFX]",1)
        definition, hlsl = tail.split("[HLSL]",1)
        data = json.loads(definition)
        fx = data["fx"]
        next(b for b in fx["buffers"] if b["name"]=="DrawIndices")["size"]["width"] = index_count
        next(p for p in fx["passes"] if p["name"]=="Indices")["outputSize"]["width"] = index_count
        shader.write_text(pre+"[YRZFX]\n"+json.dumps(data,ensure_ascii=False,indent=2)+"\n[HLSL]"+hlsl,encoding="utf-8")
        if out.exists():
            raise FileExistsError(out)
        new.rename(out)
    print("Baked four effect folders into",out)


if __name__ == "__main__":
    main()
