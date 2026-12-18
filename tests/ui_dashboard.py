"""Test Trang chủ: số liệu hệ thống, thiết bị, âm thanh và cảnh báo."""
from uihelp import check, pump, wait_for


def dashboard_tests(win):
    from devdock.app import MODULES
    check('dashboard is the first module and sidebar group', MODULES[0][0] == 'dashboard' and win.nav_rows()[0].mid == 'dashboard')
    win.select_module('dashboard')
    pg = win.pages['dashboard']
    check('dashboard shows system data', wait_for(lambda: pg.snap is not None and pg.g_cpu.text.endswith('%') and pg.g_mem.text.endswith('%'), 10), f'{pg.g_cpu.text} {pg.g_mem.text}')
    check('gauges animate to the value', wait_for(lambda: abs(pg.g_mem.shown - pg.g_mem.frac) < 0.01 and pg.g_mem.frac > 0, 5))
    check('Synk theme active on startup', win.nav_bar.get_visible() and win.store['theme'] == 'synk' and win.get_title() == 'Synk')
    check('disk card filled', 'trống' in pg.c_disk[2].get_text(), pg.c_disk[2].get_text())
    check('host shown', pg.title.get_text() == pg.snap['host'])
    check('network rate shown', '↓' in pg.network_rate.get_text() and '↑' in pg.network_rate.get_text())
    from devdock.pages.dashboard import Gauge
    g = Gauge()
    g.set(0.95, '95%')
    check('gauge value clamps and stores text', g.frac == 0.95 and g.text == '95%')
    g.set(7, 'x')
    check('gauge clamps above 1', g.frac == 1.0)
    check('header refresh button', len(pg.hdr_end) == 1)
    pg.refresh_all()
    pump(200)
    check('disk I/O shown', 'Đọc hệ thống' in pg.disk_read.get_text() and 'Ghi hệ thống' in pg.disk_write.get_text())
    check('devices and audio loaded', wait_for(lambda: getattr(pg, '_device_signature', None) is not None, 15))
    pg.devices_stack.set_visible_child_name('audio')
    check('audio tab is available', pg.devices_stack.get_visible_child_name() == 'audio')
    pg.devices_stack.set_visible_child_name('devices')
    check('only hardware information appears on home', not hasattr(pg, 'attn_box') and not hasattr(pg, 'svc_list'))


TESTS = [dashboard_tests]
