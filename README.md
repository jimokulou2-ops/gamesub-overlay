<div align="center">

# GameSub Overlay

**Understand every line the game throws at you.** Real-time subtitles for GTA VI on PC:
radio and podcasts, songs, pedestrians and the police radio.

[![Release](https://img.shields.io/github/v/release/jimokulou2-ops/gamesub-overlay?include_prereleases&label=download)](https://github.com/jimokulou2-ops/gamesub-overlay/releases)
[![License](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-lightgrey)
[![Translations](https://github.com/jimokulou2-ops/gamesub-overlay/actions/workflows/translations.yml/badge.svg)](https://github.com/jimokulou2-ops/gamesub-overlay/actions/workflows/translations.yml)

[Showcase](#showcase) · [Features](#features) · [Install](#install-and-use) · [Performance](#performance-and-testing) · [Languages](#languages-and-contributing) · [Credits](#credits-and-licenses) · [中文简介](#中文简介)

</div>

---

Most of what you hear in GTA VI never gets a subtitle: radio hosts and ads, the podcast in the car, songs,
pedestrians chatting on the street, the police dispatcher on the scanner.
**GameSub Overlay** listens to the sound your PC is playing, recognises which recording it is by **audio
fingerprint**, and draws its subtitles (and information cards) on top of the game.

You choose what the subtitles show: the **original English line**, a **translation** (Simplified or Traditional
Chinese today, more languages from the community), or **both**.

It does not modify the game, inject into it or read its memory. It is just a transparent, always-on-top window that
mouse clicks pass through, like external subtitles for a film.

> [!NOTE]
> The recognition engine, subtitle database and HUD come from
> [Veyra-LocalizationPlus](https://github.com/liusihang/Veyra-LocalizationPlus) (GameSub / LocalizationPlus).
> This project takes that feature out of the Veyra player and makes it a small standalone tool.

## Showcase

<table>
  <tr>
    <td width="50%"><img src="docs/images/podcast.webp" alt="Podcast subtitles"></td>
    <td width="50%"><img src="docs/images/lyrics.webp" alt="Song lyrics"></td>
  </tr>
  <tr>
    <td align="center"><b>Radio / podcasts</b>: hosts, guests and ads, with the speaker's name</td>
    <td align="center"><b>Songs</b>: title, artist and synced lyrics (previous / current / next line)</td>
  </tr>
  <tr>
    <td><img src="docs/images/police-dispatch.webp" alt="Police dispatch"></td>
    <td><img src="docs/images/police-card.webp" alt="Police card"></td>
  </tr>
  <tr>
    <td align="center"><b>Police radio</b>: every dispatch call, stacked in order</td>
    <td align="center"><b>Police card</b>: the reported crime, suspect description, weapons, units on the way</td>
  </tr>
</table>

<sub>Screenshots show the Chinese translation mode. In English mode the same places show the original lines.</sub>

## Features

| Library | What it covers | Shown as | Default |
|---|---|---|---|
| 📻 Radio / podcasts | Hosts, podcasts, ads | Bottom subtitles with speaker | On |
| 🎵 Songs | Music on the radio | Song card + scrolling lyrics on the right | On |
| 🚶 Pedestrians | Street conversations, phone calls | Bottom subtitles | Off (more CPU) |
| 🚓 Police radio | Dispatcher and officers | Call list + police card, top left | Off (more CPU) |

- **Ready to run**: unzip and double-click. No Python or anything else to install, no console window.
- **Follows the game window**: windowed, borderless, resolution changes, moving the window; hidden when the game is minimised.
- **Tray menu**: switch each library on or off; subtitle size, position, original / translation / both,
  timing offset and audio device.
- **Multilingual**: interface in English, 简体中文, 繁體中文 and Español (follows Windows by default);
  the subtitle language is chosen separately. The police card labels follow the subtitle language too.
- **Helpful hints**: tells you when it can't find the game window or the selected audio device is silent, with a one-click fix.
- **First-run wizard**: guides you through downloading the database and prepares it automatically.
- **Unobtrusive**: recognition runs at low priority; new versions are announced, never downloaded or installed by themselves.

## Install and use

### 1. Download the app

Get `GameSubOverlay-<version>-win64.zip` (about 180 MB) from
**[Releases](https://github.com/jimokulou2-ops/gamesub-overlay/releases)** and extract it anywhere,
for example `D:\GameSubOverlay`. Avoid `Program Files`.

### 2. Download the subtitle database

The database is made by the LocalizationPlus author. We keep a checked copy of every version in this repository's
releases, so the download keeps working even if the original page moves:

👉 **[Database downloads](https://github.com/jimokulou2-ops/gamesub-overlay/releases?q=mirror)** (original: [LocalizationPlus releases](https://github.com/liusihang/Veyra-LocalizationPlus/releases?q=database))

Pick the newest release titled **LocalizationPlus database … (mirror)** and download the four
`LocalizationPlus-Database-*.zip` files under *Assets*
(Radio, Music, NPC, Police; about 2.2 GB together). **Extract all four into the same folder**, for example `D:\GameSub`.

### 3. First start

Double-click `GameSubOverlay.exe`, click **Choose folder…** in the wizard and pick the folder you extracted to.
The app prepares the database once (about 7 GB unpacked, keep 12 GB free; usually a minute or two) and starts
listening. Later starts go straight to recognition.

### 4. Play

- Run the game in **windowed** or **borderless** mode. Exclusive fullscreen covers the overlay.
- The app lives in the tray (blue **Aa** icon); right-click for the menu. Pedestrians and police radio are switched on under **Recognition libraries**.
- Subtitles a bit early or late? Adjust **Subtitle timing**.

<details>
<summary><b>FAQ</b></summary>

| Problem | Fix |
|---|---|
| "Windows protected your PC" | Click **More info** → **Run anyway**. The app is not code-signed yet |
| Antivirus blocks it | `GameSubOverlay.exe` only starts `runtime\pythonw.exe`; allow the whole app folder |
| No subtitles at all | Tray → **Audio source**: pick the output device the game plays on; check the libraries you need are on |
| Subtitles not over the game | Tray → **Overlay position**: pick the game window by hand |
| Uninstall | Delete the app folder; settings are in `%APPDATA%\GameSubOverlay` |
| Wrong recognition to report | Turn on **Record while testing**, reproduce it, and attach the recording and a screenshot to an [issue](https://github.com/jimokulou2-ops/gamesub-overlay/issues) |

</details>

## Performance and testing

Recognition runs entirely on the CPU; **no GPU is used**. The table shows the cost of continuous searching
(before anything is recognised), which is what the backend pays the whole time the game runs.

Test machine: AMD Ryzen 7 9700X (8 cores / 16 threads), 32 GB RAM, audio replayed in real time, whole process tree measured:

| Libraries on | CPU (cores) | Of the whole CPU | Memory |
|---|---:|---:|---:|
| Radio + songs (**default**) | 0.5 | ~3% | 1.1 GB |
| Pedestrians only | 1.5 | ~9% | 1.3 GB |
| Police radio only (standard search) | 0.9 | ~6% | 2.9 GB |
| All four | 2.6 – 2.8 | 16 – 18% | 3.1 GB |

- "1 core" is one logical core at 100%. The default (radio + songs) has next to no effect on frame rate.
- Pedestrians and police radio are opt-in. **Fast police scan** in the tray finds new calls sooner for about 0.3 more cores.
- Memory is mostly search indexes, memory-mapped, so Windows can page them out under pressure.

**Tests**

- End-to-end recognition test: a small self-built fingerprint library is replayed through the full recognition and display path.
- Translation format checks on every pull request.
- Portable build smoke test: every release is compiled and packaged from source on a clean Windows runner, then the
  packaged app runs the end-to-end test.

Methods and numbers: [docs/BENCHMARK.md](docs/BENCHMARK.md). Hit-rate and latency tests on real game recordings are in progress.

## Languages and contributing

### Supported languages

| Language | Interface | Subtitles | Police card |
|---|:---:|:---:|:---:|
| English | ✅ | ✅ original lines | ✅ |
| 简体中文 | ✅ | ✅ all libraries | ✅ |
| 繁體中文 | ✅ | ✅ radio, songs; pedestrians and police converted from Simplified | ✅ converted |
| Español | ✅ | 🚧 waiting for community translations (untranslated lines show the English original) | ✅ fixed labels; descriptions in English |
| Your language? | [Help translate](translations/README.md) | [Help translate](translations/README.md) | [Help translate](translations/README.md) |

### Adding a language

Translations are plain CSV sheets that open in Excel, LibreOffice or any text editor. No programming needed:

1. **Interface**: copy a `translations/<lang>/ui.csv` and fill in the `translation` column. New languages appear in the menu automatically.
   Police card and caption labels ("Dispatch", "Radio:" …) are in `translations/<lang>/hud.csv`; start from the English one.
2. **Subtitles**: a tool exports a comparison sheet from *your own* copy of the database (English, Chinese, empty
   translation). Fill it in, import it, and pick the language in game to see it.
3. **Submit** a pull request on GitHub. CI checks the format; it is merged after review.

Step-by-step guide: **[translations/README.md](translations/README.md)** (English and Chinese).

> [!IMPORTANT]
> Out of respect for copyright the repository stores **only keys and translations**, never the game's own text;
> comparison sheets are generated on your computer. **Song lyrics are not accepted** (a translated lyric is a
> derivative of the song). **Police radio stays in English for now**: it is built from about 1.08 million
> combined fragments and can't be translated line by line.

### Other ways to help

- 🐞 **Report problems** in [Issues](https://github.com/jimokulou2-ops/gamesub-overlay/issues) with a screenshot, ideally with a **Record while testing** recording
- 🧪 **Test on your setup**: different GPUs, resolutions, audio devices and game versions are all welcome
- 💻 **Code**: development setup, packaging and releases in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md); plans in [docs/ROADMAP.md](docs/ROADMAP.md)

## Credits and licenses

This project is released under **[GPL-3.0](LICENSE)** and would not exist without:

| Project | Used for | License |
|---|---|---|
| [**Veyra-LocalizationPlus**](https://github.com/liusihang/Veyra-LocalizationPlus) (GameSub / LocalizationPlus) by liusihang | Fingerprint engine, native search libraries, HUD, subtitle database | GPL-3.0 |
| [**Veyra-NRVideo**](https://github.com/Likely7/Veyra-NRVideo) by Likely7 | The project LocalizationPlus is based on | GPL-3.0 |
| [Source Han Sans](https://github.com/adobe-fonts/source-han-sans), [Roboto Condensed](https://fonts.google.com/specimen/Roboto+Condensed) | HUD fonts | SIL OFL 1.1 |
| [Qt](https://www.qt.io/) / [PySide6](https://doc.qt.io/qtforpython-6/) | Overlay window and UI | LGPL-3.0 |
| [CPython](https://www.python.org/), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/), [Numba](https://numba.pydata.org/) / llvmlite | Runtime and signal processing | PSF, BSD |
| [OpenCC](https://github.com/BYVoid/OpenCC) ([opencc-python-reimplemented](https://github.com/yichen0831/opencc-python)) | Simplified → Traditional Chinese | Apache-2.0 |
| [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch), [python-soundfile](https://github.com/bastibe/python-soundfile), [python-sounddevice](https://github.com/spatialaudio/python-sounddevice), [zstandard](https://github.com/indygreg/python-zstandard), [psutil](https://github.com/giampaolo/psutil) | Audio capture, file I/O, system tools | MIT, BSD |

The code in `upstream/` is an unmodified copy of the upstream project, copyright its authors; see `upstream/UPSTREAM.json`.
The subtitle database is made by the LocalizationPlus author; it is not in the source tree, but an unmodified copy of
each version (with its SHA-256) is attached to this repository's releases. Details in [NOTICE.md](NOTICE.md). Third-party licenses shipped with the portable build are in
`runtime\LICENSE.txt` and `runtime\Lib\site-packages\*.dist-info`.

> Not affiliated with Rockstar Games, Take-Two Interactive or the Veyra project. GTA and related names are trademarks of their respective owners.

## 中文简介

**游戏字幕增强（GameSub Overlay）** 为 GTA VI PC 版的电台、播客、歌曲、路人对话和警方电台实时显示字幕：
可以只显示英文原文，也可以显示译文（目前有简体、繁体中文，其他语言由社区翻译），或两者同时显示。
它“听”电脑正在播放的游戏声音，用音纹识别认出是哪一段录音，再把字幕和警情卡叠加在游戏画面上，
不修改游戏、不注入进程、不读取内存。

- **安装**：从 [Releases](https://github.com/jimokulou2-ops/gamesub-overlay/releases) 下载 ZIP 解压，双击 `GameSubOverlay.exe`；
  首次运行按向导下载 [字幕数据库](https://github.com/jimokulou2-ops/gamesub-overlay/releases?q=mirror)（本仓库保存的副本，原始发布页在 [LocalizationPlus](https://github.com/liusihang/Veyra-LocalizationPlus/releases?q=database)）
  （四个 ZIP，约 2.2 GB，解压到同一个文件夹），程序会自动完成准备。
- **语言**：界面支持简体中文、繁體中文、English、Español，默认跟随 Windows；字幕语言单独选择，警情卡标签跟随字幕语言。
- **性能**：默认（电台 + 歌曲）约占半个 CPU 核心，四库全开约 2.7 核，不占用显卡。
- **翻译贡献**：见 [翻译指南](translations/README.md)（中英双语）。
