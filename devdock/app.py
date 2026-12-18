"""Cửa sổ chính (libadwaita): thanh bên chọn module + nội dung, palette lệnh Ctrl+K, đổi giao diện sáng/tối."""
import importlib
import os
import sys
import traceback

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, APP_NAME, __version__  # noqa: E402
from .store import Store  # noqa: E402
from .ui import CSS, label, compact_switcher  # noqa: E402
from .theme import SYNK_CSS  # noqa: E402

ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'icons')

# Sidebar: mục đơn hoặc mục gộp ('hub' = nhiều trang liên quan chuyển qua tab ở thanh tiêu đề, xem TOOLS).
MODULES = [
    ('dashboard', 'Trang chủ', 'go-home-symbolic', 'devdock.pages.dashboard:DashboardPage', 'Trang chủ'),
    ('project', 'Dự án', 'folder-symbolic', 'hub', 'Làm việc'),
    ('logs', 'Log', 'utilities-terminal-symbolic', 'devdock.pages.logs:LogsPage', 'Làm việc'),
    ('ports', 'Cổng mạng', 'network-transmit-receive-symbolic', 'devdock.pages.ports:PortsPage', 'Làm việc'),
    ('docker', 'Docker', 'package-x-generic-symbolic', 'devdock.pages.docker:DockerPage', 'Hạ tầng'),
    ('database', 'CSDL', 'drive-multidisk-symbolic', 'devdock.pages.database:DatabasePage', 'Hạ tầng'),
    ('system', 'Hệ thống', 'video-display-symbolic', 'hub', 'Hệ thống'),
    ('cleaner', 'Dọn đĩa', 'edit-clear-all-symbolic', 'devdock.pages.cleaner:CleanerPage', 'Hệ thống'),
]
# Trang con của các mục gộp vẫn mở được bằng id riêng.
TOOLS = {
    'project': [('projects', 'Projects', 'folder-symbolic', 'devdock.pages.projects:ProjectsPage'),
                ('git', 'Git', 'media-playlist-repeat-symbolic', 'devdock.pages.gitpage:GitPage'),
                ('env', 'Env', 'dialog-password-symbolic', 'devdock.pages.envs:EnvPage')],
    'system': [('perf', 'Hiệu năng', 'system-run-symbolic', 'devdock.pages.perf:PerfPage'),
               ('memory', 'Bộ nhớ', 'media-flash-symbolic', 'devdock.pages.memory:MemoryPage')],
}
TOOL_HUB = {tid: hub for hub, tools in TOOLS.items() for tid, *_r in tools}
TOOL_NAME = {tid: title for tools in TOOLS.values() for tid, title, *_r in tools}


# màu dịu cho từng module (tên lớp CSS c-<màu>)
MODULE_COLOR = {'dashboard': 'blue', 'project': 'amber', 'logs': 'green', 'ports': 'teal', 'docker': 'sky', 'database': 'indigo', 'system': 'cyan', 'cleaner': 'orange'}


class Palette(Adw.Dialog):
    """Hộp lệnh nhanh: gõ để lọc, Enter để chạy."""

    def __init__(self, items):
        super().__init__(title='Lệnh nhanh', content_width=480, content_height=420)
        self.items, self.rows = items, []
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.entry = Gtk.SearchEntry(placeholder_text='Gõ lệnh hoặc tên công cụ…', margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
        self.entry.connect('search-changed', lambda *_: self.list.invalidate_filter())
        self.entry.connect('activate', self._activate_first)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE, css_classes=['navigation-sidebar'])
        self.list.set_filter_func(self._filter)
        self.list.connect('row-activated', lambda _l, r: self._run(r.item))
        for it in items:
            row = Gtk.ListBoxRow()
            row.item = it
            line = Gtk.Box(spacing=8, margin_top=6, margin_bottom=6, margin_start=8, margin_end=8)
            line.append(label(it['label'], hexpand=True))
            if it.get('hint'):
                line.append(label(it['hint'], ['dim-label', 'caption']))
            row.set_child(line)
            self.list.append(row)
        sw = Gtk.ScrolledWindow(child=self.list, vexpand=True)
        box.append(self.entry)
        box.append(sw)
        tv = Adw.ToolbarView()
        tv.add_top_bar(Adw.HeaderBar())
        tv.set_content(box)
        self.set_child(tv)
        self.set_focus(self.entry)

    def _filter(self, row):
        q = self.entry.get_text().strip().lower()
        return not q or q in row.item['label'].lower()

    def _activate_first(self, *_):
        for it in self.list_rows():
            if self._filter(it):
                self._run(it.item)
                return

    def list_rows(self):
        r = self.list.get_first_child()
        while r:
            yield r
            r = r.get_next_sibling()

    def _run(self, item):
        self.close()
        GLib.idle_add(lambda: item['run']() and False)


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app, store):
        super().__init__(application=app, title=APP_NAME, default_width=1120, default_height=750)
        self.set_size_request(760, 520)
        self.store = store
        self.pages = {}
        self.current = None
        self.toasts = Adw.ToastOverlay()

        split = Adw.NavigationSplitView(min_sidebar_width=200, max_sidebar_width=240, sidebar_width_fraction=0.2)
        # --- sidebar
        self.nav = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, css_classes=['navigation-sidebar'])
        for idx, (mid, name, icon, _cls, group) in enumerate(MODULES, 1):
            row = Gtk.ListBoxRow()
            row.mid, row.group = mid, group
            line = Gtk.Box(spacing=12, margin_top=7, margin_bottom=7, margin_start=6, margin_end=6)
            chip = Gtk.Box(css_classes=['nav-ico', 'c-' + MODULE_COLOR.get(mid, 'blue')], valign=Gtk.Align.CENTER)
            chip.append(Gtk.Image(icon_name=icon))
            line.append(chip)
            line.append(label(name, hexpand=True))
            if idx <= 9:
                line.append(label(f'Ctrl+{idx}', ['dim-label', 'caption']))
            row.set_child(line)
            self.nav.append(row)
        self.nav.connect('row-selected', lambda _l, r: r and self.show_module(r.mid))
        self.top_nav = Gtk.Box(spacing=2, css_classes=['module-nav'], halign=Gtk.Align.CENTER)
        self.module_buttons = {}
        self.tool_menu_items = {}
        self.tool_menu_indicators = {}
        for mid, name, icon, *_ in MODULES:
            line = Gtk.Box(spacing=5)
            line.append(Gtk.Image(icon_name=icon, pixel_size=14))
            line.append(Gtk.Label(label=name))
            if mid in TOOLS:
                rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, css_classes=['tool-menu-rows'])
                popover = Gtk.Popover(child=rows, autohide=True, has_arrow=False,
                                      position=Gtk.PositionType.BOTTOM, css_classes=['tool-menu'])
                for tid, title, tool_icon, _spec in TOOLS[mid]:
                    menu_line = Gtk.Box(spacing=10)
                    menu_line.append(Gtk.Image(icon_name=tool_icon, pixel_size=17))
                    menu_line.append(label(title, hexpand=True))
                    selected = Gtk.Image(icon_name='object-select-symbolic', pixel_size=14, opacity=0)
                    menu_line.append(selected)
                    item = Gtk.Button(child=menu_line, css_classes=['flat', 'tool-menu-item'])
                    item.connect('clicked', lambda _, t=tid, p=popover: self._choose_tool(t, p))
                    self.tool_menu_items[tid] = item
                    self.tool_menu_indicators[tid] = selected
                    rows.append(item)
                btn = Gtk.MenuButton(popover=popover, css_classes=['flat', 'module-menu'],
                                     tooltip_text='Chọn công cụ trong ' + name)
                btn.set_child(line)
            else:
                btn = Gtk.Button(child=line, css_classes=['flat'], tooltip_text=name)
                btn.connect('clicked', lambda _, m=mid: self.select_module(m))
            self.module_buttons[mid] = btn
            if mid == 'cleaner':
                btn.add_css_class('cleanup-launcher')
            else:
                self.top_nav.append(btn)
        side_tv = Adw.ToolbarView()
        side_head = Adw.HeaderBar(show_end_title_buttons=False)
        side_head.set_title_widget(Adw.WindowTitle(title=APP_NAME, subtitle='Bộ công cụ cho developer'))
        side_tv.add_top_bar(side_head)
        side_tv.set_content(Gtk.ScrolledWindow(child=self.nav, vexpand=True))
        pal = Gtk.Button(label='Lệnh nhanh  (Ctrl+K)', css_classes=['flat'], margin_start=8, margin_end=8, margin_bottom=8, margin_top=4)
        pal.connect('clicked', lambda *_: self.open_palette())
        side_tv.add_bottom_bar(pal)
        split.set_sidebar(Adw.NavigationPage(title=APP_NAME, child=side_tv))
        # --- content
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
        self.content_title = Adw.WindowTitle(title='')
        head = Adw.HeaderBar()
        self.head, self._hdr = head, []
        head.set_title_widget(self.content_title)
        menu = Gio.Menu()
        sec = Gio.Menu()
        sec.append('Giao diện: Synk (tối, xanh chanh)', 'win.theme::synk')
        sec.append('Giao diện: theo hệ thống', 'win.theme::system')
        sec.append('Giao diện: sáng', 'win.theme::light')
        sec.append('Giao diện: tối', 'win.theme::dark')
        menu.append_section(None, sec)
        menu.append('Lệnh nhanh', 'win.palette')
        menu.append(f'Giới thiệu {APP_NAME}', 'win.about')
        menu.append(f'Thoát hẳn {APP_NAME} (Ctrl+Q)', 'app.quit')
        self.context_menu = Gtk.MenuButton(icon_name='open-menu-symbolic', menu_model=menu, primary=True, tooltip_text='Menu')
        head.pack_end(self.context_menu)
        tv = Adw.ToolbarView()
        nav_bar = Adw.HeaderBar(css_classes=['module-bar'], show_back_button=False,
                               decoration_layout=':minimize,maximize,close',
                               centering_policy=Adw.CenteringPolicy.LOOSE)
        brand = Gtk.Box(spacing=7, css_classes=['app-brand'], valign=Gtk.Align.CENTER)
        brand.append(Gtk.Image(icon_name=APP_ID, pixel_size=34))
        brand.append(label(APP_NAME, ['heading', 'brand-name']))
        self.brand_version = label(f'v{__version__}', ['brand-version'], valign=Gtk.Align.CENTER)
        brand.append(self.brand_version)
        nav_bar.pack_start(brand)
        nav_bar.set_show_title(False)
        nav_bar.pack_start(self.top_nav)
        nav_bar.pack_end(Gtk.MenuButton(icon_name='emblem-system-symbolic', menu_model=menu,
                                        tooltip_text='Cài đặt và lệnh nhanh'))
        nav_bar.pack_end(self.module_buttons['cleaner'])
        tv.add_top_bar(nav_bar)
        tv.add_top_bar(head)
        self.nav_bar, self.split = nav_bar, split
        self._hdr_host = head
        tv.set_content(self.stack)
        split.set_content(Adw.NavigationPage(title='Nội dung', child=tv))
        self.toasts.set_child(split)
        self.set_content(self.toasts)

        for name, cb, accel in (('palette', lambda *_: self.open_palette(), '<primary>k'), ('about', lambda *_: self.about(), None)):
            a = Gio.SimpleAction.new(name, None)
            a.connect('activate', cb)
            self.add_action(a)
            if accel:
                app.set_accels_for_action(f'win.{name}', [accel])
        tool_action = Gio.SimpleAction.new_stateful('go-tool', GLib.VariantType.new('s'), GLib.Variant('s', ''))
        tool_action.connect('activate', lambda _a, value: self.select_module(value.get_string()))
        self.add_action(tool_action)
        theme = Gio.SimpleAction.new_stateful('theme', GLib.VariantType.new('s'), GLib.Variant('s', store['theme']))
        theme.connect('activate', lambda act, v: (act.set_state(v), self.set_theme(v.get_string(), save=True)))
        self.add_action(theme)
        for i, (mid, *_r) in enumerate(MODULES, 1):
            a = Gio.SimpleAction.new(f'go-{mid}', None)
            a.connect('activate', lambda *_a, m=mid: self.select_module(m))
            self.add_action(a)
            if i <= 9:
                app.set_accels_for_action(f'win.go-{mid}', [f'<primary>{i}'])
        self.set_theme(store['theme'])
        self.connect('close-request', self._on_close)
        self.select_module('dashboard')

    def shutdown_all(self):
        """Dừng các luồng của trang đang mở trước khi thoát."""
        for p in self.pages.values():
            if hasattr(p, 'shutdown'):
                p.shutdown()

    def _on_close(self, *_):
        self.shutdown_all()
        return False

    def nav_rows(self):
        out, r = [], self.nav.get_first_child()
        while r:
            if isinstance(r, Gtk.ListBoxRow):  # header của ListBox cũng là con trực tiếp
                out.append(r)
            r = r.get_next_sibling()
        return out

    # ---- điều hướng
    def select_module(self, mid):
        """Mở một mục sidebar, hoặc một trang con của mục gộp (vd. 'git' → mục Dự án, tab Git)."""
        hub = TOOL_HUB.get(mid)
        for r in self.nav_rows():
            if r.mid == (hub or mid):
                self.nav.select_row(r)
                if hub:
                    self.pages[hub].show_tab(mid)
                return

    def is_active(self, page):
        """Trang này (hoặc tab con của mục gộp) đang hiện không."""
        cur = self.pages.get(self.current)
        return cur is page or getattr(cur, 'active_child', None) is page

    def _choose_tool(self, tid, popover):
        popover.popdown()
        self.lookup_action('go-tool').activate(GLib.Variant('s', tid))

    def show_module(self, mid):
        if mid not in self.pages:
            spec = next(m for m in MODULES if m[0] == mid)
            if spec[3] == 'hub':
                from .hub import Hub
                page = Hub(self, TOOLS[mid])
            else:
                mod, cls = spec[3].split(':')
                try:
                    page = getattr(importlib.import_module(mod), cls)(self)
                except Exception as e:  # noqa: BLE001
                    traceback.print_exc()
                    page = Adw.StatusPage(icon_name='dialog-error-symbolic', title=f'Không mở được {spec[1]}', description=str(e))
            self.pages[mid] = page
            self.stack.add_named(page, mid)
        self.stack.set_visible_child_name(mid)
        self.split.set_show_content(True)
        self.current = mid
        for key, btn in self.module_buttons.items():
            if key == mid:
                btn.add_css_class('active-module')
            else:
                btn.remove_css_class('active-module')
        self.content_title.set_title(next(m[1] for m in MODULES if m[0] == mid))
        self.apply_header(self.pages[mid])
        if self.store['module'] != mid:
            self.store['module'] = mid
            self.store.save()

    def apply_header(self, page):
        """Đặt tiêu đề/nút của trang lên thanh tiêu đề cửa sổ (chuẩn libadwaita: điều khiển theo ngữ cảnh nằm ở header)."""
        for w in self._hdr:
            self._hdr_host.remove(w)
        self._hdr = []
        synk = self.nav_bar.get_visible()
        dashboard = synk and self.current == 'dashboard'
        self.head.set_visible(not dashboard)
        self._hdr_host = self.nav_bar if dashboard else self.head
        self.content_title.set_subtitle(getattr(page, 'hdr_subtitle', '') or '')
        active = getattr(page, 'active_child', None) or page
        tid = page.stack.get_visible_child_name() if self.current in TOOLS else ''
        self.lookup_action('go-tool').set_state(GLib.Variant('s', tid or ''))
        for tool, item in self.tool_menu_items.items():
            selected = tool == tid
            self.tool_menu_indicators[tool].set_opacity(1 if selected else 0)
            if selected:
                item.add_css_class('selected-tool')
            else:
                item.remove_css_class('selected-tool')
        if synk and not dashboard:
            title = TOOL_NAME.get(tid, next(m[1] for m in MODULES if m[0] == self.current))
            context = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
            context.append(label(title, ['heading']))
            source = getattr(active, 'hdr_title', None)
            if source is not None:
                selector = compact_switcher(source)
                parent = selector.get_parent()
                if parent is not None:
                    if isinstance(parent, Gtk.Box):
                        parent.remove(selector)
                    elif parent is self.head:
                        self.head.set_title_widget(None)
                context.append(selector)
            self.head.set_title_widget(context)
        else:
            self.head.set_title_widget(getattr(page, 'hdr_title', None) or self.content_title)
        for w in getattr(page, 'hdr_start', ()):
            self._hdr_host.pack_start(w)
            self._hdr.append(w)
        for w in reversed(list(getattr(page, 'hdr_end', ()))):
            self._hdr_host.pack_end(w)
            self._hdr.append(w)

    def open_logs(self, source):
        """Mở Log Viewer với một nguồn log, vd. ('docker', id, name)."""
        self.select_module('logs')
        self.pages['logs'].open_source(source)

    def notify(self, title, body='', nid=None, urgent=False):
        """Thông báo desktop (Gio.Notification). Bấm vào thông báo sẽ mở lại cửa sổ DevDock."""
        n = Gio.Notification.new(title)
        n.set_body(body)
        n.set_priority(Gio.NotificationPriority.URGENT if urgent else Gio.NotificationPriority.NORMAL)
        n.set_default_action('app.show')
        self.get_application().send_notification(nid, n)

    def toast(self, msg):
        self.toasts.add_toast(Adw.Toast(title=msg, timeout=4))

    def set_theme(self, name, save=False):
        """'synk' = bộ màu riêng (ép nền tối); các giá trị khác dùng giao diện mặc định của libadwaita."""
        display = Gdk.Display.get_default()
        settings = Gtk.Settings.get_default()
        if not hasattr(self, '_original_icon_theme'):
            self._original_icon_theme = settings.get_property('gtk-icon-theme-name')
        settings.set_property('gtk-icon-theme-name', 'Adwaita' if name == 'synk' else self._original_icon_theme)
        prov = getattr(self, '_synk_prov', None)
        if name == 'synk' and prov is None:
            prov = self._synk_prov = Gtk.CssProvider()
            prov.load_from_string(SYNK_CSS)
            Gtk.StyleContext.add_provider_for_display(display, prov, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        elif name != 'synk' and prov is not None:
            Gtk.StyleContext.remove_provider_for_display(display, prov)
            self._synk_prov = None
        self.head.set_show_back_button(name != 'synk')
        self.head.set_show_start_title_buttons(name != 'synk')
        self.head.set_show_end_title_buttons(name != 'synk')
        self.context_menu.set_visible(name != 'synk')
        self.nav_bar.set_visible(name == 'synk')
        for page in self.pages.values():
            if hasattr(page, 'set_compact'):
                page.set_compact(name == 'synk')
        self.split.set_collapsed(name == 'synk')
        self.split.set_show_content(True)
        scheme = {'light': Adw.ColorScheme.FORCE_LIGHT, 'dark': Adw.ColorScheme.FORCE_DARK, 'synk': Adw.ColorScheme.FORCE_DARK}
        Adw.StyleManager.get_default().set_color_scheme(scheme.get(name, Adw.ColorScheme.DEFAULT))
        if self.current in self.pages:
            self.apply_header(self.pages[self.current])
        if save:
            self.lookup_action('theme').set_state(GLib.Variant('s', name))
            self.store['theme'] = name
            self.store.save()

    def open_palette(self):
        items = [{'label': f'Mở {m[1]}', 'hint': f'Ctrl+{i}' if i <= 9 else '', 'run': lambda mid=m[0]: self.select_module(mid)} for i, m in enumerate(MODULES, 1)]
        for hub, tools in TOOLS.items():
            hub_name = next(m[1] for m in MODULES if m[0] == hub)
            items += [{'label': f'Mở {title}', 'hint': hub_name, 'run': lambda tid=tid: self.select_module(tid)} for tid, title, *_r in tools]
        items += [{'label': 'Giao diện Synk', 'run': lambda: self.set_theme('synk', True)}, {'label': 'Giao diện sáng', 'run': lambda: self.set_theme('light', True)}, {'label': 'Giao diện tối', 'run': lambda: self.set_theme('dark', True)},
                  {'label': 'Giao diện theo hệ thống', 'run': lambda: self.set_theme('system', True)}]
        Palette(items).present(self)

    def about(self):
        Adw.AboutDialog(application_name=APP_NAME, application_icon=APP_ID, version=__version__, developer_name='Synk',
                        comments='Quản lý dự án, Git, file .env, log, cổng mạng, Docker, database, bộ nhớ, hiệu năng và dọn đĩa. GTK4/libadwaita.',
                        license_type=Gtk.License.MIT_X11, website='https://github.com/tranvanhuy-hichan/dev-dock').present(self)


class App(Adw.Application):
    def __init__(self):
        # Chế độ kiểm thử (chụp ảnh/test giao diện) chạy tách biệt, không đánh thức cửa sổ DevDock đang mở của người dùng
        isolated = bool(os.environ.get('DEVDOCK_SHOTS') or os.environ.get('DEVDOCK_TEST'))
        flags = Gio.ApplicationFlags.HANDLES_COMMAND_LINE | (Gio.ApplicationFlags.NON_UNIQUE if isolated else Gio.ApplicationFlags.DEFAULT_FLAGS)
        super().__init__(application_id=APP_ID, flags=flags)
        self.win = None

    def do_command_line(self, cl):
        # Bỏ qua lệnh khởi chạy nền từ cấu hình tự khởi động của phiên bản cũ.
        if '--hidden' not in (cl.get_arguments() or []):
            self.activate()
        return 0

    def do_startup(self):
        Adw.Application.do_startup(self)
        GLib.set_application_name(APP_NAME)
        self.store = Store()
        prov = Gtk.CssProvider()
        prov.load_from_string(CSS)
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(display, prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        icons = Gtk.IconTheme.get_for_display(display)
        icons.set_search_path([ICON_DIR, *icons.get_search_path()])
        Gtk.Window.set_default_icon_name(APP_ID)
        self.set_accels_for_action('app.quit', ['<primary>q'])
        sh = Gio.SimpleAction.new('show', None)
        sh.connect('activate', lambda *_: self.do_activate())
        self.add_action(sh)
        q = Gio.SimpleAction.new('quit', None)
        q.connect('activate', lambda *_: ((self.win.shutdown_all() if self.win else None), self.quit()))
        self.add_action(q)

    def do_activate(self):
        if not self.win:
            self.win = MainWindow(self, self.store)
        self.win.present()
        shots = os.environ.get('DEVDOCK_SHOTS')  # chế độ kiểm thử giao diện: chụp từng trang rồi thoát
        if shots:
            from .shots import run
            run(self, self.win, shots)


def main():
    return App().run(sys.argv)
