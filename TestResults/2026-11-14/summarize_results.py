"""実アプリの PNG 出力を照合し、検証記録とプレビューを作成する。"""

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

# 変更可: このフォルダーの実アプリ出力を比較する。
OUT = Path(__file__).resolve().parent
SCENARIOS = ["baseline", "all-effects", "all-hidden", "CostumeEmbroidery"]


def main():
    # 変更不可: 比較中に画像を補正しない。実際の出力差を隠さないため。
    # Codex 覚書: .dayo の作成だけでは合格とせず、GUI 出力を必須とする。
    images = {}
    for label in SCENARIOS:
        # What: 各シーンから0〜60Fの61枚が出力され、すべて640×360で開ける。
        paths = [OUT / f"{label}{frame:05}.png" for frame in range(61)]
        assert all(path.is_file() for path in paths), label
        images[label] = [Image.open(path).convert("RGB") for path in paths]
        assert all(image.size == (640, 360) for image in images[label]), label

    # What: 消去モーフ1は、全61FでエフェクトなしのRGB画素と完全一致する。
    hidden_equal = all(ImageChops.difference(a, b).getbbox() is None
                       for a, b in zip(images["baseline"], images["all-hidden"]))
    assert hidden_equal
    changed = {}
    for label in ["all-effects", "CostumeEmbroidery"]:
        delta = ImageChops.difference(images["baseline"][53], images[label][53])
        pixels = sum(pixel != (0, 0, 0) for pixel in delta.get_flattened_data())
        changed[label] = {"changed_rgb_pixels_53f": pixels, "bounds_53f": delta.getbbox()}
        # What: 53Fの有効なエフェクトは基準画像と異なる画素を持つ。
        assert pixels > 0
    assert changed["CostumeEmbroidery"]["bounds_53f"] == (409, 89, 472, 149)

    # 図のラベルは余白に描き、アプリの出力画像自体には重ねない。
    font = ImageFont.truetype(r"C:\Windows\Fonts\YuGothM.ttc", 21)
    panels = [("baseline", "基準（エフェクトなし）"), ("all-effects", "7種類すべて ON"),
              ("all-hidden", "7種類すべて 消去=1"), ("CostumeEmbroidery", "袖の刺繍のみ ON")]
    montage = Image.new("RGB", (1280, 800), (20, 25, 32))
    draw = ImageDraw.Draw(montage)
    for index, (label, caption) in enumerate(panels):
        x, y = (index % 2) * 640, (index // 2) * 400
        draw.text((x + 16, y + 8), "53F  " + caption, font=font, fill="white")
        montage.paste(images[label][53], (x, y + 40))
    montage.save(OUT / "comparison-53F.png")

    frames = images["all-effects"]
    durations = [30, 30, 40] * 20 + [30]
    frames[0].save(OUT / "all-effects-preview.gif", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=False)
    # What: 保存したGIFを最後まで復号でき、61Fのプレビューとして読める。
    with Image.open(OUT / "all-effects-preview.gif") as preview:
        assert preview.n_frames == 61
        for frame in range(preview.n_frames):
            preview.seek(frame)
            preview.load()

    report = {
        "date_jst": "2026-11-14", "commit": "4ed67df",
        "application": "MikuMikuDayo 1.30", "renderer": "Subayai",
        "gpu": "NVIDIA GeForce RTX 5060 Ti, 16050 MB VRAM",
        "app_path": r"C:\Program Files (x86)\MikuMikuDayo130\MikuMikuDayo\MikuMikuDayo.exe",
        "frames": {"start": 0, "end": 60, "count_per_scenario": 61},
        "resolution": [640, 360], "samples_per_frame": 1,
        "rendered_scenarios": SCENARIOS, "total_png_frames": 244,
        "hidden_matches_baseline_all_frames": hidden_equal,
        "comparisons": changed,
        "gui_playback": "Pキーで開始。30Fの再生画面、終了後53Fへの復帰を確認。再生中のUIは60.0fpsを表示。",
        "visual_observations": {
            "WristRibbon": "両手の水色と金の光跡を同時ON画面で確認",
            "LowStageFog": "床付近の白い霧を同時ON画面で確認",
            "KiraParticles": "舞台内の星形光粒子を同時ON画面で確認",
            "GoboLight": "床の窓枠状の投影を同時ON画面で確認",
            "StepRipple": "53Fの足元の輪と30F再生中の二重輪を確認",
            "CostumeEmbroidery": "単独ONで袖上の水色模様を確認。53Fは483画素のみ変化",
            "PoseEcho": "以前の位置に残る複数の青いポーズを確認"
        },
        "limits": ["v1.40では未検証", "6作品の単独ONシーンは生成のみ。単独出力は刺繍のみ実施",
                   "同梱シーンと既定値での確認。別モデル・全モーフ・長時間再生は対象外",
                   "アプリからの出力はPNG連番。MP4への符号化は未実施"],
        "evidence": ["comparison-53F.png", "all-effects-preview.gif", "MikuMikuDayo-1.30.log"],
        "scene_sha256": {label: hashlib.sha256((OUT / (label + ".dayo")).read_bytes()).hexdigest()
                          for label in SCENARIOS}
    }
    migration_file = OUT / "scene-path-update.json"
    if migration_file.is_file():
        # 記録済み画像は旧ヘッダーで描画したため、当時のハッシュを上書きしない。
        migration = json.loads(migration_file.read_text(encoding="utf8"))
        report["current_scene_sha256"] = report["scene_sha256"]
        report["scene_sha256"] = {label: migration["scenes"][label + ".dayo"]["original_sha256"]
                                  for label in SCENARIOS}
        report["scene_path_update"] = {"date_jst": migration["date_jst"],
            "manifest": migration_file.name,
            "note": "資産参照と出力先だけを更新。全10シーンのバイナリーのキーフレームは変更なし。"}
    (OUT / "test-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = """MikuMikuDayo 実アプリ検証 2026-11-14 (JST)

環境: Windows / MikuMikuDayo 1.30 / Subayai / NVIDIA GeForce RTX 5060 Ti
対象: リポジトリ 4ed67df の同梱モデル・振り付け・既定エフェクト
方法: 同梱PMX/VMDから作った.dayoをGUIで開き、通常のOutputボタンからPNG連番を出力。
      エフェクト本体・PMX・VMDは変更していません。

確認結果:
- 7種類のエフェクトを読み込み、53Fの実画面で各効果を確認。
- 基準、7種類ON、全消去、刺繍単独の4条件で0〜60Fを640×360へ出力（各61枚、計244枚）。
- 全消去は全61Fで基準画像と全RGB画素が完全一致。
- 刺繍単独の53Fは袖の範囲だけ483画素が変化。
- 全ONで通常の連続再生が終了し、編集位置53Fへ復帰。
- 実アプリログにerror/fail/exception/invalid/warningの記録なし。

見方:
- comparison-53F.png: 4条件の比較画像。
- all-effects-preview.gif: 実アプリが出力した全61枚をまとめたGIF。
- all-effects.dayo: Dayoメニュー「開く」から開ける、7種類ONのテストシーン。
- before-test.dayo: テスト開始前のシーンの退避。
- test-report.json: 画素比較の数値と検証範囲。
- summarize_results.py: 保存済みのPNGを再照合するスクリプト。

範囲: v1.40、別モデル、全モーフ、長時間再生、MP4符号化は未検証。
6作品の単独ONシーンは生成のみで、単独出力を実施したのは刺繍です。
"""
    if migration_file.is_file():
        summary += "\n2026-11-24追記: 同梱.dayoの資産参照を相対パスに更新し、画像保存先は\n"
        summary += "アプリの現在のOutput設定を引き継ぐようにしました。連番出力前に保存先を指定してください。\n"
        summary += "検証画像とキーフレームは変更していません。旧・現シーンのハッシュはscene-path-update.jsonに記録。\n"
    (OUT / "test-report.txt").write_text(summary, encoding="utf-8")
    print(json.dumps({"total_png_frames": 244, "hidden_matches_baseline_all_frames": hidden_equal,
                      "comparisons": changed, "gif_frames": 61}))


if __name__ == "__main__":
    main()
