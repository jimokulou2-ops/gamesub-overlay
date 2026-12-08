# 开发说明

给想从源码运行、修改或发布本项目的人。普通玩家请看 [README](../README.md)。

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

## 打包便携版

```powershell
uv run python scripts/build_dist.py           # 生成 dist/GameSubOverlay/ 和 dist/GameSubOverlay-<版本>-win64.zip
```

需要先编译好 `native-bin/`。脚本把 uv 管理的 CPython 3.12（带 `python312._pth`，不受用户自己的 Python 影响）、
锁定版本的依赖（去掉 Qt 设计器、控件样式、测试等用不到的部分）、上游代码、原生库及其 VC++ 运行库、
启动器 `GameSubOverlay.exe`（`launcher/`，C 语言，无控制台窗口）放在一起。

**发布**：改 `src/gamesub_overlay/__init__.py` 的 `__version__`，提交后推送同名标签（如 `v0.2.0`）。
GitHub Actions（`.github/workflows/release.yml`）会在干净的 Windows 上从源码编译、测试、打包、用便携版再跑一遍
端到端测试，然后建一个**草稿** Release；在 GitHub 上看过、写好更新说明后再点发布。

## 从源码准备数据库

便携版会自动完成下面的准备步骤。从源码运行时：从 LocalizationPlus 的 Release 下载四个数据库 ZIP（电台、歌曲、路人、警情，共约 2.2 GB），
核对 Release 页给出的 SHA-256，解压到同一个目录合并成一个 `GameSub/`，然后执行一次准备
（会展开为约 7 GB，建议预留 12 GB）：

```powershell
$env:PYTHONPATH = "upstream/gamesub/python"
uv run python -m gamesub.prepare_resources D:/path/to/GameSub
```

完成后 `GameSub/resources.json` 就是资源清单。

## 性能测试

```powershell
uv run python bench/make_synthetic.py D:/audio/synthetic.wav --seconds 90
uv run python bench/replay_bench.py --resources D:/path/to/GameSub/resources.json --audio D:/audio/synthetic.wav --seconds 60
# 录一段真实游戏声音
uv run python bench/record_loopback.py --list
uv run python bench/record_loopback.py D:/audio/gameplay.wav --seconds 300 --device <编号>
```

## 同步上游

```powershell
python scripts/sync_upstream.py               # 同步上游 main
python scripts/sync_upstream.py --ref <提交>   # 固定到某个提交
```

