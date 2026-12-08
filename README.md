<div align="center">

# 游戏字幕增强 · GameSub Overlay

**听得懂游戏里的每一句话。** 为 GTA VI PC 版的电台、播客、歌曲、路人对话和警方电台实时显示中文字幕。

[![Release](https://img.shields.io/github/v/release/jimokulou2-ops/gamesub-overlay?include_prereleases&label=下载)](https://github.com/jimokulou2-ops/gamesub-overlay/releases)
[![License](https://img.shields.io/badge/许可-GPL--3.0-blue)](LICENSE)
![Platform](https://img.shields.io/badge/平台-Windows%2010%2F11%20x64-lightgrey)
[![Translations](https://github.com/jimokulou2-ops/gamesub-overlay/actions/workflows/translations.yml/badge.svg)](https://github.com/jimokulou2-ops/gamesub-overlay/actions/workflows/translations.yml)

[效果展示](#效果展示) · [主要功能](#主要功能) · [安装使用](#安装使用) · [性能开销](#性能开销与测试) · [多语言与贡献](#更多语言与参与贡献) · [致谢与许可](#致谢与许可)

</div>

---

GTA VI 里大量的对白没有官方中文字幕：收音机里的主持人和广告、车里放的播客、路边行人的闲聊、警方的无线电调度。
**游戏字幕增强**直接“听”电脑正在播放的游戏声音，用**音纹识别**认出正在播放的是哪一段，再把对应的中文字幕和信息卡片
叠加到游戏画面上。

它不修改游戏、不注入进程、不读取游戏内存，只是一个透明、置顶、鼠标可以穿透的窗口，像“外挂字幕”一样工作。

> [!NOTE]
> 识别引擎、字幕数据库和 HUD 来自 [Veyra-LocalizationPlus](https://github.com/liusihang/Veyra-LocalizationPlus)（GameSub / LocalizationPlus）。
> 本项目把这一功能从 Veyra 播放器中独立出来，做成一个不依赖 Veyra、开箱即用的小工具。

## 效果展示

<table>
  <tr>
    <td width="50%"><img src="docs/images/podcast.webp" alt="播客字幕"></td>
    <td width="50%"><img src="docs/images/lyrics.webp" alt="歌曲歌词"></td>
  </tr>
  <tr>
    <td align="center"><b>播客 / 电台</b>：主持人、嘉宾、广告，底部显示说话人和字幕</td>
    <td align="center"><b>歌曲</b>：右侧显示歌名、歌手和逐句歌词（上一句 / 当前句 / 下一句）</td>
  </tr>
  <tr>
    <td><img src="docs/images/police-dispatch.webp" alt="警方调度"></td>
    <td><img src="docs/images/police-card.webp" alt="警情卡"></td>
  </tr>
  <tr>
    <td align="center"><b>警方电台</b>：调度中心的每一句通报，按时间堆叠</td>
    <td align="center"><b>警情卡</b>：汇总报案类型、嫌犯外貌、是否持械等信息</td>
  </tr>
</table>

## 主要功能

| 识别库 | 内容 | 显示方式 | 默认 |
|---|---|---|---|
| 📻 电台 / 播客 | 电台主持、播客、广告 | 底部字幕，带说话人 | 开 |
| 🎵 歌曲 | 电台播放的歌曲 | 右侧歌名卡 + 滚动歌词 | 开 |
| 🚶 路人 | 街上行人的对话、电话 | 底部字幕 | 关（较耗 CPU） |
| 🚓 警方电台 | 调度中心和警员通话 | 左上通报 + 警情卡 | 关（较耗 CPU） |

- **开箱即用**：下载解压，双击运行，不用装 Python 或其他软件，也没有命令行窗口
- **自动跟随游戏窗口**：窗口化、无边框、改分辨率、拖动窗口时字幕位置和大小都会跟着变，最小化时自动隐藏
- **托盘菜单**：每个识别库可以单独开关，还能调整字幕大小、位置、双语/仅译文/仅原文、时间偏移和音频设备
- **多语言**：界面支持简体中文、繁體中文、English、Español，默认跟随 Windows 语言；字幕语言可以单独选
- **贴心提示**：找不到游戏窗口、选错了没有声音的音频设备时会主动提示，点一下就能修正
- **首次运行向导**：一步步引导下载数据库，选好文件夹后自动完成准备
- **低打扰**：识别进程低优先级运行；只提示新版本，不会自动下载或替换文件

## 安装使用

### 1. 下载程序

从 **[Releases](https://github.com/jimokulou2-ops/gamesub-overlay/releases)** 下载 `GameSubOverlay-<版本>-win64.zip`（约 180 MB），
解压到任意文件夹，例如 `D:\GameSubOverlay`。不要放进 `Program Files`。

### 2. 下载字幕数据库

数据库由 LocalizationPlus 作者发布，需要单独下载（本项目不重新分发）：

👉 **[LocalizationPlus 数据库下载页](https://github.com/liusihang/Veyra-LocalizationPlus/releases?q=database)**

找标题为 **LocalizationPlus database** 的最新一版（同一页面里还有 Veyra 播放器的发布，不用下载那些），在 Assets 里下载四个 `LocalizationPlus-Database-*.zip`（电台 Radio、歌曲 Music、路人 NPC、警情 Police，共约 2.2 GB），
**全部解压到同一个文件夹**，例如 `D:\GameSub`。

### 3. 第一次运行

双击 `GameSubOverlay.exe`，在弹出的向导里点 **选择文件夹…**，选刚才解压的文件夹。程序会自动完成一次性准备
（展开后约 7 GB，请预留 12 GB 空间，通常一两分钟），然后开始识别。之后每次启动都会直接进入识别。

### 4. 进游戏

- 游戏请用 **窗口化** 或 **无边框窗口**。独占全屏会把字幕盖住。
- 程序在屏幕右下角托盘里（蓝色 **Aa** 图标），右键打开菜单。路人和警方电台需要在 **识别库** 里手动打开。
- 字幕总是早一点或晚一点？用 **字幕时差** 微调。

<details>
<summary><b>常见问题</b></summary>

| 现象 | 解决办法 |
|---|---|
| Windows 提示“已保护你的电脑” | 点 **更多信息** → **仍要运行**。程序暂时还没有数字签名 |
| 杀毒软件拦截 | `GameSubOverlay.exe` 只是启动 `runtime\pythonw.exe`，可以把整个程序文件夹加入信任 |
| 完全没有字幕 | 托盘菜单 → **音频来源**，选游戏正在使用的输出设备；确认需要的识别库已打开 |
| 字幕不在游戏画面上 | 托盘菜单 → **叠加位置**，手动选择要跟随的游戏窗口 |
| 想卸载 | 删除程序文件夹；设置保存在 `%APPDATA%\GameSubOverlay`，也可以一起删除 |
| 遇到识别错误想反馈 | 打开 **同时录音**，复现后把录音和截图附在 [Issue](https://github.com/jimokulou2-ops/gamesub-overlay/issues) 里 |

</details>

## 性能开销与测试

识别完全在 CPU 上进行，**不占用显卡**。下面是持续搜索（还没认出任何内容时）的开销。这是游戏运行期间后端一直要付出的成本。

测试机：AMD Ryzen 7 9700X（8 核 16 线程）、32 GB 内存，按实时速度回放音频，测整个进程树：

| 开启的识别库 | CPU（核） | 占整机 | 内存 |
|---|---:|---:|---:|
| 电台 + 歌曲（**默认**） | 0.5 | 约 3% | 1.1 GB |
| 仅路人 | 1.5 | 约 9% | 1.3 GB |
| 仅警方电台（标准检索） | 0.9 | 约 6% | 2.9 GB |
| 四个全开 | 2.6 – 2.8 | 16 – 18% | 3.1 GB |

- “1 核”指一个逻辑核满载。默认只开电台和歌曲，对游戏帧率几乎没有影响。
- 路人和警方电台按需开启。托盘菜单里有 **警频快速检索**，能更快发现新的通报，代价是多用约 0.3 核。
- 内存主要用于检索索引，索引通过内存映射加载，系统内存紧张时可以被换出。

**测试**：

- 端到端识别测试：自建指纹库，回放并完整走一遍识别和显示流程。
- 翻译格式检查。
- 便携版冒烟测试：在干净的 Windows 上从源码编译、打包，再用打包出来的程序跑一遍端到端测试，每次发布都会自动执行。

完整方法和数据见 [docs/BENCHMARK.md](docs/BENCHMARK.md)。真实游戏录音的命中率和延迟测试正在进行中。

## 更多语言与参与贡献

### 目前支持的语言

| 语言 | 界面 | 字幕 | 警情卡 |
|---|:---:|:---:|:---:|
| 简体中文 | ✅ | ✅ 全部 | ✅ |
| 繁體中文 | ✅ | ✅ 电台、歌曲；路人、警频由简体自动转换 | ✅ 自动转换 |
| English | ✅ | ✅ 显示游戏原文 | ✅ |
| Español | ✅ | 🚧 等待社区翻译（未翻译的句子显示英文原文） | ✅ 固定标签；描述显示英文 |
| 你的语言？ | [一起来翻译](translations/README.md) | [一起来翻译](translations/README.md) | [一起来翻译](translations/README.md) |

### 怎么添加一种语言

翻译都是普通的 CSV 表格，用 Excel、WPS 或 LibreOffice 就能编辑，不需要会编程：

1. **界面**：复制一份 `translations/<语言>/ui.csv`，填写 `translation` 列。新语言会自动出现在菜单里。
   警情卡和字幕前缀（“电台：”“调度中心”等）在 `translations/<语言>/hud.csv`，从英文版复制一份改就行。
2. **字幕**：用工具从你自己下载的数据库导出一张对照表（英文、中文、空白译文三列），填好后导入，
   再到游戏里选这种语言查看效果。
3. **提交**：在 GitHub 上提交 Pull Request。CI 会自动检查格式，审核后合并。

详细步骤见 **[翻译指南 translations/README.md](translations/README.md)**（中英双语）。

> [!IMPORTANT]
> 为了尊重版权，仓库里**只保存 key 和译文**，不保存游戏原文；对照表只在你自己的电脑上生成。
> **歌词暂不接受翻译**（歌词译文属于歌曲的衍生作品）。**警方电台暂时显示英文原文**：它由约 108 万个片段组合而成，没法逐句翻译。

### 其他贡献方式

- 🐞 **反馈问题**：在 [Issues](https://github.com/jimokulou2-ops/gamesub-overlay/issues) 附上截图，最好再附上用“同时录音”录下的音频
- 🧪 **实机测试**：不同的显卡、分辨率、音频设备和游戏版本都欢迎测试并反馈
- 💻 **改代码**：开发环境、打包和发布流程见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)，计划见 [docs/ROADMAP.md](docs/ROADMAP.md)

## 致谢与许可

本项目以 **[GPL-3.0](LICENSE)** 发布。没有以下项目就没有它：

| 项目 | 用途 | 许可 |
|---|---|---|
| [**Veyra-LocalizationPlus**](https://github.com/liusihang/Veyra-LocalizationPlus)（GameSub / LocalizationPlus），作者 liusihang | 音纹识别引擎、原生检索库、HUD 界面、字幕数据库 | GPL-3.0 |
| [**Veyra-NRVideo**](https://github.com/Likely7/Veyra-NRVideo)，作者 Likely7 | LocalizationPlus 所基于的上游项目 | GPL-3.0 |
| [思源黑体 Source Han Sans](https://github.com/adobe-fonts/source-han-sans)、[Roboto Condensed](https://fonts.google.com/specimen/Roboto+Condensed) | HUD 字体 | SIL OFL 1.1 |
| [Qt](https://www.qt.io/) / [PySide6](https://doc.qt.io/qtforpython-6/) | 叠加窗口与界面 | LGPL-3.0 |
| [CPython](https://www.python.org/)、[NumPy](https://numpy.org/)、[SciPy](https://scipy.org/)、[Numba](https://numba.pydata.org/) / llvmlite | 运行环境与信号处理 | PSF、BSD |
| [OpenCC](https://github.com/BYVoid/OpenCC)（[opencc-python-reimplemented](https://github.com/yichen0831/opencc-python)） | 简体 → 繁体转换 | Apache-2.0 |
| [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch)、[python-soundfile](https://github.com/bastibe/python-soundfile)、[python-sounddevice](https://github.com/spatialaudio/python-sounddevice)、[zstandard](https://github.com/indygreg/python-zstandard)、[psutil](https://github.com/giampaolo/psutil) | 声音采集、读写与系统工具 | MIT、BSD |

`upstream/` 目录里的代码原样来自上游，版权归原作者所有，同步记录见 `upstream/UPSTREAM.json`。
字幕数据库由 LocalizationPlus 作者发布，本仓库既不包含也不分发这些数据。完整说明见 [NOTICE.md](NOTICE.md)。
便携版附带的第三方许可证在 `runtime\LICENSE.txt` 和 `runtime\Lib\site-packages\*.dist-info` 中。

> 本项目与 Rockstar Games、Take-Two Interactive 以及 Veyra 官方均无关联。GTA 及相关名称是其各自所有者的商标。

<details>
<summary><b>English</b></summary>

**GameSub Overlay** shows subtitles for GTA VI's radio, podcasts, songs, pedestrians and police radio on PC.
It listens to the game's audio output, identifies what is playing by audio fingerprint, and draws subtitles in a
transparent click-through window. It does not modify, inject into or read the game.

- **Install**: download the ZIP from [Releases](https://github.com/jimokulou2-ops/gamesub-overlay/releases), extract it, run
  `GameSubOverlay.exe`. On first start it asks for the [LocalizationPlus database](https://github.com/liusihang/Veyra-LocalizationPlus/releases?q=database)
  (four ZIPs, about 2.2 GB, extracted into one folder) and prepares it automatically.
- **Languages**: interface in Simplified/Traditional Chinese, English and Spanish. English subtitles show the original lines.
  The police card and caption labels are translated too (English, Spanish, Traditional Chinese).
  Other subtitle languages are community-translated, see the [translation guide](translations/README.md).
- **Performance**: radio + songs (the default) use about half a CPU core; all four libraries about 2.7 cores. No GPU is used.
- **Credits**: the recognition engine, HUD and database come from [Veyra-LocalizationPlus](https://github.com/liusihang/Veyra-LocalizationPlus).
  Licensed under GPL-3.0.

</details>
