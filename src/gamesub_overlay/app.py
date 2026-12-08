"""Tray application: owns the audio source, backend worker, HUD state and overlay window."""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QGuiApplication, QIcon, QPainter, QPixmap, QColor, QFont
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon

from . import __version__, demo, overlay
from .capture import FileSource, LoopbackSource, list_loopback_devices
from .config import LIBRARIES, MONITOR, Settings, any_library_enabled, settings_dir
from .hudstate import HudState
from .worker import Worker

SHORT_NAMES = dict(radio='电台', music='歌曲', npc='路人', police='警频')
LIBRARY_NAMES = dict(radio='电台 / 播客', music='歌曲歌词', npc='路人 NPC（较耗 CPU）', police='警用频道（较耗 CPU 和内存）')


def _icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor('#1f6feb'))
    p.setPen(QColor(0, 0, 0, 0))
    p.drawRoundedRect(4, 4, 56, 56, 12, 12)
    p.setPen(QColor('white'))
    p.setFont(QFont('Microsoft YaHei', 26, QFont.Weight.Bold))
    p.drawText(pix.rect(), 0x84, '字')  # AlignCenter
    p.end()
    return QIcon(pix)


class OverlayApp:
    def __init__(self, app: QApplication, settings: Settings, *, replay=None, replay_start=0.0,
                 loop=False, demo_mode=False, settings_path=None):
        self.app = app
        self.settings = settings
        self.settings_path = settings_path
        self.replay = replay
        self.replay_start = replay_start
        self.loop = loop
        self.demo_mode = demo_mode
        self.source = None
        self.worker: Worker | None = None
        self.status = ''
        self.state = HudState(settings)
        self.window = overlay.HudWindow()
        self._pushed_revision = -1
        self._last_police_push = 0
        self._target_hwnd = None
        self._demo_index = 0

        self.tray = QSystemTrayIcon(_icon())
        self.tray.setToolTip('GameSub Overlay')
        self.menu = QMenu()
        self.tray.setContextMenu(self.menu)
        self.menu.aboutToShow.connect(self._build_menu)
        self.tray.show()

        self.timer = QTimer(interval=33, timeout=self._tick)
        self.geometry_timer = QTimer(interval=250, timeout=self._update_geometry)
        self._update_geometry()
        self.window.show_overlay()
        self.timer.start()
        self.geometry_timer.start()
        if demo_mode:
            self.demo_timer = QTimer(interval=4000, timeout=self._next_demo)
            self.demo_timer.start()
            self._next_demo()
            self._set_status('演示模式：显示示例字幕，不识别声音')
        else:
            self.start()

    # -- lifecycle ---------------------------------------------------------------------
    def save(self):
        self.settings.save(self.settings_path)

    def _set_status(self, text: str):
        self.status = text
        self.tray.setToolTip(f'GameSub Overlay\n{text}'[:127])

    def ensure_data_dir(self) -> bool:
        if self.settings.data_dir and self.settings.manifest().is_file():
            return True
        QMessageBox.information(None, 'GameSub Overlay',
                                '请选择 LocalizationPlus 数据库目录（包含 resources.json 的 GameSub 文件夹）。\n'
                                '数据库需先下载并准备，见 README。')
        folder = QFileDialog.getExistingDirectory(None, '选择 GameSub 数据库目录')
        if folder and (Path(folder) / 'resources.json').is_file():
            self.settings.data_dir = folder
            self.save()
            return True
        if folder:
            QMessageBox.warning(None, 'GameSub Overlay', '该目录下没有 resources.json。')
        return False

    def start(self):
        self.stop()
        if not self.ensure_data_dir():
            self._set_status('未设置数据库目录')
            return
        if not any_library_enabled(self.settings):
            self._set_status('所有识别库都已关闭')
            return
        try:
            if self.replay:
                self.source = FileSource(self.replay, self.replay_start, self.loop)
            else:
                self.source = LoopbackSource(self.settings.device)
        except Exception as exc:  # device missing, unsupported format...
            self._set_status(f'无法打开音频：{exc}')
            self.tray.showMessage('GameSub Overlay', self.status)
            return
        try:
            self.worker = Worker(self.settings, self.source)
        except Exception as exc:
            self._set_status(f'无法启动识别后端：{exc}')
            self.tray.showMessage('GameSub Overlay', self.status)
            self.source.close()
            self.source = None
            return
        self._set_status(f'正在加载字幕资源…（{self.source.name}）')

    def stop(self):
        if self.worker:
            self.worker.close()
            self.worker = None
        if self.source:
            self.source.close()
            self.source = None
        self.state.clear()

    def restart(self):
        recording = self.source.recording if self.source else False
        self.start()
        if recording and self.source:
            self.toggle_recording(True)

    def quit(self):
        self.timer.stop()
        self.stop()
        self.save()
        self.tray.hide()
        self.app.quit()

    # -- periodic work ---------------------------------------------------------------
    def _tick(self):
        w = self.worker
        if w is not None:
            for event in w.poll_events():
                kind = event.get('event')
                if kind == '_failed':
                    self._set_status(event['message'])
                    self.tray.showMessage('GameSub Overlay', event['message'], QSystemTrayIcon.MessageIcon.Warning)
                    self.stop()
                    break
                if kind == '_gap':
                    self.state.on_gap()
                else:
                    self.state.apply(event)
            if self.worker is not None:
                status = w.status
                on = [SHORT_NAMES[n] for n in LIBRARIES if self.settings.libraries.get(n)]
                off = [SHORT_NAMES[n] for n in LIBRARIES if not self.settings.libraries.get(n)]
                status += '\n已开：' + '、'.join(on) + ('；未开：' + '、'.join(off) if off else '')
                if self.source and self.source.recording:
                    status += '（录音中）'
                if isinstance(self.source, FileSource) and self.source.finished:
                    status += '（回放结束）'
                if status != self.status:
                    self._set_status(status)
        if not self.demo_mode:
            self.state.expire()
        police_tick = self.state.has_police and (self._ms() - self._last_police_push >= 250)
        if self.state.revision != self._pushed_revision or police_tick:
            self._pushed_revision = self.state.revision
            self._last_police_push = self._ms()
            self.window.set_state(self.state.snapshot(self.window.devicePixelRatio()))

    @staticmethod
    def _ms():
        from time import monotonic
        return monotonic() * 1000

    def _update_geometry(self):
        s = self.settings
        rect = None
        hidden = False
        if s.target_process != MONITOR:
            patterns = [s.target_process] if s.target_process else s.game_processes
            hwnd = self._target_hwnd
            if hwnd is None or not overlay.user32 or not overlay.user32.IsWindow(hwnd) or overlay.is_minimized(hwnd):
                hwnd = self._target_hwnd = overlay.find_window(patterns)
            if hwnd:
                if overlay.is_minimized(hwnd):
                    hidden = True
                else:
                    phys = overlay.client_rect(hwnd)
                    if phys is not None:
                        rect = overlay.physical_to_logical(phys)
        if hidden:
            if self.window.isVisible():
                self.window.hide()
            return
        if rect is None:
            rect = overlay.monitor_rect(s.monitor)
        if s.fit_16x9:
            rect = overlay.fit_aspect(rect)
        self.window.place(rect)
        if not self.window.isVisible():
            self.window.show_overlay()
        self.window.keep_on_top()

    @property
    def following(self) -> str:
        """Description of what the overlay currently covers, for the menu."""
        if self._target_hwnd and self.settings.target_process != MONITOR:
            return 'game'
        return 'monitor'

    def _next_demo(self):
        kind = demo.DEMO_KINDS[self._demo_index % len(demo.DEMO_KINDS)]
        self._demo_index += 1
        sample = demo.sample_state(kind)
        self.state.caption = sample.get('caption')
        self.state.music = sample.get('music')
        self.state.police = sample.get('policeStatus')
        self.state.revision += 1

    # -- actions -------------------------------------------------------------------------
    def toggle_library(self, name: str, on: bool):
        self.settings.libraries[name] = on
        self.save()
        self.restart()

    def toggle_recording(self, on: bool):
        if not self.source:
            return
        if on:
            folder = Path(self.settings.record_dir or (Path.home() / 'Music' / 'GameSubOverlay'))
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"gameplay-{datetime.now():%Y%m%d-%H%M%S}.wav"
            self.source.start_recording(path)
            self.tray.showMessage('GameSub Overlay', f'开始录音：{path}')
            self._record_path = path
        else:
            self.source.stop_recording()
            self.tray.showMessage('GameSub Overlay', f'录音已保存：{getattr(self, "_record_path", "")}')

    def set_and_restart(self, **values):
        for k, v in values.items():
            setattr(self.settings, k, v)
        self.save()
        self.restart()

    def set_display(self, **values):
        for k, v in values.items():
            setattr(self.settings, k, v)
        self.save()
        self.state.revision += 1

    def set_offset(self, value: int):
        self.settings.offset_ms = max(-5000, min(5000, value))
        self.save()
        if self.worker:
            self.worker.set_offset(self.settings.offset_ms)
        self.state.clear()

    def set_npc_mode(self, mode: int):
        if self.worker:
            self.worker.set_npc_mode(mode)
        else:
            self.settings.npc_mode = mode
        self.save()

    def choose_data_dir(self):
        folder = QFileDialog.getExistingDirectory(None, '选择 GameSub 数据库目录', self.settings.data_dir)
        if folder:
            if not (Path(folder) / 'resources.json').is_file():
                QMessageBox.warning(None, 'GameSub Overlay', '该目录下没有 resources.json。')
                return
            self.set_and_restart(data_dir=folder)

    def choose_layout(self):
        path, _ = QFileDialog.getOpenFileName(None, '选择 HUD 布局文件', '', 'hud-layout.json (*.json)')
        self.settings.custom_layout = path or ''
        self.save()
        from .hudstate import _load_custom_layout
        self.state.custom_layout = _load_custom_layout(self.settings.custom_layout)
        self.state.revision += 1
        if path and self.state.custom_layout is None:
            QMessageBox.warning(None, 'GameSub Overlay', '布局文件无效，已使用内置布局。')

    # -- menu ------------------------------------------------------------------------------
    def _check(self, menu, text, checked, slot, enabled=True):
        action = QAction(text, menu, checkable=True, checked=checked, enabled=enabled)
        action.toggled.connect(slot)
        menu.addAction(action)
        return action

    def _radio_group(self, menu, options, current, slot):
        group = QActionGroup(menu)
        for value, text in options:
            action = QAction(text, menu, checkable=True, checked=value == current)
            action.triggered.connect(lambda _=False, v=value: slot(v))
            group.addAction(action)
            menu.addAction(action)

    def _build_menu(self):
        m, s = self.menu, self.settings
        m.clear()
        m.addAction(QAction(self.status or 'GameSub Overlay', m, enabled=False))
        m.addSeparator()

        libs = m.addMenu('识别库')
        for name in LIBRARIES:
            self._check(libs, LIBRARY_NAMES[name], s.libraries.get(name, False),
                        lambda on, n=name: self.toggle_library(n, on), enabled=not self.demo_mode)
        libs.addSeparator()
        self._check(libs, '警频快速检索（更快发现，多约 0.3 核）', s.police_fast_scan,
                    lambda on: self.set_and_restart(police_fast_scan=on))
        npc = libs.addMenu('路人模式')
        self._radio_group(npc, [(1, '补全（默认）'), (0, '精准（更少误报）')], s.npc_mode, self.set_npc_mode)

        rec = self._check(m, '同时录音（测试用）', bool(self.source and self.source.recording),
                          self.toggle_recording, enabled=self.source is not None)
        rec.setToolTip('把识别用的声音同时保存为 WAV，便于回放复现问题')

        disp = m.addMenu('字幕显示')
        self._radio_group(disp.addMenu('语言'), [(0, '中文优先'), (2, '中英双语'), (1, '仅原文')],
                          s.display_mode, lambda v: self.set_display(display_mode=v))
        self._radio_group(disp.addMenu('字号'), [(0, '小'), (1, '中'), (2, '大')], s.size,
                          lambda v: self.set_display(size=v))
        self._radio_group(disp.addMenu('对白位置'), [('belowOfficial', '底部'), ('aboveOfficial', '底部偏上'),
                                                     ('top', '顶部')], s.position, lambda v: self.set_display(position=v))
        self._radio_group(disp.addMenu('歌词位置'), [('right', '右侧'), ('left', '左侧'), ('top', '顶部'),
                                                     ('bottom', '底部')], s.music_position,
                          lambda v: self.set_display(music_position=v))
        self._radio_group(disp.addMenu('警情卡'), [(1, '显示'), (0, '隐藏')], s.police_display_mode,
                          lambda v: self.set_display(police_display_mode=v))
        self._radio_group(disp.addMenu('警频位置'), [('topLeft', '左上'), ('bottomRight', '右下'),
                                                     ('aboveMinimap', '小地图上方'), ('belowWanted', '通缉星下方')],
                          s.police_radio_position,
                          lambda v: self.set_display(police_radio_position=v, police_position=v if v in ('topLeft', 'bottomRight') else s.police_position,
                                                     police_status_position=v if v in ('topLeft', 'bottomRight') else s.police_status_position))
        self._check(disp, '减少动画', s.reduced_motion, lambda on: self.set_display(reduced_motion=on))
        disp.addAction('使用自定义布局文件…', self.choose_layout)
        if s.custom_layout:
            disp.addAction('取消自定义布局', self.choose_layout_clear)

        off = m.addMenu(f'字幕时差：{s.offset_ms:+d} ms')
        for delta, text in ((-500, '延后 500 ms'), (-100, '延后 100 ms'), (100, '提前 100 ms'), (500, '提前 500 ms')):
            off.addAction(text, lambda d=delta: self.set_offset(s.offset_ms + d))
        off.addAction('归零', lambda: self.set_offset(0))

        place = m.addMenu('叠加位置')
        found = '（已找到游戏窗口）' if self.following == 'game' and not s.target_process else ''
        self._radio_group(place, [('', f'自动：跟随游戏窗口{found}'), (MONITOR, '整个显示器')] +
                          [(name, f'跟随窗口：{name}') for name in self._window_choices()],
                          s.target_process, lambda v: self._set_target(v))
        place.addSeparator()
        self._check(place, '限制在 16:9 画面内', s.fit_16x9,
                    lambda on: (setattr(s, 'fit_16x9', on), self.save(), self._update_geometry()))
        screens = QGuiApplication.screens()
        if len(screens) > 1:
            mon = place.addMenu('显示器')
            self._radio_group(mon, [(i, f'{i + 1}: {sc.name()}') for i, sc in enumerate(screens)], s.monitor,
                              lambda v: (setattr(s, 'monitor', v), self.save(), self._update_geometry()))

        if not self.replay and not self.demo_mode:
            dev = m.addMenu('音频来源')
            try:
                devices = list_loopback_devices()
            except Exception:
                devices = []
            self._radio_group(dev, [(None, '默认输出设备')] +
                              [(i, f'{name}（{rate} Hz，{ch} 声道）') for i, name, rate, ch, _ in devices],
                              s.device, lambda v: self.set_and_restart(device=v))

        m.addSeparator()
        m.addAction('数据库目录…', self.choose_data_dir)
        m.addAction('打开录音文件夹', lambda: self._open(Path(s.record_dir or (Path.home() / 'Music' / 'GameSubOverlay'))))
        m.addAction('打开设置文件夹', lambda: self._open(settings_dir()))
        m.addAction('重新启动识别', self.restart)
        m.addSeparator()
        m.addAction(f'退出（v{__version__}）', self.quit)

    def choose_layout_clear(self):
        self.settings.custom_layout = ''
        self.save()
        self.state.custom_layout = None
        self.state.revision += 1

    def _window_choices(self):
        names = {name for _, name, _ in overlay.top_level_windows() if name and name.lower() not in (
            'explorer.exe', 'textinputhost.exe', 'applicationframehost.exe', 'systemsettings.exe')}
        if self.settings.target_process and self.settings.target_process != MONITOR:
            names.add(self.settings.target_process)
        return sorted(names, key=str.lower)

    def _set_target(self, name: str):
        self.settings.target_process = name
        self._target_hwnd = None
        self.save()
        self._update_geometry()

    @staticmethod
    def _open(path: Path):
        path.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
