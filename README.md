# GameSub Overlay

不依赖 Veyra 播放器的 GTA VI 中文字幕叠加工具：直接抓取电脑正在播放的游戏声音，用音纹识别认出电台节目、
歌曲、路人对白和警用频道，再把中文字幕和 HUD 叠加到游戏画面上。

识别后端、原生检索库和 HUD 来自 [Veyra-LocalizationPlus](https://github.com/liusihang/Veyra-LocalizationPlus)
（GameSub / LocalizationPlus），本项目只负责把它从 Veyra 中独立出来。详见 [NOTICE.md](NOTICE.md)。

> **状态：v0.2，等待实机测试。** 进度见 [docs/ROADMAP.md](docs/ROADMAP.md)，性能数据见 [docs/BENCHMARK.md](docs/BENCHMARK.md)。

## 下载使用

1. 从 [Releases](https://github.com/jimokulou2-ops/gamesub-overlay/releases) 下载 `GameSubOverlay-<版本>-win64.zip`，
   解压到一个文件夹（不需要安装 Python 或其他软件）。
2. 双击 `GameSubOverlay.exe`。第一次运行会弹出数据库向导：点“打开下载页”，从 LocalizationPlus 的 Release
   下载四个数据库 ZIP（约 2.2 GB），全部解压到同一个文件夹，再点“选择文件夹…”选它。程序会自动完成一次性准备
   （展开后约 7 GB），然后开始识别。
3. 游戏用**窗口化**或**无边框窗口**（独占全屏时叠加窗口会被盖住）。
4. 程序没有数字签名，Windows 可能提示“已保护你的电脑”：点“更多信息”→“仍要运行”。

从源码运行：按下面“开发环境”装好后双击 `GameSubOverlay.cmd`。

## 功能

1. 程序在系统托盘（右下角“Aa”图标），不会打开命令行窗口，重复双击不会开第二个；右键菜单可以：
   - **识别库**：电台/播客、歌曲歌词默认开启；路人 NPC 和警用频道较耗 CPU，按需打开（切换后识别会重启几秒）
   - **同时录音**：把识别用的声音另存为 WAV（默认在“音乐\GameSubOverlay”），方便回放复现问题
   - **字幕显示**：语言（中文优先/双语/仅原文）、字号、对白/歌词/警频位置、自定义布局文件
   - **字幕时差**：字幕早了或晚了时微调
   - **叠加位置**：默认自动跟随游戏窗口（victory、larp 等），随窗口移动、缩放、切换窗口化/无边框，最小化时隐藏；也可改为整个显示器或指定程序。默认限制在窗口中央的 16:9 画面内
   - **音频来源**：游戏声音从哪个输出设备出来就选哪个
   - **更新**：每天检查一次 GitHub 上有没有新版本，有就提示并打开下载页（不会自动下载或替换文件，可关闭）
   - **语言**：界面和字幕语言默认跟随 Windows 显示语言，可分别改。界面有简体中文、繁體中文、English、Español；
     字幕有简体/繁体中文、English（只显示英文原文），以及社区翻译的语言（暂无译文的句子显示英文原文）
2. 找不到游戏窗口时会弹出提示，点提示可以手动选择窗口；找到窗口但选中的输出设备一直没有声音时，会提示改用有声音的设备
   （一旦检测到过声音就不再提示，所以游戏暂停不会误报）。

想帮忙翻译界面或字幕？请看 [translations/README.md](translations/README.md)。

命令行选项：

```powershell
uv run gamesub-overlay --demo                 # 只显示示例字幕，检查位置和样式
uv run gamesub-overlay --replay D:/a.wav      # 用录音代替扬声器声音做识别
uv run gamesub-overlay --list-devices         # 列出可抓取的输出设备
uv run gamesub-subpack --help                 # 字幕翻译工具：导出对照表、导入、检查、编译
```

## 目录结构

```text
upstream/          上游代码原样拷贝（勿手改，用 scripts/sync_upstream.py 更新）
  gamesub/python/  识别后端（Python 包 gamesub）
  gamesub/native/  原生检索库 C++ 源码
  gamesub/tests/   上游测试
  hud/             Qt Quick HUD（入口 Hud.qml）、字体、离线布局编辑器
  UPSTREAM.json    当前同步的上游提交
src/gamesub_overlay/  本项目自己的代码：采集、后端进程管理、hudState、叠加窗口、托盘
tests/             本项目的测试（端到端识别、HUD 离屏渲染）
translations/      界面和字幕的社区翻译（只有 key 和译文，见其中的 README）
scripts/           同步上游、编译原生库、刷新界面字符串
bench/             性能测试：回环录音、合成测试音频、离线回放测速
docs/              路线图与性能报告
```

## 开发环境

需要：Windows 10/11 x64、[uv](https://docs.astral.sh/uv/)、CMake、Visual Studio 2022 或 Build Tools（C++ 工作负载）。

```powershell
uv sync                                   # 创建 Python 3.12 环境并安装依赖
pwsh scripts/build_native.ps1             # 编译 gamesub_compat.dll 与 gs_stream_native.dll 到 native-bin/
uv run pytest -q                          # 运行上游测试和本项目测试
```

### 打包便携版

```powershell
uv run python scripts/build_dist.py           # 生成 dist/GameSubOverlay/ 和 dist/GameSubOverlay-<版本>-win64.zip
```

需要先编译好 `native-bin/`。脚本把 uv 管理的 CPython 3.12（带 `python312._pth`，不受用户自己的 Python 影响）、
锁定版本的依赖（去掉 Qt 设计器、控件样式、测试等用不到的部分）、上游代码、原生库及其 VC++ 运行库、
启动器 `GameSubOverlay.exe`（`launcher/`，C 语言，无控制台窗口）放在一起。

**发布**：改 `src/gamesub_overlay/__init__.py` 的 `__version__`，提交后推送同名标签（如 `v0.2.0`）。
GitHub Actions（`.github/workflows/release.yml`）会在干净的 Windows 上从源码编译、测试、打包、用便携版再跑一遍
端到端测试，然后建一个**草稿** Release；在 GitHub 上看过、写好更新说明后再点发布。

### 数据库

便携版会自动完成下面的准备步骤。从源码运行时：从 LocalizationPlus 的 Release 下载四个数据库 ZIP（电台、歌曲、路人、警情，共约 2.2 GB），
核对 Release 页给出的 SHA-256，解压到同一个目录合并成一个 `GameSub/`，然后执行一次准备
（会展开为约 7 GB，建议预留 12 GB）：

```powershell
$env:PYTHONPATH = "upstream/gamesub/python"
uv run python -m gamesub.prepare_resources D:/path/to/GameSub
```

完成后 `GameSub/resources.json` 就是资源清单。

### 性能测试

```powershell
uv run python bench/make_synthetic.py D:/audio/synthetic.wav --seconds 90
uv run python bench/replay_bench.py --resources D:/path/to/GameSub/resources.json --audio D:/audio/synthetic.wav --seconds 60
# 录一段真实游戏声音
uv run python bench/record_loopback.py --list
uv run python bench/record_loopback.py D:/audio/gameplay.wav --seconds 300 --device <编号>
```

### 同步上游

```powershell
python scripts/sync_upstream.py               # 同步上游 main
python scripts/sync_upstream.py --ref <提交>   # 固定到某个提交
```

## 许可

GPL-3.0，见 [LICENSE](LICENSE)。本项目与 Rockstar Games、Take-Two Interactive 以及 Veyra 官方均无关联。
