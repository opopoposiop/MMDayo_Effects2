"""実アプリで比較するため、同梱 PMX/VMD から .dayo 見本を作成する。"""

import argparse
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import struct

# 変更可: アプリと MMD Tools の配置は --app-dir / --pmx-module で指定する。
# 保存先を変えるときは --output-dir に、このリポジトリ内のフォルダーを指定する。
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
EFFECTS = ["WristRibbon", "LowStageFog", "KiraParticles", "GoboLight", "StepRipple", "CostumeEmbroidery", "PoseEcho"]

# 変更不可: 以下は配布版 src/saveDayo.h のバイナリ形式に対応する。
# Codex 覚書: ソース資産は変更せず、アプリの通常ロードで検証する。
# バイト列を文字列に直して連結しない。日本語名と浮動小数点が壊れるため。
def pack(fmt, *values):
    return struct.pack("<" + fmt, *values)


def string(value):
    data = value.encode("utf-8")
    return pack("i", len(data)) + data


def header(name, camera=False):
    return b"VMDAYO!\0" + pack("ii", 3, int(camera)) + string(name) + pack("ii", 0, 0)


def read_vmd(path):
    stream = io.BytesIO(path.read_bytes())
    assert stream.read(30).startswith(b"Vocaloid Motion Data 0002")
    stream.read(20)
    def count():
        return struct.unpack("<I", stream.read(4))[0]
    motions = []
    for _ in range(count()):
        name = stream.read(15).split(b"\0")[0].decode("cp932")
        transform = stream.read(32)
        curve = stream.read(64)
        # VMD の行列順を Dayo の軸ごとの制御点順へ並べ替える。
        curves = bytes(curve[axis + 4 * point] for axis in range(4) for point in range(4))
        motions.append(string(name) + transform + curves + b"\1" + bytes(4))
    morphs = []
    for _ in range(count()):
        name = stream.read(15).split(b"\0")[0].decode("cp932")
        morphs.append(string(name) + stream.read(8))
    cameras = []
    for _ in range(count()):
        transform = stream.read(32)
        curves = stream.read(24)
        angle, perspective = struct.unpack("<IB", stream.read(5))
        cameras.append(transform + curves + pack("fBii", float(angle), 1 - perspective, -1, -1) + string("") + bytes(6))
    # 同梱 VMD のみを対象とし、未対応の照明キー等を黙って捨てない。
    assert not any(stream.read()), "見本以外の VMD には形式拡張が必要です"
    return motions, morphs, cameras


def section(items):
    return pack("i", len(items)) + b"".join(items)


def model_keys(model, vmd=None, hidden=False):
    motions, morphs, cameras = vmd or ([], [], [])
    morphs = list(morphs)
    if hidden:
        morphs.append(string("消去") + pack("if", 0, 1.0))
    # 空のモデルにも表示キーを入れ、表示状態を明示する。
    shown = pack("iBii", 0, 1, 0, 0)
    return (header(model.name) + section(motions) + section(morphs) + section(cameras)
            + section([]) + section([]) + section([shown]) + section([]))


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-dir", required=True, type=Path,
        help="MikuMikuDayo.exe があるフォルダー")
    parser.add_argument("--pmx-module", required=True, type=Path,
        help="MMD Tools の core/pmx/__init__.py")
    parser.add_argument("--output-dir", type=Path, default=OUT,
        help="シーンの保存先（リポジトリ内。既定はこのスクリプトのフォルダー）")
    args = parser.parse_args(argv)
    args.app_dir = args.app_dir.resolve()
    args.pmx_module = args.pmx_module.resolve()
    args.output_dir = args.output_dir.resolve()
    for resource in [args.pmx_module, args.app_dir / "renderer/Subayai.fxdayo",
                     args.app_dir / "renderer/colorbar.fxdayo"]:
        if not resource.is_file():
            parser.error(f"Required file not found: {resource}")
    try:
        args.output_dir.relative_to(ROOT)
    except ValueError:
        parser.error("--output-dir must be inside this repository so the scenes move with their assets.")
    return args


def build_scenes(project, output, app, pmx_module):
    spec = importlib.util.spec_from_file_location("fixture_pmx", pmx_module)
    pmx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pmx)
    original = (OUT / "before-test.dayo").read_bytes()
    text_part, binary = original.split(b"[BinaryDayo]", 1)
    template = json.loads(text_part.split(b"\n", 1)[1])
    # 元のシーンの照明・影・重力キーは保存形式どおりに保持する。
    camera_binary = binary.lstrip(b"\r\n")
    assert camera_binary.startswith(b"VMDAYO!\0") and len(camera_binary) == 212
    camera_vmd = read_vmd(project / "Example/DemoCamera.vmd")
    # 元カメラの79バイトを見本 VMD に置き換え、照明以降をそのまま付ける。
    camera_binary = header("Camera/Light", True) + section([]) + section([]) + section(camera_vmd[2]) + camera_binary[131:]
    dance = read_vmd(project / "Example/DemoDance.vmd")
    paths = [project / "Example/DemoDancer.pmx", project / "Example/DemoStage.pmx"]
    paths += [project / effect / (effect + ".pmx") for effect in EFFECTS]
    loaded = {path: pmx.load(str(path)) for path in paths}
    scenarios = {"baseline": [], **{effect: [effect] for effect in EFFECTS}, "all-effects": EFFECTS, "all-hidden": EFFECTS}
    output.mkdir(parents=True, exist_ok=True)
    for label, effects in scenarios.items():
        document = copy.deepcopy(template)
        dayo = document["MikuMikuDayo"]
        # 絶対パスでは元の配置を読み続けるため、シーンからの相対位置を保存する。
        dayo["assetPath"] = Path(os.path.relpath(project, output)).as_posix()
        dayo["editor"].update(frame=53, animationEnd=60, recordStart=0, recordEnd=60,
            outputWidth=640, outputHeight=360, samplesPerFrame=1, accumulate=False,
            alwaysSolve=True, screenBMPMode=0, outputFile="")
        # 空の出力先はホストの現在の設定を引き継ぐ。作成者の保存先には書き出さない。
        # アプリはリポジトリと別に配置されるので、利用者が指定した配置を使う。
        for fx in dayo["fxinfo"]:
            if fx["id"] in {-1, -2}:
                filename = "Subayai.fxdayo" if fx["id"] == -1 else "colorbar.fxdayo"
                fx["filename"] = str(app / "renderer" / filename)
        chosen = paths[:2] + [project / effect / (effect + ".pmx") for effect in effects]
        dayo["models"] = []
        model_binary = []
        for index, path in enumerate(chosen):
            model = loaded[path]
            entry = {"id": index, "filename": path.relative_to(project).as_posix(),
                     "bones": [item.name for item in model.bones],
                     "morphs": [item.name for item in model.morphs],
                     "materials": [item.name for item in model.materials]}
            if index == 0:
                entry["cereal_class_version"] = 3
            dayo["models"].append(entry)
            model_binary.append(model_keys(model, dance if index == 0 else None, label == "all-hidden" and index >= 2))
        content = b"[MikuMikuDayo]\n" + json.dumps(document, ensure_ascii=False, indent=2).encode("utf-8")
        content += b"\n[BinaryDayo]\n" + camera_binary + b"".join(model_binary)
        (output / (label + ".dayo")).write_bytes(content)
    return {"scenes": list(scenarios), "bone_keys": len(dance[0]), "camera_keys": len(camera_vmd[2])}


def main(argv=None):
    args = options(argv)
    print(json.dumps(build_scenes(ROOT, args.output_dir, args.app_dir, args.pmx_module)))


if __name__ == "__main__":
    main()
