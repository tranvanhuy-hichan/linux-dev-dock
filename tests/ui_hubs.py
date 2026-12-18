"""Kiểm tra menu nhóm, trang con và bộ chọn thả xuống của Synk."""
from uihelp import check, pump, wait_for


def hubs_tests(win):
    from gi.repository import Adw, Gtk
    from devdock.app import MODULES, TOOL_HUB, TOOLS
    rows = win.nav_rows()
    check('navigation has the requested eight tools',
          [r.mid for r in rows] == ['dashboard', 'project', 'logs', 'ports', 'docker', 'database', 'system', 'cleaner'],
          str([r.mid for r in rows]))
    check('cleanup is a standalone header button', win.module_buttons['cleaner'].get_parent() is not win.top_nav
          and win.module_buttons['cleaner'].get_mapped())
    check('main navigation has no scrolling container', not isinstance(win.top_nav.get_parent(), Gtk.ScrolledWindow))
    check('remaining group tools are correct', set(TOOL_HUB) == {'projects', 'git', 'env', 'perf', 'memory'})
    removed = {'deps', 'services', 'api', 'watch', 'sysmon', 'ollama', 'secrets'}
    check('removed tools are unavailable', not removed.intersection(TOOL_HUB)
          and not removed.intersection(win.module_buttons) and not hasattr(win, 'watch') and not hasattr(win, 'services'))
    # mọi trang con mở được bằng id cũ, được đăng ký trong window.pages và hiện ra
    for hub, tools in TOOLS.items():
        for tid, title, _icon, _spec in tools:
            win.select_module(tid)
            pump(80)
            pg = win.pages.get(tid)
            check(f'open {tid} via old id', pg is not None and not isinstance(pg, Adw.StatusPage) and win.current == hub and win.pages[hub].active_child is pg, f'{win.current}')
            check(f'{tid} page is mapped and active', pg.get_mapped() and win.is_active(pg))
    # thanh tiêu đề: bộ chuyển tab của mục gộp, nút của trang con thay đổi theo tab
    win.select_module('project')
    hub = win.pages['project']
    check('project tools use the top navigation menu', isinstance(win.module_buttons['project'], Gtk.MenuButton)
          and win.head.get_title_widget() is not hub.switcher)
    popover = win.module_buttons['project'].get_popover()
    rows = popover.get_child()
    check('all project tools have icons in the menu', all(
        win.tool_menu_items[tid].get_parent() is rows
        and isinstance(win.tool_menu_items[tid].get_child().get_first_child(), Gtk.Image)
        for tid, *_ in TOOLS['project']))
    tabs = [hub.stack.get_pages().get_item(i).get_name() for i in range(hub.stack.get_pages().get_n_items())]
    check('project hub tabs', tabs == ['projects', 'git', 'env'], str(tabs))
    popover.popup()
    pump(80)
    win.tool_menu_items['git'].emit('clicked')
    check('menu selection shows a checkmark', win.tool_menu_indicators['git'].get_opacity() == 1
          and win.tool_menu_indicators['projects'].get_opacity() == 0)
    git = win.pages['git']
    check('git header buttons shown', all(w.get_mapped() and w.get_root() is win for w in git.hdr_end) and len(git.hdr_end) == 2)
    win.select_module('env')
    check('switching tab swaps header buttons', all(w.get_parent() is None for w in git.hdr_end) and all(w.get_mapped() and w.get_root() is win for w in win.pages['env'].hdr_end))
    # trang con có bộ chuyển phụ: nằm ở đầu nội dung chứ không chen vào header
    win.select_module('git')
    sub = git.hdr_title
    compact = getattr(sub, '_compact_control', None)
    check('git has a compact subview selector', isinstance(compact, Gtk.DropDown) and compact.get_mapped()
          and not hub.inner_rows['git'].get_visible())
    compact.set_selected(1)
    check('dropdown changes Git view', sub.get_active_name() == 'history')
    sub.set_active_name('changes')
    check('Git view changes update dropdown', compact.get_selected() == 0)
    win.select_module('cleaner')
    cleaner = win.pages['cleaner']
    check('cleaner opens directly', win.current == 'cleaner' and cleaner.get_mapped())
    compact = getattr(cleaner.hdr_title, '_compact_control', None)
    check('cleaner subviews have a compact selector', isinstance(compact, Gtk.DropDown) and compact.get_mapped())
    compact.set_selected(1)
    check('dropdown changes cleanup subview', cleaner.stack.get_visible_child_name() == 'tree')
    cleaner.stack.set_visible_child_name('list')
    # chỉ trang đang hiện mới chạy timer: tab khác không bị chạy ngầm
    win.select_module('ports')
    pg_ports = win.pages['ports']
    pump(200)
    win.select_module('logs')
    pump(200)
    check('hidden tab is unmapped', not pg_ports.get_mapped() and win.pages['logs'].get_mapped())
    # chuyển giữa các mục gộp rồi quay lại giữ được tab đã chọn
    win.select_module('memory')
    win.select_module('dashboard')
    win.select_module('system')
    check('hub remembers its last tab', win.pages['system'].stack.get_visible_child_name() == 'memory')
    # palette liệt kê cả trang con
    from devdock.app import Palette  # noqa: F401
    labels = []
    orig = Palette.__init__
    Palette.__init__ = lambda self, items, *a, **k: (labels.extend(i['label'] for i in items), orig(self, items, *a, **k))[1]
    try:
        win.open_palette()
        pump(100)
        d = win.get_visible_dialog()
        if d:
            d.force_close()
    finally:
        Palette.__init__ = orig
    check('palette lists hubs and their tools', 'Mở Dự án' in labels and 'Mở Git' in labels and 'Mở Port Manager'.replace('Port Manager', 'Cổng mạng') in labels, str(labels[:8]))
    check('Ctrl+1..8 actions exist', all(win.lookup_action(f'go-{m[0]}') is not None for m in MODULES))
    check('removed tools are absent from palette',
          not {'Mở Dependency', 'Mở Services', 'Mở API Tester', 'Mở Cảnh báo', 'Mở Tài nguyên', 'Mở Ollama', 'Mở Secrets'}.intersection(labels))
    win.select_module('dashboard')


TESTS = [hubs_tests]
