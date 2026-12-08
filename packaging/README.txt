GameSub Overlay {version}
========================

[中文] GTA VI 音纹识别字幕叠加层：听游戏声音，自动显示电台、歌曲、路人对话和警方电台的字幕。

使用方法
1. 把整个压缩包解压到一个文件夹（路径不要太深，不要放在 Program Files 里）。
2. 双击 GameSubOverlay.exe。程序在屏幕右下角的托盘里（“Aa”图标），没有命令行窗口。
3. 第一次运行会提示准备数据库：
   - 点“打开下载页”，找标题为 LocalizationPlus database …（mirror）的最新一版，下载四个数据库 ZIP
     （电台、歌曲、路人、警情，约 2.2 GB）；
   - 把四个 ZIP 全部解压到同一个文件夹，例如 D:\GameSub；
   - 回到提示框点“选择文件夹…”，选这个文件夹。
   程序会自动完成一次性的准备（展开后约 7 GB，需要几分钟，请预留 12 GB 空间），完成后自动开始识别。
4. 游戏请用“窗口化”或“无边框窗口”。独占全屏时叠加层会被游戏盖住。
5. 右键托盘图标可以开关识别库、调整字幕位置和大小、选择语言和音频设备。

常见问题
- Windows 提示“已保护你的电脑”：点“更多信息”→“仍要运行”（程序还没有数字签名）。
- 杀毒软件拦截：GameSubOverlay.exe 只是启动 runtime\pythonw.exe，可以把整个文件夹加入信任。
- 设置保存在 %APPDATA%\GameSubOverlay；删除程序文件夹即可卸载。

[English] Audio-fingerprint subtitle overlay for GTA VI: it listens to the game and shows subtitles
for radio, songs, pedestrians and police radio.

How to use
1. Extract the whole ZIP into a folder (not under Program Files).
2. Double-click GameSubOverlay.exe. It lives in the notification area (the "Aa" icon), with no console window.
3. On the first start it asks for the database:
   - click "Open the download page" and download the four LocalizationPlus database ZIP files
     (Radio, Music, NPC, Police, about 2.2 GB) from the newest release titled "LocalizationPlus database … (mirror)";
   - extract all four into one folder, e.g. D:\GameSub;
   - click "Choose folder…" and pick that folder.
   It is prepared once automatically (about 7 GB, a few minutes, keep 12 GB free), then recognition starts.
4. Run the game in windowed or borderless mode; exclusive fullscreen covers the overlay.
5. Right-click the tray icon for libraries, subtitle position and size, languages and the audio device.

Notes
- "Windows protected your PC": click "More info" -> "Run anyway" (the program is not code-signed yet).
- Settings are stored in %APPDATA%\GameSubOverlay. To uninstall, delete this folder.

Source code, issues and translations: https://github.com/jimokulou2-ops/gamesub-overlay
License: GPL-3.0 (see LICENSE and NOTICE.md). Third-party licenses are in runtime\LICENSE.txt and in the
*.dist-info folders under runtime\Lib\site-packages.
