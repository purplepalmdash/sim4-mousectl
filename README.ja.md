# sims4-mousectl

Linux で **SteelSeries「The Sims 4 Gaming Mouse」**（USB `1038:1386`）の RGB ライティング、CPI、
ポーリングレートを制御するツールです。CLI `sims4-mousectl`、SteelSeries Engine 3.2.6 の
「The Sims 4 Config」画面を模したグラフィカルパネル `sims4-mouse-panel`、常駐トレイアイコンの
`sims4-mouse-tray` で構成されます。Wine もベンダー製ソフトも不要、サードパーティ製の Python
パッケージも使いません。

**言語：** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · **日本語** · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## 機能

* **グラフィカルパネル `sims4-mouse-panel`**（または `sims4-mousectl gui`）— ローカル `127.0.0.1` で
  開く Web UI。[SteelSeries Engine 3.2.6 のマウス設定画面](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html)
  に合わせた構成：
  * 左側 **CONFIGURATIONS**（プロファイルの新規作成・切替・削除。`~/.config/sims4-mousectl/panel.json` に保存）；
  * **ACTIONS** ボタン一覧と、オリジナル SVG のマウス図（**B1–B5 / LED** ホットスポット、`TOP / LEFT` 表示切替）；
  * LED をクリックすると開く **Lighting** ダイアログ：カラーピッカー（彩度・明度＋色相）、R/G/B、16 進、
    履歴 9 色、明るさ（低・中・高、ソフトウェア補正）、エフェクト **Steady 常時点灯**／
    **Color Shift カラーシフト**（Aurora・Ember・Ocean・Spectrum・Custom の 5 プリセット）／
    **Off 消灯**；
  * 右側 **CPI** ダイヤル（400 / 800 / 1200 / 1600。リング、矢印、方向キーで切替）と **POLLING RATE**
    波形＋3 段スライダー（125 / 250 / 500 Hz）；
  * 下部 **CONFIGS**、**LIVE PREVIEW ON/OFF**（変更の一時保留）、**RECONNECT**、**REVERT**、**SAVE**
    （SAVE で現在色をフラッシュに保存、REVERT で最後に保存した設定へ復元）。
* **常駐トレイアイコン `sims4-mouse-tray`**（GTK3 + Ayatana AppIndicator）：コントロールパネルを開く、
  状態表示（`接続済み · fw 1.50`／`デバイスはオフライン`）、**Quick Lighting**（赤・Sims グリーン・青の常時点灯、
  カラーシフトのプリセット、消灯）、**Start on Login**（`~/.config/autostart/sims4-mouse-tray.desktop` を作成）、
  **Quit**（サーバーと配信を停止して終了）。二重起動時は既存の URL を再利用します。
* **CLI `sims4-mousectl`**：`color`、`off`、`preset`（`aurora`/`ember`/`ocean`/`spectrum`）、`shift`、
  `breathe`、`rainbow`、`save`、`info`、`list`、`gui`。udev ルールと `install.sh` も同梱。
* **多言語**：UI とトレイは English / 简体中文 / 繁體中文 / 日本語 に対応（ブラウザ・システム言語の自動判定、
  タイトルバーの言語メニュー、`?lang=ja` や `--lang ja` で指定可能）。README は 9 言語（上部のリンク参照）。

> マウスのファームウェアは「常時点灯の色」しか扱えないため、アニメーションはすべてホストから毎秒 10 フレームで
> 配信します（Windows の SteelSeries Engine と同じ方式）。パネル／CLI を終了すると LED は最後の色で止まります。
> ボタンの再割り当てとマクロは Windows ドライバー側の機能のため**未実装**です（Linux では `input-remapper` などを使用）。

## インストール

必要条件：`hidraw` のある Linux（一般的なディストリビューション）と Python ≥ 3.10（標準ライブラリのみ）。

**方法 1：`.deb` パッケージ**（[GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases) から取得）：

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

`/usr/bin/sims4-mousectl`、`sims4-mouse-panel`、`sims4-mouse-tray`、Python パッケージ
（`/usr/lib/sims4-mousectl`）、udev ルール、2 つのデスクトップエントリ（Sims 4 Mouse Panel／Sims 4 Mouse Tray）、
アイコン、ドキュメントをインストールします（トレイ用に `Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1`）。
削除は `sudo apt remove sims4-mousectl`。

**方法 2：ソースから**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # udev ルール + 3 つのランチャー + デスクトップエントリ 2 つとアイコン
sims4-mousectl info
```

チェックアウトから直接実行することもできます：`./bin/sims4-mousectl --help`、`./bin/sims4-mouse-panel`、
`./bin/sims4-mouse-tray`。マウスを挿したままなら一度抜き差ししてください。`sudo ./install.sh --uninstall` で削除できます。

## 起動方法

インストール後、アプリケーションメニューに 2 つの項目が追加されます（Super キーで「Sims 4」と検索、
右クリックでドック／タスクバーに固定可能）：

* **Sims 4 Mouse Panel**（Sims 4 マウスパネル）：パネルをブラウザで開き、トレイアイコンも常駐させます；
* **Sims 4 Mouse Tray**（Sims 4 マウス トレイ）：トレイアイコンのみ起動します。

```sh
sims4-mouse-panel                   # パネルを開く（--tray でトレイ常駐）
sims4-mouse-tray                    # トレイアイコンのみ（システム言語を使用）
sims4-mouse-panel --lang ja         # 表示言語を指定
sims4-mousectl --help               # CLI のヘルプ
```

## CLI の例

```sh
sims4-mousectl color '#19ff00'           # Sims グリーンで常時点灯
sims4-mousectl color red --save          # フラッシュにも保存（再接続後も維持）
sims4-mousectl preset spectrum           # レインボーパルス（Ctrl-C で停止）
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

`/dev/hidraw*` への書き込み権限が必要です。`permission denied` の場合はマウスを抜き差しするか `install.sh`
（または .deb）を実行するか、一時的に `sudo` を付けて実行してください。

## ドキュメント

* README：[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · **日本語** · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)
* 実装メモ：[docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* 技術リファレンス（プロトコル、スレッド、HTTP セキュリティ、パッケージング）：[docs/TECHNICAL.md](docs/TECHNICAL.md)
* テスト（単体 106 件、UI スモーク 42 チェック、usbmon 実機検証 11 チェック）：[docs/TESTING.md](docs/TESTING.md)
* プロトコル解析記録：[docs/protocol.md](docs/protocol.md)
* リリースとパッケージング：[docs/RELEASE.md](docs/RELEASE.md) · 変更履歴：[CHANGELOG.md](CHANGELOG.md) · 進捗：[PROGRESS.md](PROGRESS.md) · コントリビュート：[CONTRIBUTING.md](CONTRIBUTING.md)

実機（ファームウェア 1.50）で検証済み：常時点灯、27 秒のエフェクト実演の目視確認、`--save` の再接続保持、
Color Shift の 100 ms 配信、SAVE のフラッシュ書き込み。ポーリング 125 Hz の実測は 124.4 Hz（CPI と
250/500 Hz はディスクリプタ由来で、独立測定は今後の課題）。UI は English / 简体中文 / 繁體中文 / 日本語 に対応、
README は 9 言語です。

## 制限事項

* ボタン再割り当て・マクロは未実装です（ACTIONS と B1–B5 は外観の再現のみ）。
* アニメーションはホストから 10 fps で配信され、終了すると止まります。明るさはソフトウェアによる RGB 補正です。
* トレイには StatusNotifierWatcher（GNOME の AppIndicator 拡張や KDE）が必要です。GTK ライブラリが無い場合は
  ブラウザパネルへ自動的に切り替わります。
* 対象デバイスは `1038:1386` のみです。

## ライセンスと免責

非公式のコミュニティプロジェクトであり、SteelSeries や EA とは提携・承認関係はありません。
「SteelSeries」「The Sims 4」は各社の商標です。ベンダー製のバイナリ・ファームウェア・UI 素材は含みません
（マウス図とアイコンはオリジナルの SVG です）。[MIT](LICENSE) ライセンス。

> AI生成