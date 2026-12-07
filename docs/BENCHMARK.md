# 性能基线（第 0 步）

测试日期：2026-12-07
上游版本：`liusihang/Veyra-LocalizationPlus@feab65c4`，数据库 `localizationplus-db-2026.12.7`（解压并准备后约 7 GB）
机器：AMD Ryzen 7 9700X（8 核 16 线程），31 GB 内存，Windows 11；原生 DLL 由 VS 2022 Build Tools 本地编译

## 方法

`bench/replay_bench.py` 调用上游自带的实时回放工具 `replay_grouped_worker.py`，走的是 Veyra 实际使用的
VASR 管道和四库识别代码，按实时速度回放 60 秒双声道 48 kHz 音频，每 0.5 秒用 psutil 采样整个进程树
（包括独立的警频检索子进程）。表中的 CPU 是启动 3 秒后到回放结束的稳态平均值，单位是“核”（1.0 = 一个逻辑核满载），
内存是进程树的私有提交内存（private bytes）。

测试音频由 `bench/make_synthetic.py` 生成：背景噪声、和弦、类语音调制噪声和警笛扫频。
**它永远不会命中任何库**，所以测到的是游戏运行时后端一直在付出的“持续搜索”成本；
命中后的跟踪和字幕显示成本要用真实游戏录音补测（见下文）。

## 结果

| 配置 | CPU 稳态均值（核） | p95 | 占整机 | 私有内存 | 进程数 |
|---|---|---|---|---|---|
| 四库全开，Veyra 默认（警频独立进程 + 快速检索） | 2.82 | 3.30 | 17.6% | 3.1 GB | 5 |
| 四库全开，警频独立进程 + 标准检索（`GAMESUB_POLICE_FAST_SCAN=0`） | 2.61 | 3.06 | 16.3% | 3.1 GB | 5 |
| 四库全开，警频旧路径（`GAMESUB_GROUPED_COMPAT=0`） | 2.35 | 2.66 | 14.7% | 2.0 GB | 1–2 |
| 仅电台 + 歌曲 | 0.49 | 0.63 | 3.1% | 1.1 GB | 1 |
| 仅路人 NPC | 1.47 | 1.74 | 9.2% | 1.3 GB | 1 |
| 仅警频，独立进程 + 快速 | 1.22 | 1.41 | 7.6% | 2.9 GB | 5 |
| 仅警频，独立进程 + 标准 | 0.90 | 1.06 | 5.6% | 2.9 GB | 5 |
| 仅警频，旧路径 | 0.74 | 0.85 | 4.6% | 1.8 GB | 1–2 |

启动时间：只开电台和歌曲几乎是瞬间；开警频库约 4–5 秒（加载 2 GB 级索引）。

## 结论

- **路人 NPC 是最贵的一路**（约 1.5 核），其次是警频（0.7–1.2 核），电台和歌曲很便宜（两库合计约 0.5 核）。
- 警频的“独立进程快速检索”比旧路径多花约 0.5 核、多约 1 GB 内存，换来的是更快发现新的警频；“标准检索”能省约 0.3 核。
- 全部打开时约 2.4–2.8 核，在 8 核机器上约占整机 15–18%。对 CPU 很吃紧的模拟器或移植版，建议默认只开电台和歌曲，
  其他库由用户按需打开。
- 内存是 1–3 GB，主要是索引和 numba/scipy 运行库；索引用内存映射，系统内存紧张时可以换出。
- 识别后端完全不使用 GPU。

## 待补测：真实游戏录音

1. 进入游戏，用 `uv run python bench/record_loopback.py --list` 找到游戏使用的输出设备，
   再用 `uv run python bench/record_loopback.py D:/gamesub-overlay-data/audio/gameplay.wav --seconds 300 --device <编号>`
   录 5 分钟（开车听电台、街上有路人、最好有警察追捕）。
2. 用同样的配置回放：
   `uv run python bench/replay_bench.py --resources <GameSub>/resources.json --audio <gameplay.wav> --seconds 300 --label gameplay-all --env GAMESUB_GROUPED_COMPAT=process`
3. 同时对比 `caption_ids`，确认识别命中、延迟和误报情况。

原始数据在 `bench/results/`（不进 git）。
