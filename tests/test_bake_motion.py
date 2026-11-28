"""Blender のバックグラウンド実行で、実データのベイクと読込失敗を確認する。"""

import argparse
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    import bpy
except ImportError:
    bpy = None

# 変更可: --mmd-tools-dir に、インストール済み mmd_tools の親フォルダーを渡す。
# 変更不可: 期待するフレームは同梱の DemoDance.vmd に対応しています。
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(bpy is None, "Run these integration tests with Blender.")
class BakeMotionTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.bake = runpy.run_path(str(ROOT / "tools/bake_motion.py"))["bake"]
        self.args = SimpleNamespace(pmx=ROOT / "Example/DemoDancer.pmx",
            vmd=ROOT / "Example/DemoDance.vmd", end=60, poses=[15, 30, 45],
            hands=["左手首", "右手首"], soles=["左足底", "右足底"], floor=0.0, material="左袖")

    def test_demo_motion_moves_hands_and_lands_twice(self):
        # What: 実際の VMD を読み、手首が動き、23Fと50Fで着地する。
        assets, index_count = self.bake(self.args, PMX)
        arm = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
        self.assertIsNotNone(arm.animation_data.action)
        self.assertEqual(index_count, 8136)
        for name in ["LeftHand", "RightHand"]:
            text = assets["WristRibbon"][1].split(name + "[61] = {", 1)[1].split("};", 1)[0]
            points = re.findall(r"float3\(([^)]+)\)", text)
            self.assertEqual(len(points), 61)
            self.assertGreater(len(set(points)), 1)
        contacts = assets["StepRipple"][1]
        self.assertIn("ContactCount = 2;", contacts)
        frames = [int(float(value)) for value in re.findall(r"float4\(([^,]+),", contacts)]
        self.assertEqual(frames, [23, 50])

    def test_finished_without_animation_is_rejected(self):
        # What: 拡張が成功を返しても、モーション未読込なら保存用データを返さない。
        # Codex 覚書: Blender の描画処理は差し替えず、無処理の読込結果だけを再現する。
        operations = SimpleNamespace(object=bpy.ops.object, mmd_tools=SimpleNamespace(
            import_model=bpy.ops.mmd_tools.import_model,
            import_vmd=lambda **kwargs: {"FINISHED"}))
        with patch.dict(self.bake.__globals__, {"bpy": SimpleNamespace(context=bpy.context, ops=operations)}):
            with self.assertRaisesRegex(RuntimeError, "did not create bone animation"):
                self.bake(self.args, PMX)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mmd-tools-dir", required=True, type=Path)
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    # 設定ファイルを保存すると普段の環境が変わるため、このプロセスだけで登録する。
    sys.path.insert(0, str(options.mmd_tools_dir.resolve()))
    import mmd_tools
    from mmd_tools.core import pmx as PMX
    mmd_tools.register()
    outcome = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BakeMotionTests))
    if not outcome.wasSuccessful():
        raise RuntimeError("Bake regression tests failed.")
