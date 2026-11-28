"""確認用: インストール済み拡張を一時読み込みし、ベイク結果だけを検査する。"""

import argparse
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

# 変更可: --mmd-tools-dir に mmd_tools フォルダーの親を指定する。
# 変更可: --legacy-source に、再現対象となる旧版 bake_motion.py を指定する。
# 個人の配置をソースに書くと公開時に残るため、実行時の入力だけで受け取る。
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mmd-tools-dir", required=True, type=Path,
    help="インストール済み mmd_tools フォルダーの親")
parser.add_argument("--legacy-source", required=True, type=Path,
    help="再現対象の旧版 bake_motion.py（別途用意する入力ファイル）")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
options = parser.parse_args(argv)
EXTENSION_REPO = options.mmd_tools_dir.resolve()
if not (EXTENSION_REPO / "mmd_tools" / "__init__.py").is_file():
    parser.error("mmd_tools/__init__.py was not found in --mmd-tools-dir.")

if not options.legacy_source.is_file():
    parser.error("The --legacy-source input file was not found.")

import bpy

ROOT = Path(__file__).resolve().parents[2]

# 変更不可: 元の拡張や環境設定は保存しない。確認のために常設設定を変えない。
# Codex 覚書: register_tools の環境依存の検索だけを補い、bake 本体は原文を呼ぶ。
sys.path.insert(0, str(EXTENSION_REPO))
import mmd_tools
from mmd_tools.core import pmx

mmd_tools.register()
bpy.ops.wm.read_factory_settings(use_empty=True)
# 変更不可: 対照条件には現在の修正済み tools/bake_motion.py を使う。
# Codex 覚書: 初回コミットの内容は公開先ごとに異なるため、履歴から旧版を取得しない。
# 修正前のコードを同梱せず、再現対象を明示した入力ファイルとして読む。
old_source = options.legacy_source.read_text(encoding="utf8")
module = {"__file__": str(ROOT / "tools/bake_motion.py"), "__name__": "audit_baker"}
exec(compile(old_source, str(ROOT / "tools/bake_motion.py"), "exec"), module)
args = SimpleNamespace(pmx=ROOT / "Example/DemoDancer.pmx", vmd=ROOT / "Example/DemoDance.vmd",
    end=60, poses=[15, 30, 45], hands=["左手首", "右手首"], soles=["左足底", "右足底"],
    floor=0.0, material="左袖")
assets, count = module["bake"](args, pmx)
for effect, (name, content) in assets.items():
    (Path(__file__).parent / ("rebaked-" + name)).write_text(content, encoding="utf8")

# What: 通常の見本で4種類の表が生成され、着地は23Fと50Fになる。
summary = {"blender": bpy.app.version_string, "mmd_tools": mmd_tools.MMD_TOOLS_VERSION,
           "index_count": count, "contacts": assets["StepRipple"][1], "fps": bpy.context.scene.render.fps,
           "current_frame": bpy.context.scene.frame_current}
summary["animation"] = [{"object": obj.name,
    "action": obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
    "slot": str(obj.animation_data.action_slot) if obj.animation_data else None}
    for obj in bpy.context.scene.objects if obj.type in {"ARMATURE", "EMPTY", "MESH"}]

# What: 現在の修正版ではVMDが読み込まれ、着地が2件になる。
control = runpy.run_path(str(ROOT / "tools/bake_motion.py"), run_name="audit_control")
bpy.ops.wm.read_factory_settings(use_empty=True)
control_assets, control_count = control["bake"](args, pmx)
for effect, (name, content) in control_assets.items():
    (Path(__file__).parent / ("control-" + name)).write_text(content, encoding="utf8")
summary["control"] = {"index_count": control_count, "contacts": control_assets["StepRipple"][1],
    "armature_action": next(obj.animation_data.action.name for obj in bpy.context.scene.objects
        if obj.type == "ARMATURE" and obj.animation_data and obj.animation_data.action)}
# What: 引数指定による未読込を再現し、対照条件でだけ着地2件を得る。
assert "ContactCount = 0;" in summary["contacts"]
assert all(item["action"] is None for item in summary["animation"])
assert "ContactCount = 2;" in summary["control"]["contacts"]
(Path(__file__).parent / "baker-probe.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
print("BAKER_PROBE", json.dumps(summary, ensure_ascii=True))
