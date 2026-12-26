# sims4-mousectl

在 Linux 下控制 **SteelSeries《模拟人生 4》游戏鼠标**（USB `1038:1386`）的 RGB 灯光。

SteelSeries Engine / SteelSeries GG 只有 Windows 版，这只鼠标的 1680 万色 LED 在 Linux 上一直闲置。
`sims4-mousectl` 直接通过 `/dev/hidraw*` 与鼠标的 HID 接口通信：不需要 Wine、不需要厂商软件，
也不依赖任何第三方 Python 包。

[![CI](https://github.com/purplepalmdash/sims4-mousectl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/purplepalmdash/sims4-mousectl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

简体中文 | [English](README.en.md)

## 能做什么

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

鼠标固件本身只支持“设置常亮颜色”。因此所有动态效果都是**由主机推送**的：工具以每秒 10 帧把颜色帧
连续发给 LED —— 和 Windows 上 SteelSeries Engine 做“颜色渐变”的方式完全一致。效果在前台运行，
Ctrl-C（或到达 `--repeat` / `--duration`）后停止，LED 会停留在最后一帧的颜色。

## 支持的硬件

* SteelSeries《模拟人生 4》游戏鼠标 —— USB ID `1038:1386`（实测固件 `1.50`）
* 鼠标的接口 0：vendor HID，usage page `0xFFC0`

其它 SteelSeries 鼠标的协议各不相同；Rival / Sensei / Aerox 系列可参考
[rivalcfg](https://github.com/flozz/rivalcfg)。本工具不会改动 DPI、回报率或按键映射。

## 安装

要求：带 `hidraw` 的 Linux（常见发行版均可）和 Python ≥ 3.9（只用标准库）。

```sh
git clone https://github.com/purplepalmdash/sims4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # 安装 udev 规则，并把启动脚本链接到 /usr/local/bin（或 ~/.local/bin）
sims4-mousectl info
```

`install.sh` 只做两件事：

1. 把 `udev/60-sims4-mouse.rules` 装到 `/etc/udev/rules.d/`（通过 `uaccess` 让当前登录用户能访问鼠标的
   hidraw 节点），重载 udev；
2. 把 `bin/sims4-mousectl` 软链到 `/usr/local/bin`（`/usr/local` 不可写时自动退到 `~/.local/bin`）。

如果鼠标已经插着，重插一次即可生效。卸载：`sudo ./install.sh --uninstall`。

**不想安装？** 直接在仓库目录里跑也可以（装了 udev 规则，或用 `sudo`）：

```sh
./bin/sims4-mousectl --help
sudo ./bin/sims4-mousectl color red
```

不用 `install.sh` 的手动做法：把 `udev/60-sims4-mouse.rules` 拷到 `/etc/udev/rules.d/`，执行
`sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=hidraw`，再把
`bin/sims4-mousectl` 软链到 `PATH` 里的任意目录。

你需要对鼠标的 vendor hidraw 节点有写权限。若提示 `permission denied`，说明 udev 规则还没生效
（重插/执行 `install.sh`），或者临时用 `sudo` 运行。

## 用法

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
```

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

用 Ctrl-C 结束动态效果后，LED 会停在最后显示的颜色；如需别的状态，再执行一次
`sims4-mousectl color …` 或 `off`。

### 干跑（Dry run）

`--dry-run` 会打印实际要发送的每一帧 HID 数据：

```console
$ sims4-mousectl --dry-run color red
dry-run: 00 07 00 FF 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
dry-run: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
LED set to #ff0000
```

## 原理简述

* 鼠标接口 0 是 vendor HID。配置命令是 32 字节的 HID 输出报告；在 Linux 上向 hidraw 节点写入时，
  在前面加一个 report ID（`0x00`），共 33 字节。
* `[00 07 00 RR GG BB …]` 设置 LED 颜色；`[00 …]`（33 个零）结束连续推色并把当前颜色定格为常亮；
  `[00 09 00 …]` 保存到 flash；`[00 10 00 …]` 查询固件版本。
* SteelSeries Engine 每 100 ms 推一帧来做“色彩渐变”；本工具内置的预设对应 Engine 3 当初为这只鼠标
  提供的渐变配色（`aurora`、`ember`、`ocean`、`spectrum`）。

完整的帧格式、命令表与逆向记录见 [docs/protocol.md](docs/protocol.md)。

## 说明与限制

* 鼠标只有 1 个 RGB 灯区；`preset`、`shift`、`breathe`、`rainbow` 的细腻程度受 10 Hz 推帧限制
  （Windows 引擎也是 10 Hz）。
* 固件没有亮度命令；`--min-brightness` / `--max-brightness` 只是缩放 `breathe` 发送的颜色值。
* 不带 `--save` 的 `color` / `off` 是易失的；需要掉电保留请加 `--save` 或执行 `save`。鼠标没有灯光
  状态回读，所以工具无法显示当前存储的颜色。
* 这里只实现了灯光相关命令。厂商描述符里还有 DPI、回报率、reset、按键映射等命令，记录在
  `docs/protocol.md`，但刻意没有开放，以免误改鼠标设置。

## 开发

```sh
python3 -m unittest discover -s tests -v     # 无需硬件
./bin/sims4-mousectl --dry-run list
```

测试覆盖数据包构造、颜色计算、效果与节拍、CLI 行为以及设备探测（用假 sysfs 目录）。

## 故障排查

| 现象 | 处理 |
| --- | --- |
| `permission denied opening /dev/hidrawN` | 安装 udev 规则（`sudo ./install.sh`），重插鼠标，或临时用 `sudo` |
| `no hidraw node found for 1038:1386` | 检查 `lsusb`；鼠标没插好，或内核未提供 hidraw |
| 灯不变 | 确认没有别的程序（如 Windows 虚拟机）占用鼠标；先试 `sims4-mousectl color red` 再看 `info` |
| 动画卡顿 | 把 `--period` 调大；`breathe` / `rainbow` 的 `--interval` 最低可到 0.011 秒 |
| 选错 `/dev/hidrawN` | 用 `-d /dev/hidrawN` 明确指定 |

## 免责声明

非官方社区项目，与 SteelSeries 及 EA 无关、未获其认可。“SteelSeries”和“The Sims 4”是其各自所有者的商标。
仓库不包含也不分发任何厂商二进制或固件文件。

## 许可证

[MIT](LICENSE)

> AI生成
