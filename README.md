# MMDayo Effects

ダンスMV向けの7つのエフェクト。各フォルダ内の同名PMXが操作用モデル、同名の `.fxdayo` がシェーダーです。別の場所で使うときは依存する画像・軌跡・ポーズも含めてフォルダごとコピーしてください。

| フォルダ | 画面で起きること | 主な操作 |
|---|---|---|
| [WristRibbon](WristRibbon/) | 左手に水色、右手に金の光跡が残る | 帯幅・寿命・配色。既定の寿命は8F。振り付けは手首の軌跡表を使う |
| [LowStageFog](LowStageFog/) | 床上の有限の層に霧が流れ、足元・遠方の床から白くなる | 霧の中心と風向の骨、濃度・高さ・風速。風向の骨を中心に重ねると無風 |
| [KiraParticles](KiraParticles/) | 舞台に星形の光が漂う。カメラの手前にあるモデルが奥の粒を隠す | 粒数32〜64、発生範囲・速さ・光量・寒色 |
| [GoboLight](GoboLight/) | ゆっくり回転する窓枠模様を床や壁に投影する | 灯体と照射先の骨、開き角・回転速度・光量 |
| [StepRipple](StepRipple/) | 左右の靴が着地した場所を中心に、水平な床へ二重の輪が広がる | 床原点の骨、半径・寿命・暖色。見本の着地は23Fと50F |
| [CostumeEmbroidery](CostumeEmbroidery/) | 対象の袖の縫い取りに沿って光が走る | 対象番号・位相・光の幅。見本は最初に読み込んだダンサーの左袖 |
| [PoseEcho](PoseEcho/) | 踊り手が次の位置へ動いた後も、過去の形がその場に残る | 寿命・濃さ・暖色。「２コマ」は最初のポーズを省く。見本は15・30・45Fのポーズ |

## 見本を再生する

1. 新規シーンで [DemoDancer.pmx](Example/DemoDancer.pmx) を最初に追加し、そのモデルへ [DemoDance.vmd](Example/DemoDance.vmd) を適用します。次に [DemoStage.pmx](Example/DemoStage.pmx) を追加し、カメラへ [DemoCamera.vmd](Example/DemoCamera.vmd) を適用します。見本の長さは0〜60Fです。
2. 試したいエフェクトのフォルダを開き、そこのPMXを追加します。そのPMXを選択したまま、同じフォルダの `エフェクト名_Sample.vmd` をモーションとして読み込み、0Fから再生します。ダンサーには `DemoDance.vmd` を割り当てます。Windows版MikuMikuDayoはv1.40を対象にしています。深度・法線・モデル番号を記録するレンダラーで試してください。公式配布の Subayai がその一例です。
3. VMD Viewer for MacではHQ Toon・透視投影を選び、設定の「再生 → .fxdayo 動作」をFrameTimeにします。AA・DoF・Bloom・DiffusionをOFFにし、エフェクト読込状況の方式で「原文を実行」を選んで「この原文を試す」を実行します。まず1作ずつ、不透明な見本のシーンで試してください。
4. **53F** では7作すべてに効果があります。エフェクトPMXの表情モーフ「消去」は0で表示、1で消去します。中間値で薄くできます。モーフはVMDにキー登録できます。リボン・光粒子・コマ残しの「移動X/Y/Z」は、重み1で各軸の正方向へ10 PMX単位ずらします。

## エフェクト別のサンプルVMD

全7本が30 fpsの0〜60F（2秒）です。0Fと60Fは消去、途中は各エフェクトの専用キーで演出します。

| サンプルVMD | 再生時の見どころ |
|---|---|
| [WristRibbon_Sample.vmd](WristRibbon/WristRibbon_Sample.vmd) | 手首の帯が太く長くなり、24〜43Fで左右の水色と金が入れ替わる |
| [LowStageFog_Sample.vmd](LowStageFog/LowStageFog_Sample.vmd) | 床の霧が徐々に濃くなり、風向の骨が横から奥へ向きを変える |
| [KiraParticles_Sample.vmd](KiraParticles/KiraParticles_Sample.vmd) | 暖色の光粒子が広がり、38Fで64粒まで増え、寒色に変わる |
| [GoboLight_Sample.vmd](GoboLight/GoboLight_Sample.vmd) | 窓枠の光が回転しながら床を横切り、53Fで奥の壁に向く |
| [StepRipple_Sample.vmd](StepRipple/StepRipple_Sample.vmd) | 23Fの右足に小さな寒色の輪、50Fの左足に大きく広がる暖色の輪が出る |
| [CostumeEmbroidery_Sample.vmd](CostumeEmbroidery/CostumeEmbroidery_Sample.vmd) | 見本ダンサーの左袖を光が走る。中盤で光の帯が太くなり、後半は金色に変わる |
| [PoseEcho_Sample.vmd](PoseEcho/PoseEcho_Sample.vmd) | 15・30・45Fの姿が順に残り、53Fでは過去の3ポーズを同時に見られる |

Viewerの書き出し用レンダラーで、7本とも53FはVMD適用前から画面が変わり、0Fと60Fはエフェクト未添付時と全RGB画素が一致することを確認しました。刺繍は16F・53Fで確認でき、見本カメラの30Fは適用前後で画面差がありません。下の比較画像は各エフェクトの初期設定で撮影したものです。

## 違うモデル・振り付けで使う

霧・光粒子・ゴボは単体で使えます。波紋には水平な床面が必要です。衣装の刺繍は「対象番号」を描画順のモデル番号÷20に設定します（先頭は0、2体目は0.05）。描画順が変わったときは再指定します。対象衣装の面順・UVが違う場合は対応表とマスクを交換してください。

リボン・波紋・コマ残しはPMX/VMDから事前に採取した世界座標を参照します。見本の表は、途中シークでも同じ結果を再現できます。新しい振り付けには、次のコマンドで4作品のデータをまとめて作り直せます。[ベイクツール](tools/bake_motion.py)

Blenderと、その版で動作するMMD Tools拡張を用意し、プロジェクト直下から実行します。`blender` には使用するBlender実行ファイルを指定します。`--output` は新規フォルダです。2026年11月24日の修正確認にはBlender 4.5.3とMMD Tools 4.5.0を使用しました。このMMD Tools版はBlender 5.2.3では読込エラーになるため、5.2を使う場合は対応する拡張版が必要です。

```sh
blender --background --factory-startup --python-exit-code 1 --python tools/bake_motion.py -- \
  --pmx Example/DemoDancer.pmx --vmd Example/DemoDance.vmd \
  --end 60 --poses 15 30 45 --material 左袖 --output MyEffects
```

- 手首の骨名は `--hands 左手首 右手首`、靴底の骨名は `--soles 左足底 右足底` で指定します。ボーンの原点を採取します。波紋は指定した `--floor`（既定0）から0.35単位を超えて上がった足が、0.1単位以下に戻った時点で発生します。シーンの床が0以外なら、エフェクトPMXの「床原点」のYも同じ高さに合わせます。
- `--poses` はVMD時刻の昇順3点です。初版は不透明材質の形状を採取し、単色の残像として描きます。透過テクスチャの切り抜き、ホスト間の物理衣装の一致は対象外です。採取時のモデル配置が基準となります。モデルやモーションを編集した場合は再生成してください。
- `--material` は刺繍の対象材質名です。`--mask` で衣装のUVに合わせた不透明RGB PNGを指定できます。Rは刺繍の被覆、Gは光の進行順です。省略すると同梱のステッチ模様を使います。
- ベイクは指定範囲の各整数VMDフレームを評価します。リボンは隣接2点を補間し、見本の最終Fを過ぎると尾が消えます。コマ残しは指定した3ポーズの形状を保持するため、使用するGPUメモリとシェーダー容量はモデルの面数に応じて増えます。
- VMDから対象モデルのボーンアニメーションが生成されなかった場合は、静止データを出力せずエラーで停止します。モーションの対象モデルとボーン名を確認してください。

## テストシーンを別の場所で使う

[生成スクリプト](TestResults/2026-11-14/build_test_scenes.py)で、利用するMikuMikuDayoとMMD Toolsの配置を指定します。`--app-dir` は実行ファイルがあるフォルダー、`--pmx-module` は拡張内の `core/pmx/__init__.py` です。Pythonとインストール済みのMMD Toolsを使用します。

```powershell
python TestResults/2026-11-14/build_test_scenes.py `
  --app-dir "C:/Apps/MikuMikuDayo" `
  --pmx-module "C:/path/to/mmd_tools/core/pmx/__init__.py"
```

生成される10シーンはモデルを相対パスで参照するため、リポジトリごと別フォルダーへ移動できます。アプリのインストール場所が変わる場合は、移動先の `--app-dir` で再生成してください。画像の保存先はアプリの現在のOutput設定を引き継ぎます。連番出力の前に、各シーンの保存先をOutputの `browse...` で指定します。`--output-dir` でリポジトリ内の別フォルダーにも生成できます。

回帰テストは、`MMD_TOOLS_PMX_MODULE` に上記のPMXモジュールを設定して `python -m unittest discover -s tests -p test_scene_paths.py -v` で実行できます。ベイクの実データテストは、`blender --background --factory-startup --python-exit-code 1 --python tests/test_bake_motion.py -- --mmd-tools-dir "C:/path/to/blender_org"` で実行します。最後のパスには `mmd_tools` フォルダーの親を指定します。

過去のベイク不具合を再現する `TestResults/2026-11-24/probe_baker.py` は、Blenderから `--mmd-tools-dir "C:/path/to/blender_org" --legacy-source "C:/path/to/old_bake_motion.py"` を渡して実行します。旧版のベイクツールは再現用の入力として別途用意します。公開する検証記録では、個人の保存場所を `<USER_PROFILE>`・`<REPOSITORY>` に置き換えています。記録中の旧ハッシュ・コミット番号は当時の検証対象の識別子で、このリポジトリの新しい履歴とは異なります。画像・モーション・キーフレームは変更していません。`python -m unittest discover -s tests -p test_public_metadata.py -v` で、Git管理下のファイルに個人のパスが再混入していないか確認できます。

## 確認した範囲

Apple M2 Maxで、ViewerのPMX読込処理から7作すべての同名シェーダーを検出し、動画書き出し用レンダラーで同梱シーンの53Fを640×360で描画しました。7作ともONで画素が変わり、消去モーフ1の画像はエフェクト未添付の基準画像と全RGB画素が一致しました。同じFを新しい描画セッションで再度描いた結果も一致しました。GUIでの操作、連続再生、完成動画の復号は未検証です。[53Fの比較画像](Example/Effects-53F.png)

Windows向けにはMikuMikuDayo v1.40配布ヘッダーを使って全23段のシェーダーのShader Model 6.6 DXILを生成しました。

2026年11月14日、WindowsのMikuMikuDayo **v1.30 / Subayai / GeForce RTX 5060 Ti** の実アプリで7作を読み込み、53Fの表示と0〜60Fの連続再生を確認しました。基準・7作ON・全消去・刺繍単独の4条件で、各61枚を640×360へPNG連番出力しました。全消去は全61Fで基準と全RGB画素が一致し、刺繍単独の53Fでは袖の範囲だけ483画素が変化しました。[比較画像](TestResults/2026-11-14/comparison-53F.png)・[再生プレビュー](TestResults/2026-11-14/all-effects-preview.gif)・[検証記録](TestResults/2026-11-14/test-report.txt)。v1.40の実アプリ、残る6作の単独出力、別モデル、全モーフ、長時間再生、MP4符号化は未検証です。

Blender 5.2.3とMMD Toolsで同梱のPMX/VMDを読み込み、別フォルダに再ベイクしました。左右の手首各61点、着地2件、袖UVの180点、3ポーズの三角形頂点8,136点を同梱表と照合しました。最大の座標差は0.000007 PMX単位未満です。

## ライセンス

本リポジトリは [MIT License](LICENSE) で公開しています。
