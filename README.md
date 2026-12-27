# sims4-mousectl

在 Linux 下控制 **SteelSeries《模拟人生 4》游戏鼠标**（USB `1038:1386`）的 RGB 灯光、CPI 与回报率：
命令行工具 `sims4-mousectl` + 仿 SteelSeries Engine 3.2.6“The Sims 4 Config”界面的图形面板
`sims4-mouse-panel`。不需要 Wine、不需要厂商软件，也没有第三方 Python 依赖。

[![CI](https://github.com/purplepalmdash/sim4-mousectl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/purplepalmdash/sim4-mousectl/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/purplepalmdash/sim4-mousectl)](https://github.com/purplepalmdash/sim4-mousectl/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**语言：** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## 图形面板：Sims 4 Mouse Panel

`sims4-mouse-panel`（或 `sims4-mousectl gui`）在 `127.0.0.1` 起一个本地 Web 面板并用浏览器打开（离线可用，
无外部字体/脚本）。布局对照 [SteelSeries Engine 3.2.6 的 Sims 4 鼠标配置页](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html)：

* 左侧 **CONFIGURATIONS** 配置档列表（`+ NEW` 新建、切换、删除），配置文件保存在 `~/.config/sims4-mousectl/panel.json`；
* **ACTIONS** 按钮列表 + 鼠标示意图上的 **B1–B5 / LED** 热区，`TOP | LEFT` 两种视角（原创 SVG 矢量绘制，未使用厂商素材）；
* 点击 LED 芯片或发光滚轮/Plumbob 打开 **Lighting 弹窗**：
  * 色盘（饱和度/明度方块 + 色相条）、R/G/B 输入、十六进制输入（`RRGGBB` / `RGB`）、最近 9 个颜色；
  * **Brightness**：Low / Medium / High（固件没有亮度命令，面板按 35% / 65% / 100% 软件缩放 RGB）；
  * **Effect**：**Steady**（常亮）、**Color Shift**（5 个预设：Aurora / Ember / Ocean / Spectrum 来自 Engine 3
    为该鼠标内置的渐变配色，加 Custom 自定义 2–6 个颜色停靠点，界面可编辑 3 个）、**Off**（关灯）；
* 右侧 **SENSITIVITY 1 (CPI)** 圆形仪表：400 / 800 / 1200 / 1600，可点环、点左右箭头或方向键切换；
* **POLLING RATE** 方波图 + 三段滑块：125 / 250 / 500 Hz；
* 底部 **CONFIGS**（折叠侧栏）、**LIVE PREVIEW ON/OFF**、**RECONNECT**、**REVERT**、**SAVE**：
  * LIVE PREVIEW 开启时每次修改立即作用于鼠标；关闭后修改只暂存，按 SAVE 才下发；
  * **SAVE** = 应用当前配置并把当前颜色写入鼠标 flash（`09 00`）；
  * **REVERT** = 回到上一次 SAVE 的快照；
  * 设备断开时显示 `Device offline` 并提供 RECONNECT。

更多界面截图见 `docs/images/panel-led-dialog.png`、`docs/images/panel-colorshift.png`。

说明：

* Color Shift / 呼吸 / 彩虹等动态效果**由主机以 10 帧/秒推流**（与 Windows 上 Engine 3 的做法一致）；关闭面板进程后
  LED 会停在最后显示的颜色，不会在鼠标内部继续播放；
* 色盘在 Color Shift / Off 模式下禁用（颜色由预设决定）；
* 按键改键与宏是 Windows 驱动层功能，本面板 **没有实现**（Linux 请用 `input-remapper` 等输入层工具）；
  ACTIONS 列表与 B1–B5 热区只用于还原界面布局与交互提示；
* 面板只监听 `127.0.0.1`，每次启动生成随机 token（`X-Sims4-Token`），校验 Host 头并带 CSP，
  其它网页无法通过 localhost 操作你的鼠标。

```sh
sims4-mouse-panel                 # 打开图形面板（自动打开默认浏览器；Ctrl-C 结束）
sims4-mousectl gui                # 等价入口
sims4-mouse-panel --no-browser --port 8765 --dry-run   # 不连硬件、固定端口调试
```

## 启动方式：应用菜单与任务栏托盘图标

安装（`.deb` 或 `install.sh`）后，应用菜单里会出现两个入口（按 Super 搜 “Sims 4” 即可找到，也可以右键固定到 Dock/任务栏）：

* **Sims 4 Mouse Panel**（`模拟人生4 鼠标控制面板`）：启动面板并在浏览器打开，同时常驻一个**系统托盘图标**；
  之后再点它只会打开已运行的面板，不会重复起服务。
* **Sims 4 Mouse Tray**（`模拟人生4 鼠标托盘`）：只启动托盘图标，不自动弹浏览器。

托盘图标（GNOME 顶部栏 / KDE 托盘等；Ubuntu 自带 AppIndicator 扩展）的菜单：

* **Open Control Panel** —— 打开控制面板；
* 状态行 —— `Connected · fw 1.50` 或 `Device offline`（每 3 秒刷新）；
* **Quick Lighting** —— 一键切换：Steady Red / Steady Sims Green / Steady Blue / Color Shift: Aurora·Ember·Ocean·Spectrum / LED Off；
* **Start on Login** —— 勾选后写入 `~/.config/autostart/sims4-mouse-tray.desktop`，登录后自动出现托盘图标（常驻后台）；
* **Quit** —— 停止面板服务、结束推流并退出（LED 停在最后颜色）。

托盘需要 PyGObject + Ayatana AppIndicator（Ubuntu/GNOME 自带；deb 已声明 `Recommends: python3-gi,
gir1.2-ayatanaappindicator3-0.1`）。缺少这些库时 `sims4-mouse-tray` 会自动退回“浏览器面板”模式，不影响灯光控制。
从源码直接运行 `./bin/sims4-mouse-tray`（即使默认 `python3` 没有 GTK）也会自动切换到带 GTK 的 `/usr/bin/python3`。

## 界面语言与 i18n（多语种）

面板、托盘菜单与桌面菜单已内置以下语言：

| 语言 | 代码 | 网页面板 | 托盘菜单 | 桌面菜单 Name/Comment |
| --- | --- | --- | --- | --- |
| English | `en` | ✅ | ✅ | ✅（默认回退语言） |
| 简体中文 | `zh-CN` | ✅ | ✅ | ✅（`zh_CN`） |
| 繁體中文 | `zh-TW` | ✅ | ✅ | ✅（`zh_TW`） |
| 日本語 | `ja` | ✅ | ✅ | ✅ |

* **自动检测**：网页面板按浏览器语言（`navigator.languages`）自动选择；托盘 / 自启动按系统 `LANG` / `LC_ALL` /
  `LANGUAGE`（如 `zh_CN.UTF-8` → 简体中文，`zh_TW.UTF-8` → 繁體中文，`ja_JP.UTF-8` → 日本語）；桌面菜单项带
  多语言 `Name` / `Comment` 字段，由桌面环境按系统语言显示。
* **手动切换**：面板右上角地球图标下拉框可随时切换并记入浏览器 `localStorage`（刷新后保持）；也可用 URL 参数
  `?lang=zh-CN` 或启动参数 `--lang zh-CN` 指定（`sims4-mouse-panel --lang …`、`sims4-mouse-tray --lang …`、
  `sims4-mousectl gui --lang …`）。托盘菜单语言在下一次启动托盘时生效。
* **翻译文件**：面板与托盘的文案统一放在 `sims4_mousectl/panel/static/locale-<code>.json`（同一份文件同时供网页与
  托盘使用）；网页通过 `data-i18n` 属性 + `t(key, vars)` 取词，缺词回退英文；单元测试校验各语言的键集合与
  `{name}` / `{fw}` 等占位符完全一致，防止漏翻或错位。
* **README 多语种**：说明文档提供 9 种语言——简体中文、繁體中文、English、日本語、Français、Español、Português、Русский、العربية；每份文档顶部都互相链接到其它 8 种语言（`tests/test_docs.py` 校验跨语言链接与本地相对链接是否完整）。
* **新增语言**：复制 `locale-en.json` 翻译为 `locale-xx.json`，在 `app.js` 的 `LOCALES`、`tray.py` 的 `LOCALES`
  以及 `launcher.py` / `cli.py` 的 `--lang` 选项里加入新代码，再跑 `python3 -m unittest discover -s tests`
  即可验证完整性。欢迎贡献翻译 PR。

## 命令行工具能做什么

| 灯光效果 | 命令 |
| --- | --- |
| 常亮颜色（任意 24 位 RGB） | `sims4-mousectl color '#19ff00'` |
| 关灯 | `sims4-mousectl off` |
| Windows 风格“颜色渐变/流光”预设：`aurora`、`ember`、`ocean`、`spectrum` | `sims4-mousectl preset aurora` |
| 自定义多色渐变循环 | `sims4-mousectl shift red,orange,yellow` |
| 呼吸灯 | `sims4-mousectl breathe cyan --period 2.5` |
| 彩虹循环 | `sims4-mousectl rainbow --period 8` |
| 把当前颜色写入鼠标 flash | 加 `--save`，或 `sims4-mousectl save` |
| 查看设备与固件版本 | `sims4-mousectl info` |
| 打开图形面板 | `sims4-mousectl gui` / `sims4-mouse-panel` |

鼠标固件本身只支持“设置常亮颜色”。因此所有动态效果都是由主机推送的：工具以每秒 10 帧把颜色帧连续发给
LED —— 和 Windows 上 SteelSeries Engine 做“颜色渐变”的方式完全一致。效果在前台运行，Ctrl-C（或到达
`--repeat` / `--duration`）后停止，LED 会停留在最后一帧的颜色。

## 支持的硬件

* SteelSeries《模拟人生 4》游戏鼠标 —— USB ID `1038:1386`（实测固件 `1.50`）
* 鼠标的接口 0：vendor HID，usage page `0xFFC0`

其它 SteelSeries 鼠标的协议各不相同；Rival / Sensei / Aerox 系列可参考
[rivalcfg](https://github.com/flozz/rivalcfg)。本工具只针对 `1038:1386`，不会修改按键映射。

## 安装

要求：带 `hidraw` 的 Linux（常见发行版均可）和 Python ≥ 3.10（只用标准库）。

### 方式一：`.deb` 包（Release 附件）

从 [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases) 下载
`sims4-mousectl_1.4.0_all.deb` 后安装：

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
sims4-mouse-panel        # 或 sims4-mousectl gui；应用菜单里也有 “Sims 4 Mouse Panel”
sims4-mousectl info
```

deb 会安装 `/usr/bin/sims4-mousectl`、`/usr/bin/sims4-mouse-panel`、`/usr/bin/sims4-mouse-tray`、Python 包（`/usr/lib/sims4-mousectl`）、
udev 规则（`/usr/lib/udev/rules.d/60-sims4-mouse.rules`）、两个桌面菜单项（Sims 4 Mouse Panel / Sims 4 Mouse Tray）与图标、文档；安装/卸载脚本自动刷新
udev 与桌面数据库。卸载：`sudo apt remove sims4-mousectl`。

### 方式二：源码安装（install.sh）

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # udev 规则 + 两个启动器 + 桌面菜单项/图标
sims4-mousectl info
```

`install.sh` 做三件事：把 `udev/60-sims4-mouse.rules` 装到 `/etc/udev/rules.d/` 并重载 udev；把
`bin/sims4-mousectl`、`bin/sims4-mouse-panel`、`bin/sims4-mouse-tray` 软链到 `/usr/local/bin`（不可写时退到
`~/.local/bin`）；把两个桌面菜单项与图标装到 `$PREFIX/share`。已插着的鼠标重插一次即可；卸载：`sudo ./install.sh --uninstall`。

**不想安装？** 直接在仓库目录里跑（装了 udev 规则，或用 `sudo`）：

```sh
./bin/sims4-mousectl --help
./bin/sims4-mouse-panel --help
sudo ./bin/sims4-mousectl color red
```

不用 `install.sh` 的手动做法：把 `udev/60-sims4-mouse.rules` 拷到 `/etc/udev/rules.d/`，执行
`sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=hidraw`，再把
`bin/sims4-mousectl`、`bin/sims4-mouse-panel` 软链到 `PATH` 里的任意目录。

你需要对鼠标的 vendor hidraw 节点有写权限。若提示 `permission denied`，说明 udev 规则还没生效
（重插 / 执行 `install.sh`），或者临时用 `sudo` 运行。

## 命令行用法

```text
sims4-mousectl [--device PATH] [--dry-run] [--quiet] COMMAND ...

info                           设备路径 + 固件版本
color COLOR [--save]           常亮颜色
off [--save]                   关灯
preset NAME [--period S]       aurora | ember | ocean | spectrum（色彩渐变，默认 22 秒/圈）
shift COLOR... [--period S]    自定义多色循环（默认 4 秒/圈）
breathe COLOR [--period S]     呼吸灯（默认 2.4 秒/次）
rainbow [--period S]           彩虹循环（默认 8 秒/圈）
save                           把当前灯光设置保存到鼠标 flash
list                           列出预设、颜色名与效果
gui [--port N] [--no-browser] [--tray] [--open] [--lang CODE]
                               打开图形面板（--tray 常驻托盘，--open 启动时打开浏览器，--lang 指定语言）
```

独立入口：`sims4-mouse-panel`（面板 + 浏览器）、`sims4-mouse-tray`（常驻托盘图标；等价于 `sims4-mouse-panel --tray`）。

颜色支持 `#RRGGBB`、`RRGGBB`、`#RGB`、`rgb(r,g,b)` 或 `sims4-mousectl list` 里的名字
（`red`、`green`、`blue`、`white`、`orange`、`cyan`、`magenta`、`sims`、`warm-white` 等）。

所有动态效果都支持：

* `--repeat N` —— 播放 N 圈后停止（默认 `0`，一直播放到 Ctrl-C）
* `--duration SECONDS` —— 播放指定秒数后停止（与 `--repeat` 取更短者）
* `--dry-run` —— 只打印 33 字节 HID 帧而不发送（不需要设备；无限效果会模拟一圈后退出）
* `-d PATH` —— 手动指定 `/dev/hidrawN`，跳过自动探测
* `-q` —— 静默模式

示例：

```sh
sims4-mousectl color '#19ff00'           # 模拟人生绿（Plumbob），常亮
sims4-mousectl color red --save          # 同时写入 flash，断电/重插后仍保留
sims4-mousectl preset spectrum           # Windows 风格彩虹脉冲，Ctrl-C 停止
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

用 Ctrl-C 结束动态效果后，LED 会停在最后显示的颜色；如需别的状态，再执行一次 `sims4-mousectl color …` 或 `off`。
`--dry-run color red` 会打印实际要发送的每一帧：

```console
$ sims4-mousectl --dry-run color red
dry-run: 00 07 00 FF 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
dry-run: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
LED set to #ff0000
```

## 原理简述

* 鼠标接口 0 是 vendor HID。配置命令是 32 字节的 HID 输出报告；在 Linux 上向 hidraw 节点写入时，在前面加一个
  report ID（`0x00`），共 33 字节。
* `[00 07 00 RR GG BB …]` 设置 LED 颜色；33 个零的帧结束连续推色并把当前颜色定格为常亮；
  `[00 09 00 …]` 保存到 flash；`[00 10 00 …]` 查询固件版本（回 `50 01` → `1.50`）；
  `[00 03 00 LL …]` 选择 CPI 档位；`[00 04 00 LL …]` 选择回报率（由厂商描述符/Engine UI 映射得到）。
* SteelSeries Engine 每 100 ms 推一帧来做“色彩渐变”；本工具内置的预设对应 Engine 3 当初为这只鼠标提供的渐变配色
  （`aurora`、`ember`、`ocean`、`spectrum`）。
* 面板后端：`panel.state`（校验）→ `panel.controller`（状态机、HID I/O、10 Hz 效果线程、配置档）→
  `panel.server`（本地 HTTP + token/Host/CSP）；前端仅用原生 HTML/CSS/JS + 原创内联 SVG。

完整的帧格式、命令表与逆向记录见 [docs/protocol.md](docs/protocol.md)；架构与实现见
[docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) 与 [docs/TECHNICAL.md](docs/TECHNICAL.md)。

## 验证与测试

* **106 个单元测试**（无硬件、无浏览器）：协议帧、颜色数学、效果与定时、设备探测、CLI、面板状态机/HTTP/安全、
  启动器与配置路径、托盘辅助逻辑（autostart、运行期 URL、托盘参数），以及 i18n 校验（语言归一化/环境检测、
  翻译器回退、4 种语言的键集合与占位符对齐）；CI 在 Python 3.10–3.13 上运行。
* **42 项 UI 冒烟检查**（`scripts/ui_smoke.py`，Playwright 无头 Chromium）：色盘输入/自定义渐变/预设切换、
  Off 帧、CPI 环与方向键、回报率滑块、LIVE PREVIEW 暂存/应用、SAVE/REVERT、配置档新建/切换/删除、视角切换、
  语言切换（简中/繁中/日语→英文、刷新后保持）与无控制台错误。
* **11 项真机线级验证**（`scripts/hw_verify.py`，usbmon）：Color Shift 连续 14 帧、间距 100.0 ms、`07 00` 帧头；
  常亮帧后跟全零帧；SAVE 帧 `09 00`；固件查询 1.50。
* 真机目检：常亮颜色、27 秒演示（rainbow → breathe → spectrum → aurora → shift → 红）经机主确认全部符合预期；
  `--save` 绿色重插后保持（之后已恢复红色并保存）。
* 回报率 125 Hz 实测 124.4 Hz；250/500 Hz 与 CPI 档位依据厂商描述符/Engine 映射实现，独立测量列为后续工作
  （详见 [docs/TESTING.md](docs/TESTING.md)）。

## 说明与限制

* 鼠标只有 1 个 RGB 灯区；动态效果的细腻程度受 10 Hz 推帧限制（Windows 引擎也是 10 Hz）；
  动态效果只在面板/命令行进程运行时播放。
* 固件没有亮度命令；面板 Brightness 与 CLI 的 `--min-brightness` / `--max-brightness` 都是软件缩放颜色值。
* 不带 `--save` 的 `color` / `off` 是易失的；需要掉电保留请加 `--save` 或执行 `save`。鼠标没有灯光状态回读，
  面板用本地 `saved_state` 与配置文件记录 SAVE 快照。
* 按键改键/宏未实现（Windows 驱动层功能）；本工具不会改动按键映射。
* CPI / 回报率命令来自厂商描述符与 Engine UI 映射；如发现某档位在你的鼠标上不符合预期，欢迎反馈。

## 开发与构建

```sh
python3 -m unittest discover -s tests -v      # 106 个单元测试，无需硬件
python3 scripts/ui_smoke.py                   # 42 项 UI 冒烟（可选依赖 playwright + chromium）
sudo python3 scripts/hw_verify.py             # 11 项真机 usbmon 验证（需要鼠标 + usbmon）
scripts/build-deb.sh                          # dist/sims4-mousectl_<ver>_all.deb
scripts/build-release.sh                      # .deb + 源码包 + SHA256SUMS（要求在干净提交上运行）
```

文档索引：

* [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) —— 实现文档（需求对照、模块、页面结构、设计取舍）
* [docs/TECHNICAL.md](docs/TECHNICAL.md) —— 技术文档（协议、帧、线程模型、HTTP 安全、打包内部细节）
* [docs/TESTING.md](docs/TESTING.md) —— 测试文档（单测/UI 冒烟/真机验证、结果与复现步骤）
* [docs/RELEASE.md](docs/RELEASE.md) —— 发布与打包文档（deb 结构、Release 流程、双远端）
* [docs/protocol.md](docs/protocol.md) —— 协议逆向记录与证据
* [PROGRESS.md](PROGRESS.md) —— 进度文件（里程碑、验证证据、后续事项）
* [CHANGELOG.md](CHANGELOG.md) / [CONTRIBUTING.md](CONTRIBUTING.md)

## 故障排查

| 现象 | 处理 |
| --- | --- |
| `permission denied opening /dev/hidrawN` | 安装 udev 规则（`sudo ./install.sh` 或装 deb），重插鼠标，或临时用 `sudo` |
| `no hidraw node found for 1038:1386` | 检查 `lsusb`；鼠标没插好，或内核未提供 hidraw |
| 面板打不开 / 浏览器没弹出 | 看终端打印的 `panel: http://127.0.0.1:<port>/` 手动打开；`--no-browser` 时不自动开浏览器；确认端口未被占用（`--port 0` 自动选端口） |
| 面板显示 `Device offline` | 插好鼠标后点 `RECONNECT`；查看 `sims4-mousectl info` 与权限 |
| 灯不变 | 确认没有别的程序（如 Windows 虚拟机、另一个面板实例）在推流；先试 `sims4-mousectl color red` 再看 `info` |
| 动画卡顿 | 把 `--period` 调大；`breathe` / `rainbow` 的 `--interval` 最低可到 0.011 秒 |
| 选错 `/dev/hidrawN` | CLI 用 `-d /dev/hidrawN` 明确指定；面板默认自动探测 vendor 接口（usage page `0xFFC0`） |

## 免责声明

非官方社区项目，与 SteelSeries 及 EA 无关、未获其认可。“SteelSeries”和“The Sims 4”是其各自所有者的商标。
仓库不包含也不分发任何厂商二进制、固件或界面素材；面板中的鼠标图形与图标为原创 SVG 绘制。

## 许可证

[MIT](LICENSE)

> AI生成