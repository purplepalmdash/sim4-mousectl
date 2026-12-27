# sims4-mousectl

在 Linux 下控制 **SteelSeries《模擬市民 4》遊戲滑鼠**（USB `1038:1386`）的 RGB 燈光、CPI 與回報率：
命令列工具 `sims4-mousectl` ＋ 仿 SteelSeries Engine 3.2.6「The Sims 4 Config」介面的圖形面板
`sims4-mouse-panel` ＋ 常駐系統托盤圖示 `sims4-mouse-tray`。不需要 Wine、不需要廠商軟體，也沒有第三方
Python 相依套件。

**語言：** [简体中文](README.md) · **繁體中文** · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## 功能

* **圖形面板 `sims4-mouse-panel`**（或 `sims4-mousectl gui`）——本機 `127.0.0.1` 網頁介面，對照
  [SteelSeries Engine 3.2.6 的滑鼠設定頁](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html)：
  * 左側 **CONFIGURATIONS** 設定檔（新增／切換／刪除，存於 `~/.config/sims4-mousectl/panel.json`）；
  * **ACTIONS** 按鍵列表 ＋ 原創 SVG 滑鼠的 **B1–B5 / LED** 熱區、`TOP / LEFT` 雙視角；
  * 點 LED 開啟 **Lighting** 彈窗：色盤（飽和度／明度 ＋ 色相）、R/G/B、十六進位、最近 9 色、
    亮度（低／中／高，軟體縮放）、效果 **Steady 恆亮**／**Color Shift 色彩漸變**（Aurora 極光、
    Ember 餘燼、Ocean 海洋、Spectrum 光譜、Custom 自訂共 5 個預設）／**Off 關閉**；
  * 右側 **CPI 儀表**（400 / 800 / 1200 / 1600，點圓環、箭頭或方向鍵）與 **POLLING RATE 回報率**
    方波圖 ＋ 三段滑桿（125 / 250 / 500 Hz）；
  * 底部 **CONFIGS**、**LIVE PREVIEW ON/OFF**（暫存修改）、**RECONNECT**、**REVERT**、**SAVE**
    （SAVE 把目前顏色寫入滑鼠 flash，REVERT 回到上次 SAVE 的狀態）。
* **常駐托盤圖示 `sims4-mouse-tray`**（GTK3 ＋ Ayatana AppIndicator）：開啟控制面板、狀態行
  （`已連線 · 韌體 1.50`／`裝置離線`）、**Quick Lighting 快捷燈光**（紅／模擬市民綠／藍常亮、
  色彩漸變預設、關閉燈光）、**Start on Login 登入時啟動**（寫入
  `~/.config/autostart/sims4-mouse-tray.desktop`）、**Quit 結束**；重複啟動會共用同一個服務。
* **命令列 `sims4-mousectl`**：`color`（常亮色）、`off`、`preset`（`aurora`/`ember`/`ocean`/`spectrum`）、
  `shift`（自訂多色漸變）、`breathe`（呼吸燈）、`rainbow`（彩虹循環）、`save`（寫入 flash）、
  `info`、`list`、`gui`；附 udev 規則與 `install.sh`。
* **多語系**：介面与托盤支援 English、简体中文、繁體中文、日本語（自動偵測瀏覽器／系統語言，
  面板右上角可切換，亦可用 `?lang=zh-TW` 或 `--lang zh-TW`）；說明文件提供 9 種語言（見上方連結）。

> 滑鼠韌體本身只支援「設定常亮顏色」，因此所有動態效果都是由主機以每秒 10 幀推流（與 Windows 上
> SteelSeries Engine 相同）；面板／命令列結束後 LED 會停在最後顯示的顏色。按鍵改鍵與巨集屬於 Windows
> 驅動層功能，本專案**未實作**（Linux 請使用 `input-remapper` 等輸入層工具）。

## 安裝

需求：含 `hidraw` 的 Linux（常見發行版皆可）與 Python ≥ 3.10（僅用標準函式庫）。

**方式一：`.deb` 套件**（從 [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases) 下載）：

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

套件會安裝 `/usr/bin/sims4-mousectl`、`sims4-mouse-panel`、`sims4-mouse-tray`、Python 套件
（`/usr/lib/sims4-mousectl`）、udev 規則、兩個桌面選單項目（Sims 4 Mouse Panel／Sims 4 Mouse Tray）、
圖示與文件（`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` 供托盤使用）。解除安裝：
`sudo apt remove sims4-mousectl`。

**方式二：原始碼安裝**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # udev 規則 + 三個啟動器 + 兩個桌面選單項目與圖示
sims4-mousectl info
```

也可直接從倉庫執行：`./bin/sims4-mousectl --help`、`./bin/sims4-mouse-panel`、`./bin/sims4-mouse-tray`。
已插著的滑鼠重插一次即可；`sudo ./install.sh --uninstall` 可完整移除。

## 啟動方式

安裝後應用程式選單會出現兩個項目（按 Super 搜尋 “Sims 4” 即可找到，也可按右鍵固定到 Dock／工作列）：

* **Sims 4 Mouse Panel**（模擬市民4 滑鼠控制面板）：開啟面板並在瀏覽器顯示，同時常駐托盤圖示；
* **Sims 4 Mouse Tray**（模擬市民4 滑鼠托盤）：只啟動托盤圖示。

也可以直接執行：

```sh
sims4-mouse-panel                   # 面板（瀏覽器）+ 可搭配 --tray
sims4-mouse-tray                    # 常駐托盤圖示（系統語言）
sims4-mouse-panel --lang zh-TW      # 指定介面語言
sims4-mousectl --help               # 命令列說明
```

## 命令列範例

```sh
sims4-mousectl color '#19ff00'           # 模擬市民綠常亮
sims4-mousectl color red --save          # 同時寫入 flash（重插後保留）
sims4-mousectl preset spectrum           # 彩虹脈衝（Ctrl-C 停止）
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

需要寫入權限的 hidraw 節點；若出現 `permission denied`，請重插滑鼠、執行 `install.sh`（或安裝 deb），
或暫時以 `sudo` 執行。

## 更多文件

* [README（簡體中文）](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)
* 實作說明：[docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* 技術參考（協定、執行緒、HTTP 安全性、打包）：[docs/TECHNICAL.md](docs/TECHNICAL.md)
* 測試文件（106 項單元測試、42 項 UI 冒煙、11 項 usbmon 真機驗證）：[docs/TESTING.md](docs/TESTING.md)
* 協定逆向記錄：[docs/protocol.md](docs/protocol.md)
* 發佈與打包：[docs/RELEASE.md](docs/RELEASE.md) · 變更記錄：[CHANGELOG.md](CHANGELOG.md) · 進度：[PROGRESS.md](PROGRESS.md) · 貢獻指南：[CONTRIBUTING.md](CONTRIBUTING.md)

已於真機（韌體 1.50）驗證：常亮顏色、27 秒效果演示目視確認、`--save` 重插後保持、Color Shift
100 ms 串流、SAVE 寫入 flash；回報率 125 Hz 實測 124.4 Hz（CPI 與 250/500 Hz 為描述符推導，獨立量測列為後續工作）。
介面文字以 English／简体中文／繁體中文／日本語 為主；README 另有 9 種語言。

## 限制

* 按鍵改鍵／巨集未實作；ACTION 列表與 B1–B5 熱區僅還原介面。
* 動態效果由主機以 10 fps 推流，程式結束後停止；亮度為軟體 RGB 縮放（韌體無亮度指令）。
* 托盤需要 StatusNotifierWatcher（GNOME AppIndicator 擴充／KDE）；缺少 GTK 函式庫時自動退回瀏覽器面板。
* 僅支援 `1038:1386` 這一款滑鼠。

## 授權與聲明

非官方社群專案，與 SteelSeries 及 EA 無關、未獲其認可。「SteelSeries」與「The Sims 4」為其各自所有者的商標。
倉庫不包含也不分發任何廠商二進位、韌體或介面素材；滑鼠圖形與圖示為原創 SVG。[MIT](LICENSE) 授權。

> AI生成