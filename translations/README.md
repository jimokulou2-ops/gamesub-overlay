# Translating GameSub Overlay / 翻译指南

[English](#english) · [中文](#中文)

## English

There are three things you can translate. All are plain CSV files that you can open in Excel,
LibreOffice or any text editor.

| What | File | Who sees it |
|---|---|---|
| Tray menu and notifications | `translations/<lang>/ui.csv` | everyone using that interface language |
| Police card and caption labels | `translations/<lang>/hud.csv` | everyone who picks that subtitle language |
| Subtitles (radio hosts and ads, pedestrians) | `translations/<lang>/radio/*.csv`, `translations/<lang>/npc/*.csv` | everyone who picks that subtitle language |

`<lang>` is a language code such as `es`, `fr`, `pt-BR` or `de`. Simplified/Traditional
Chinese come with the database and English needs no translation (the original lines are shown).

### What we do not accept

- **Song lyrics** (`music`): copyrighted. Songs keep showing their original lyrics.
- **Police radio** (`police`): built from about a million combined phrases, so it stays in English for now.
- **The game's English text**: the repository stores only *keys* and *translations*. Your
  comparison sheet (below) holds the English and Chinese lines, comes from *your own*
  copy of the database and lives in `work/`, which is never committed.

### Interface (`ui.csv`)

Two columns: `source` (English, do not change) and `translation`. Keep `{placeholders}`
such as `{error}` exactly as they are. An empty translation falls back to English.

- Start a new language: `uv run python scripts/update_ui_strings.py --add fr`, then fill in
  `translations/fr/ui.csv`. It appears in the tray menu under *Language → Interface*.
- Check: `uv run python scripts/update_ui_strings.py --check`

### Police card and caption labels (`hud.csv`)

The HUD comes from upstream with its labels in Chinese. Two columns: `source` (the Chinese label,
do not change) and `translation`. Start from `translations/en/hud.csv`: copy it to
`translations/<lang>/hud.csv` and translate what you can. Anything missing falls back to English.

- `{n}` stands for a number, any other `{name}` for text that is translated too:
  `{unit}在途` → `{unit} en route`, `{n}秒前` → `{n}s ago`. You may drop a placeholder but not invent one.
- Put text containing commas in `"quotes"`. Lines starting with `#` are comments.
- The card is at most 300 pixels wide (as wide as the minimap), so keep labels short.
- Place names, vehicles and clothing are not in the file: they are paired up from your own police
  database (English only) and cached in `<GameSub>/languages/police-terms.en.json`.
- Labels the program could not translate during a session are listed in
  `%APPDATA%\GameSubOverlay\hud-untranslated-<lang>.txt`: a good to-do list.
- Check: `uv run python scripts/update_ui_strings.py --check` (also checks `hud.csv`).

### Subtitles

You need the program set up (see the main README) and the GameSub database downloaded.

1. **Export a comparison sheet** from your own database:

   ```
   uv run gamesub-subpack export es radio
   ```

   This writes `work/es/radio.csv` with the columns
   `key, check, start, end, english, chinese, translation`. Lines that are already
   translated in the repository are filled in. Lines whose English text changed since they
   were translated start with `[STALE]`: check them and remove the marker.

2. **Translate** in the `translation` column. Leave the other columns alone. One subtitle
   per cell, no line breaks. Leave a cell empty to skip a line (it is shown in English);
   clear a cell to delete an existing translation. Save as CSV (UTF-8).

3. **Import** your work into the repository files:

   ```
   uv run gamesub-subpack import work/es/radio.csv
   ```

4. **Try it in game**: in the tray menu pick *Language → Subtitles → Español*. The app
   compiles the translations by itself when they change, and translated lines show the
   translation with the English original. `uv run gamesub-subpack build es` does the same by hand.

5. **Check and send a pull request**:

   ```
   uv run gamesub-subpack check es --data <your GameSub folder>
   ```

   Commit only `translations/`. CI runs `gamesub-subpack check` on every pull request
   (format only, it has no game data).

### The repository format

`translations/<lang>/<library>/0.csv … f.csv`, three columns:

| column | meaning |
|---|---|
| `key` | `<audio_id>#<n>`: the n-th subtitle line (by start time) of that audio file |
| `check` | first 6 hex digits of SHA-1 of the English line; when the database changes a line, its translation is marked stale instead of being shown on the wrong line |
| `translation` | your text |

Rows are spread over 16 files by the first hex digit of SHA-1(`audio_id`) and sorted by key,
so pull requests stay small and rarely conflict. `gamesub-subpack import` and
`gamesub-subpack check --fix` write that form for you; if you edit these files by hand,
save them as UTF-8 without BOM with LF line endings.

## 中文

可以翻译三样东西，都是普通的 CSV 文件，用 Excel、WPS、LibreOffice 或文本编辑器都能打开。

| 内容 | 文件 | 作用 |
|---|---|---|
| 托盘菜单和提示 | `translations/<语言>/ui.csv` | 界面语言 |
| 警情卡和字幕前缀 | `translations/<语言>/hud.csv` | 字幕语言 |
| 字幕（电台主持和广告、路人对话） | `translations/<语言>/radio/*.csv`、`translations/<语言>/npc/*.csv` | 字幕语言 |

`<语言>` 是语言代码，比如 `es`、`fr`、`pt-BR`、`de`。简体、繁体中文随数据库提供，英文不用翻译（直接显示原文）。

### 不接受的内容

- **歌词**（`music`）：有版权，歌曲始终显示原歌词。
- **警方电台**（`police`）：约 108 万句由片段拼成，暂时保持英文。
- **游戏英文原文**：仓库只存 *key* 和 *译文*。下面说的对照表里有英文和中文，它由你**自己**下载的数据库生成，放在 `work/` 里，永远不提交。

### 界面（`ui.csv`）

两列：`source`（英文，不要改）和 `translation`（译文）。`{error}` 这类花括号占位符要原样保留，留空就显示英文。

- 新增一种语言：`uv run python scripts/update_ui_strings.py --add fr`，然后填 `translations/fr/ui.csv`，托盘菜单“语言 → 界面”里会自动出现。
- 检查：`uv run python scripts/update_ui_strings.py --check`

### 警情卡和字幕前缀（`hud.csv`）

上游 HUD 的标签是写死的中文。两列：`source`（中文标签，不要改）和 `translation`。从 `translations/en/hud.csv` 复制一份到 `translations/<语言>/hud.csv` 再翻，没翻的会回落到英文。

- `{n}` 代表数字，其他 `{名字}` 代表会继续翻译的文字：`{unit}在途` → `{unit} en route`。占位符可以省略，不能新造。
- 含逗号的文字用英文双引号括起来；`#` 开头的行是注释。
- 警情卡最宽 300 像素（和小地图一样宽），标签尽量短。
- 地名、车型、服装不在文件里：程序从你自己的警方数据库配对出英文词条，缓存在 `<GameSub>/languages/police-terms.en.json`。
- 运行时没翻到的标签记在 `%APPDATA%\GameSubOverlay\hud-untranslated-<语言>.txt`，可以当待办清单。
- 检查：`uv run python scripts/update_ui_strings.py --check`（也会检查 `hud.csv`）。

### 字幕

先按主 README 装好程序并下载 GameSub 数据库。

1. **导出对照表**（用你自己的数据库生成）：`uv run gamesub-subpack export es radio`
   生成 `work/es/radio.csv`，列为 `key, check, start, end, english, chinese, translation`。仓库里已有的译文会自动填好；英文原句改过的行以 `[STALE]` 开头，核对后删掉这个标记即可。
2. **翻译**：只填 `translation` 列，其他列别动。一格一句，不要换行。留空就是跳过（显示英文），清空已有译文就是删除。保存为 CSV（UTF-8）。
3. **导入**到仓库文件：`uv run gamesub-subpack import work/es/radio.csv`
4. **进游戏试**：托盘菜单选“语言 → 字幕 → Español”。译文有变化时程序会自动重新编译；已翻译的行显示译文加英文原文。也可以手动运行 `uv run gamesub-subpack build es`。
5. **检查并提 PR**：`uv run gamesub-subpack check es --data <你的 GameSub 目录>`，只提交 `translations/`。每个 PR 都会由 CI 自动运行格式检查（CI 没有游戏数据，只查格式）。

### 仓库里的格式

`translations/<语言>/<库>/0.csv … f.csv`，三列：

| 列 | 含义 |
|---|---|
| `key` | `<audio_id>#<n>`：该音频按开始时间排的第 n 句 |
| `check` | 英文原句 SHA-1 的前 6 位；数据库改了这一句时，旧译文会被标记为过期，而不是显示到错的句子上 |
| `translation` | 译文 |

行按 SHA-1(`audio_id`) 的首位分到 16 个文件里并按 key 排序，这样 PR 小、不容易冲突。`gamesub-subpack import` 和 `gamesub-subpack check --fix` 会自动写成这种格式；手改的话请存为无 BOM 的 UTF-8、LF 换行。
