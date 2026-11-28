"""公開するファイルへ個人の保存場所を再び含めていないことを確認する。"""

from pathlib import Path
import re
import subprocess
import unittest

# 変更可: 公開対象の管理方針が変わる場合は、検出するパスの種類を見直す。
# 変更不可: 検出値は失敗メッセージに出さない。確認ログからの再公開を防ぐため。
# Codex 覚書: ファイル名の除外ではなく、Git管理下のバイナリーも検査する。
ROOT = Path(__file__).resolve().parents[1]
LOCAL_PATH = re.compile(
    r"(?i)(?:[a-z]:[\\/]+(?:users|projects)[\\/]+|/(?:Users|home)/[^/\s]+/)"
)


class PublicMetadataTests(unittest.TestCase):
    def test_tracked_files_do_not_contain_personal_paths(self):
        # What: ソース・ログ・シーンなどの公開対象に個人の配置が含まれない。
        filenames = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT
        ).decode("utf8").split("\0")
        for filename in filter(None, filenames):
            with self.subTest(file=filename):
                data = (ROOT / filename).read_bytes()
                for encoding in ("utf8", "utf-16-le", "utf-16-be", "cp932"):
                    self.assertFalse(
                        bool(LOCAL_PATH.search(data.decode(encoding, errors="ignore"))),
                        "公開対象にローカル環境のパスが含まれています。",
                    )


if __name__ == "__main__":
    unittest.main()
