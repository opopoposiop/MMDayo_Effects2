"""生成したシーンを別フォルダーへ移し、参照先が移動先になることを確認する。"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

# 変更可: MMD_TOOLS_PMX_MODULE に MMD Tools の core/pmx/__init__.py を指定する。
# 変更不可: コピーする見本資産は、生成スクリプトが必要とする入力です。
ROOT = Path(__file__).resolve().parents[1]
SCENES = Path("TestResults/2026-11-14")
EFFECTS = ["WristRibbon", "LowStageFog", "KiraParticles", "GoboLight", "StepRipple", "CostumeEmbroidery", "PoseEcho"]


def read_scene(path):
    metadata, binary = path.read_bytes().split(b"[BinaryDayo]\n", 1)
    return json.loads(metadata.split(b"\n", 1)[1])["MikuMikuDayo"], binary


class ScenePathTests(unittest.TestCase):
    def setUp(self):
        self.pmx_module = os.environ.get("MMD_TOOLS_PMX_MODULE")
        if not self.pmx_module:
            self.skipTest("Set MMD_TOOLS_PMX_MODULE to run scene generation tests.")
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.project = self.workspace / "移動前 MMD"
        inputs = [SCENES / "build_test_scenes.py", SCENES / "before-test.dayo"]
        inputs += list(Path("Example") / name for name in ["DemoDancer.pmx", "DemoStage.pmx", "DemoDance.vmd", "DemoCamera.vmd"])
        inputs += [Path(effect) / (effect + ".pmx") for effect in EFFECTS]
        for relative in inputs:
            destination = self.project / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        self.app = self.workspace / "別のアプリ配置"
        (self.app / "renderer").mkdir(parents=True)
        # ファイル内容の実行ではなく、明示した配置の参照だけを確認するための空ファイル。
        for name in ["Subayai.fxdayo", "colorbar.fxdayo"]:
            (self.app / "renderer" / name).touch()

    def generate(self, app=None, output=None):
        # Windows の標準文字コードが違っても、日本語パスを含む失敗理由を読める。
        command = [sys.executable, "-X", "utf8", "-B", str(self.project / SCENES / "build_test_scenes.py"),
                   "--app-dir", str(app or self.app), "--pmx-module", self.pmx_module]
        if output:
            command.extend(["--output-dir", str(output)])
        return subprocess.run(command, capture_output=True, text=True, encoding="utf8")

    def test_models_follow_repository_after_move(self):
        # What: 元の配置が残っていても、全10シーンが移動後のモデルを参照する。
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        moved = self.workspace / "移動後 MMD"
        shutil.copytree(self.project, moved)
        paths = [path for path in (moved / SCENES).glob("*.dayo") if path.name != "before-test.dayo"]
        self.assertEqual(len(paths), 10)
        for path in paths:
            metadata, binary = read_scene(path)
            self.assertFalse(Path(metadata["assetPath"]).is_absolute())
            self.assertEqual(metadata["editor"]["outputFile"], "")
            for model in metadata["models"]:
                actual = (path.parent / metadata["assetPath"] / model["filename"]).resolve()
                expected = moved / model["filename"]
                self.assertEqual(actual, expected.resolve())
                self.assertTrue(actual.is_file())
            self.assertEqual(binary, read_scene(self.project / SCENES / path.name)[1])

    def test_app_and_nested_output_directory_are_configurable(self):
        # What: 指定したアプリ配置を使い、保存先の深さが変わってもモデルを解決できる。
        output = self.project / "別の保存先" / "さらに深い場所"
        result = self.generate(output=output)
        self.assertEqual(result.returncode, 0, result.stderr)
        metadata, _ = read_scene(output / "all-effects.dayo")
        for fx in metadata["fxinfo"]:
            self.assertTrue(Path(fx["filename"]).is_relative_to(self.app))
            self.assertTrue(Path(fx["filename"]).is_file())
        for model in metadata["models"]:
            self.assertEqual((output / metadata["assetPath"] / model["filename"]).resolve(),
                             (self.project / model["filename"]).resolve())

    def test_missing_renderer_is_reported_before_writing_scenes(self):
        # What: 誤ったアプリ配置では、使用できないシーンを作らず明確に失敗する。
        result = self.generate(app=self.workspace / "存在しないアプリ")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Required file not found", result.stderr)
        self.assertFalse((self.project / SCENES / "all-effects.dayo").exists())


if __name__ == "__main__":
    unittest.main()
