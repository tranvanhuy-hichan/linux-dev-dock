"""Trang chủ: tài nguyên, ổ đĩa, thiết bị âm thanh và công cụ nhanh."""
import shutil
import subprocess
from collections import deque

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Adw, Gio, GLib, Gtk, Pango, PangoCairo  # noqa: E402

from ..lib import devices as DV  # noqa: E402
from ..lib.sysmon import Monitor  # noqa: E402
from ..ui import Page, Sparkline, bar, bg, button, clear, content_box, duration, hbox, human, icon_btn, label, rate, vbox  # noqa: E402


BLUE, AMBER, RED = (0.84, 0.96, 0.37), (0.90, 0.65, 0.04), (0.88, 0.10, 0.14)


class DotReadout(Gtk.DrawingArea):
    """Số liệu CPU hiển thị bằng các điểm ảnh sáng."""
    DIGITS = {
        '0': ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
        '1': ('00100', '01100', '00100', '00100', '00100', '00100', '01110'),
        '2': ('01110', '10001', '00001', '00010', '00100', '01000', '11111'),
        '3': ('11110', '00001', '00001', '01110', '00001', '00001', '11110'),
        '4': ('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
        '5': ('11111', '10000', '10000', '11110', '00001', '00001', '11110'),
        '6': ('01110', '10000', '10000', '11110', '10001', '10001', '01110'),
        '7': ('11111', '00001', '00010', '00100', '01000', '01000', '01000'),
        '8': ('01110', '10001', '10001', '01110', '10001', '10001', '01110'),
        '9': ('01110', '10001', '10001', '01111', '00001', '00001', '01110'),
        '—': ('00000', '00000', '00000', '11111', '00000', '00000', '00000'),
    }

    def __init__(self):
        super().__init__(content_width=130, content_height=126, css_classes=['dot-readout'])
        self.text = '—'
        self.set_draw_func(self._draw)

    def set_text(self, value):
        self.text = value.rstrip('%')
        self.queue_draw()

    def _draw(self, _widget, cr, width, height):
        import math
        digits = [self.DIGITS.get(char, self.DIGITS['—']) for char in self.text[:3]]
        step = min(width / (len(digits) * 6 + 1), height / 8)
        offset = (width - (len(digits) * 6 - 1) * step) / 2
        top = (height - 7 * step) / 2
        pitch = 6
        cr.set_source_rgba(.55, .55, .55, .12)
        for y in range(int(height / pitch)):
            for x in range(int(width / pitch)):
                cr.arc((x + .5) * pitch, (y + .5) * pitch, 1.65, 0, 2 * math.pi)
                cr.fill()
        cr.set_source_rgb(*BLUE)
        for i, digit in enumerate(digits):
            for y, row in enumerate(digit):
                for x, bit in enumerate(row):
                    if bit == '1':
                        cr.arc(offset + (i * 6 + x + .5) * step, top + (y + .5) * step,
                               step * .33, 0, 2 * math.pi)
                        cr.fill()


class Gauge(Gtk.DrawingArea):
    """Thanh đo tải với số phần trăm và hoạt ảnh mượt."""

    def __init__(self, size=96, invert=False):
        super().__init__(content_width=size, content_height=33, hexpand=True)
        self.frac, self.shown, self.text, self.invert, self._anim = 0.0, 0.0, '—', invert, None
        self.set_draw_func(self._draw)

    def set(self, frac, text):
        frac = max(0.0, min(1.0, frac))
        self.text = text
        if abs(frac - self.frac) < 0.002:
            self.queue_draw()
            return
        start = self.shown
        self.frac = frac
        if self._anim:
            self._anim.skip()
        self._anim = Adw.TimedAnimation.new(self, start, frac, 450, Adw.CallbackAnimationTarget.new(self._step))
        self._anim.set_easing(Adw.Easing.EASE_OUT_CUBIC)
        self._anim.play()

    def _step(self, v):
        self.shown = v
        self.queue_draw()

    def _draw(self, _a, cr, w, h):
        fg = self.get_color()
        layout = self.create_pango_layout(self.text)
        layout.set_font_description(Pango.FontDescription('Monospace Bold 17'))
        cr.set_source_rgb(fg.red, fg.green, fg.blue)
        cr.move_to(0, 0)
        PangoCairo.show_layout(cr, layout)
        cr.set_line_cap(1)
        cr.set_line_width(5)
        cr.set_source_rgba(fg.red, fg.green, fg.blue, .15)
        cr.move_to(3, h - 4)
        cr.line_to(max(3, w - 3), h - 4)
        cr.stroke()
        level = 1 - self.shown if self.invert else self.shown
        color = BLUE if level < .65 else AMBER if level < .85 else RED
        cr.set_source_rgb(*(color if fg.red > .5 else (.20, .25, .06)))
        cr.move_to(3, h - 4)
        cr.line_to(3 + max(0, w - 6) * self.shown, h - 4)
        cr.stroke()


def gauge_card(title, gauge, spark=None):
    """Thẻ số liệu với thanh tải ngang."""
    box = vbox(4, css_classes=['card', 'gauge-card', 'resource-tile'])
    t = label(title, ['tile-title'], ellipsize=3)
    big = label('—', ['mono', 'caption'], ellipsize=3)
    sub = label('', ['dim-label', 'mono', 'caption'], ellipsize=3, max_width_chars=20)
    for widget in (t, gauge, big, sub):
        box.append(widget)
    if spark is not None:
        box.append(spark)
    return box, t, big, sub


class DashboardPage(Page):
    def __init__(self, window):
        super().__init__(window)
        self.mon = Monitor()
        self.hist = {'cpu': deque(maxlen=60), 'mem': deque(maxlen=60)}
        self.snap = None
        self.busy = set()
        self.volume_monitor = Gio.VolumeMonitor.get()
        self.ejecting = set()
        self.hdr_end = [icon_btn('view-refresh-symbolic', 'Làm mới tất cả', self.refresh_all)]

        sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        root = content_box(10)
        root.set_margin_bottom(18)
        root.add_css_class('dashboard-layout')
        grid = Gtk.Grid(column_spacing=10, column_homogeneous=True, hexpand=True)
        left_col = vbox(8, hexpand=True)
        right_col = vbox(8, hexpand=True)
        grid.attach(left_col, 0, 0, 2, 1)
        grid.attach(right_col, 2, 0, 1, 1)
        root.append(grid)

        # --- thông tin máy và biểu đồ trực tiếp
        main = vbox(8, css_classes=['card', 'monitor-panel'])
        top = hbox(10)
        info = vbox(2, hexpand=True)
        self.title = label('', ['hero-title'], ellipsize=3)
        self.sub = label('', ['dim-label', 'caption'], ellipsize=3)
        info.append(self.title)
        info.append(self.sub)
        top.append(info)
        main.append(top)
        self.drive_box = vbox(4)
        main.append(self.drive_box)
        chart = hbox(8, css_classes=['chart-panel'])
        readout = vbox(1)
        readout.append(label('CPU · %', ['mono', 'caption', 'dim-label']))
        self.cpu_readout = DotReadout()
        readout.append(self.cpu_readout)
        chart.append(readout)
        trends = vbox(4, hexpand=True)
        trends.append(label('CPU · lịch sử tải', ['mono', 'dim-label', 'caption']))
        self.sp_cpu = Sparkline((.84, .96, .37), 87, 100)
        self.sp_mem = Sparkline((.77, .79, .81), 34, 100)
        self.sp_cpu.add_css_class('monitor-chart')
        self.sp_mem.add_css_class('monitor-chart')
        trends.append(self.sp_cpu)
        trends.append(label('RAM · %', ['mono', 'dim-label', 'caption']))
        trends.append(self.sp_mem)
        chart.append(trends)
        main.append(chart)
        io = hbox(8, homogeneous=True)
        self.disk_read = label('Đọc —', ['mono', 'caption'], ellipsize=3)
        self.disk_write = label('Ghi —', ['mono', 'caption'], ellipsize=3)
        for metric in (self.disk_read, self.disk_write):
            metric.add_css_class('io-tile')
            io.append(metric)
        main.append(io)
        left_col.append(main)

        # --- thông số phần cứng
        tiles = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        self.g_cpu, self.g_mem, self.g_disk, self.g_gpu = Gauge(75), Gauge(75), Gauge(75), Gauge(75)
        self.c_cpu = gauge_card('CPU', self.g_cpu)
        self.c_mem = gauge_card('RAM', self.g_mem)
        self.c_disk = gauge_card('Ổ đĩa', self.g_disk)
        self.c_net = gauge_card('GPU', self.g_gpu)
        self.c_cpu[0].add_css_class('cpu-tile')
        self.c_mem[0].add_css_class('ram-tile')
        self.c_net[0].add_css_class('gpu-tile')
        self.c_disk[0].add_css_class('disk-tile')
        for i, c in enumerate((self.c_cpu, self.c_net, self.c_mem, self.c_disk)):
            tiles.attach(c[0], i % 2, i // 2, 1, 1)
        right_col.append(tiles)
        network = vbox(5, css_classes=['card', 'monitor-panel'])
        network.append(label('Mạng', ['tile-title']))
        self.network_rate = label('↓ —    ↑ —', ['network-rate', 'mono'], ellipsize=3)
        network.append(self.network_rate)
        right_col.append(network)
        disks = vbox(8, css_classes=['card', 'monitor-panel'], vexpand=True)
        disk_head = hbox(4)
        disk_head.append(label('Ổ đĩa & dung lượng', ['section-title'], hexpand=True))
        disks.append(disk_head)
        self.disk_rows = vbox(7)
        disks.append(self.disk_rows)
        right_col.append(disks)

        # --- thiết bị kết nối và âm thanh
        device_panel = vbox(8, css_classes=['card', 'monitor-panel'], vexpand=True)
        self.devices_stack = Gtk.Stack()
        switcher = Gtk.StackSwitcher(stack=self.devices_stack, halign=Gtk.Align.START)
        header = hbox(6)
        header.append(switcher)
        header.append(Gtk.Box(hexpand=True))
        self.device_settings = button('Cài đặt', css=['flat'], on=self.open_device_settings)
        header.append(self.device_settings)
        device_panel.append(header)
        self.device_lists = {}
        for key, title in (('devices', 'Thiết bị'), ('audio', 'Âm thanh')):
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                               min_children_per_line=2, max_children_per_line=2,
                               row_spacing=6, column_spacing=6, valign=Gtk.Align.START)
            self.device_lists[key] = flow
            scroll = Gtk.ScrolledWindow(child=flow, min_content_height=120, max_content_height=165,
                                        propagate_natural_height=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
            self.devices_stack.add_titled(scroll, key, title)
        device_panel.append(self.devices_stack)
        left_col.append(device_panel)

        # --- công cụ nhanh
        quick = hbox(8, homogeneous=True)
        for title, icon, desc, action in (
            ('Chụp màn', 'camera-photo-symbolic', 'Ảnh màn hình', lambda: self.launch('gnome-screenshot', '-i')),
            ('Hiệu năng', 'system-run-symbolic', 'Nhiệt & quạt', lambda: self.window.select_module('perf')),
        ):
            card = Gtk.Button(css_classes=['quick-tool'])
            card.connect('clicked', lambda _, run=action: run())
            line = hbox(8)
            line.append(Gtk.Image(icon_name=icon, pixel_size=22))
            text = vbox(2, hexpand=True)
            text.append(label(title, ['heading'], ellipsize=3))
            text.append(label(desc, ['dim-label', 'caption'], ellipsize=3))
            line.append(text)
            card.set_child(line)
            quick.append(card)
        left_col.append(quick)
        sc.set_child(root)
        self.set_child(sc)
        self.every(1, self.tick_fast).every(10, self.tick_devices)

    def launch(self, executable, *args):
        path = shutil.which(executable)
        if not path:
            self.toast(f'Chưa có {executable} trên máy.')
            return
        try:
            subprocess.Popen([path, *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as e:
            self.toast(str(e))

    def open_device_settings(self):
        tab = self.devices_stack.get_visible_child_name()
        self.launch('gnome-control-center', 'sound' if tab == 'audio' else 'bluetooth')

    def tick_devices(self):
        self.once('devices', DV.connected, self.render_devices)

    def render_devices(self, result, _error):
        if result is None or result == getattr(self, '_device_signature', None):
            return
        self._device_signature = result
        for (key, flow), entries in zip(self.device_lists.items(), result):
            flow.remove_all()
            if not entries:
                flow.append(label('Chưa phát hiện thiết bị', ['dim-label', 'caption']))
            for name, detail, icon in entries:
                tile = hbox(8, css_classes=['device-tile'])
                tile.append(Gtk.Image(icon_name=icon, pixel_size=27))
                text = vbox(3, hexpand=True)
                text.append(label(name, ['heading'], ellipsize=3, max_width_chars=24))
                text.append(label(detail, ['dim-label', 'caption'], ellipsize=3))
                tile.set_tooltip_text(name + ' · ' + detail)
                tile.append(text)
                flow.append(tile)

    def render_drives(self):
        drives = [d for d in self.volume_monitor.get_connected_drives()
                  if d.is_removable() or d.is_media_removable()]
        signature = [(d.get_name(), d.get_identifier(Gio.VOLUME_IDENTIFIER_KIND_UNIX_DEVICE),
                      d.can_stop(), d.can_eject(),
                      [v.get_name() for v in d.get_volumes()]) for d in drives]
        if signature == getattr(self, '_drive_signature', None):
            return
        self._drive_signature = signature
        clear(self.drive_box)
        if not drives:
            self.drive_box.append(label('●  Ổ đĩa hệ thống · Không có ổ rời', ['caption', 'dim-label']))
        for drive in drives:
            row = hbox(8, css_classes=['drive-tile'])
            row.append(Gtk.Image(icon_name='drive-removable-media-symbolic'))
            names = ', '.join(v.get_name() for v in drive.get_volumes())
            text = vbox(2, hexpand=True)
            text.append(label(drive.get_name(), ['heading'], ellipsize=3))
            text.append(label(names or 'Ổ rời', ['caption', 'dim-label'], ellipsize=3))
            row.append(text)
            if drive.can_stop() or drive.can_eject():
                action = button('Tháo an toàn', icon='media-eject-symbolic', css=['suggested-action'],
                                on=lambda d=drive: self.confirm_eject(d))
                action.set_sensitive(drive not in self.ejecting)
                row.append(action)
            self.drive_box.append(row)

    def confirm_eject(self, drive):
        dlg = Adw.AlertDialog(heading='Tháo ổ đĩa an toàn?',
                              body=f'Ngắt kết nối {drive.get_name()} sau khi các dữ liệu đã được ghi xong.')
        dlg.add_response('cancel', 'Huỷ')
        dlg.add_response('eject', 'Tháo')
        dlg.set_close_response('cancel')
        dlg.set_default_response('cancel')

        def answered(dialog, result):
            if dialog.choose_finish(result) != 'eject' or drive in self.ejecting:
                return
            if drive not in self.volume_monitor.get_connected_drives() or not (drive.is_removable() or drive.is_media_removable()):
                self.toast('Ổ đĩa đã thay đổi kết nối.')
                return
            if not (drive.can_stop() or drive.can_eject()):
                self.toast('Ổ đĩa không hỗ trợ tháo an toàn.')
                return
            self.ejecting.add(drive)
            self._drive_signature = None
            self.render_drives()
            stopping = drive.can_stop()
            operation = Gtk.MountOperation.new(self.window)

            def finished(source, res):
                try:
                    if stopping:
                        source.stop_finish(res)
                    else:
                        source.eject_with_operation_finish(res)
                    self.toast('Đã tháo ổ đĩa an toàn.')
                except GLib.Error as e:
                    self.toast(f'Chưa thể tháo ổ đĩa: {e.message}')
                finally:
                    self.ejecting.discard(drive)
                    self._drive_signature = None
                    self.render_drives()

            if stopping:
                drive.stop(Gio.MountUnmountFlags.NONE, operation, None, finished)
            else:
                drive.eject_with_operation(Gio.MountUnmountFlags.NONE, operation, None, finished)
        dlg.choose(self.window, None, answered)

    # ---------------- làm mới dữ liệu ----------------
    def once(self, key, fn, done):
        if key in self.busy:
            return
        self.busy.add(key)
        bg(fn, lambda r, e: (self.busy.discard(key), done(r, e)))

    def refresh_all(self):
        self.tick_fast()
        self.tick_devices()

    def tick_fast(self):
        def done(s, _e):
            if s:
                self.snap = s
                self.render_system()
        self.once('sys', self.mon.snapshot, done)
        self.render_drives()

    # ---------------- hiển thị ----------------
    def render_system(self):
        s = self.snap
        self.title.set_text(s['host'])
        self.sub.set_text(f"{s['os']} · đã bật máy {duration(s['uptime'])}")
        self.hist['cpu'].append(s['cpu_total'])
        self.cpu_readout.set_text(f"{s['cpu_total']:.0f}%")
        mem = s['mem_used'] / s['mem_total'] * 100 if s['mem_total'] else 0
        self.hist['mem'].append(mem)
        self.g_cpu.set(s['cpu_total'] / 100, f"{s['cpu_total']:.0f}%")
        self.c_cpu[2].set_text(f"{len(s['cpu_cores'])} luồng")
        self.c_cpu[3].set_text(f"load {s['load'][0]:.2f} · {s['cpu_brand'].split('@')[0].replace('(R)', '').replace('(TM)', '').strip()[:28]}")
        self.sp_cpu.set_data(self.hist['cpu'])
        self.g_mem.set(mem / 100, f'{mem:.0f}%')
        self.c_mem[2].set_text(f"{human(s['mem_used'])} / {human(s['mem_total'])}")
        self.c_mem[3].set_text(f"swap {human(s['swap_used'])}" if s['swap_total'] else 'không có swap')
        self.sp_mem.set_data(self.hist['mem'])
        root = next((d for d in s['disks'] if d['mount'] == '/'), s['disks'][0] if s['disks'] else None)
        if root:
            used = 1 - root['free'] / root['total']
            self.g_disk.set(used, f'{used * 100:.0f}%')
            self.c_disk[2].set_text(f"{human(root['free'])} trống")
            self.c_disk[3].set_text(f"{root['mount']} · tổng {human(root['total'])}")
        if s['gpus']:
            g = s['gpus'][0]
            self.c_net[1].set_text('GPU · ' + g['name'].replace('NVIDIA GeForce ', '').replace(' Laptop GPU', ''))
            self.g_gpu.set(g['util'] / 100, f"{g['util']:.0f}%")
            self.c_net[2].set_text(f"VRAM {human(g['mem_used'])}")
            self.c_net[3].set_text(f"của {human(g['mem_total'])} · {g['temp']:.0f}°C")
        else:
            self.c_net[1].set_text('Mạng')
            self.g_gpu.set(0, '↕')
            self.c_net[2].set_text(f"↓ {rate(s['net_rx'])}")
            self.c_net[3].set_text(f"↑ {rate(s['net_tx'])}")
        self.network_rate.set_text(f"↓ {rate(s['net_rx'])}    ↑ {rate(s['net_tx'])}")
        self.disk_read.set_text(f"Đọc hệ thống  {rate(s.get('disk_read', 0))}")
        self.disk_write.set_text(f"Ghi hệ thống  {rate(s.get('disk_write', 0))}")
        self.render_disks(s['disks'])

    def render_disks(self, disks):
        signature = [(d['mount'], d['free'], d['total']) for d in disks]
        if signature == getattr(self, '_disk_signature', None):
            return
        self._disk_signature = signature
        clear(self.disk_rows)
        for d in disks:
            used = 1 - d['free'] / d['total'] if d['total'] else 0
            row = hbox(4)
            row.append(label('●', ['disk-dot']))
            row.append(label(d['mount'], ['caption'], hexpand=True, ellipsize=3))
            row.append(label(f'{used:.0%}', ['mono', 'caption']))
            self.disk_rows.append(row)
            self.disk_rows.append(bar(used))
            self.disk_rows.append(label(f"Trống {human(d['free'])} / {human(d['total'])}",
                                        ['dim-label', 'mono', 'caption']))
        if not disks:
            self.disk_rows.append(label('Không tìm thấy ổ đĩa', ['dim-label', 'caption']))
