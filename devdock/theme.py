"""Theme "Synk": tối than chì, nhấn xanh chanh, thẻ bo tròn, số liệu dạng mono.
Ghi đè các màu có tên của libadwaita nên áp dụng cho toàn bộ cửa sổ, hộp thoại, trang."""

SYNK_CSS = """
@define-color synk_lime #d7f55e;
@define-color synk_lime_dim #b7d63f;
@define-color accent_bg_color #d7f55e;
@define-color accent_fg_color #14170a;
@define-color accent_color #d7f55e;
@define-color window_bg_color #111113;
@define-color window_fg_color #ecedf0;
@define-color view_bg_color #1c1c20;
@define-color view_fg_color #ecedf0;
@define-color headerbar_bg_color #17171a;
@define-color headerbar_fg_color #ecedf0;
@define-color headerbar_border_color transparent;
@define-color headerbar_backdrop_color #17171a;
@define-color sidebar_bg_color #131316;
@define-color sidebar_fg_color #ecedf0;
@define-color sidebar_backdrop_color #131316;
@define-color sidebar_border_color alpha(white, .06);
@define-color secondary_sidebar_bg_color #131316;
@define-color card_bg_color #232328;
@define-color card_fg_color #ecedf0;
@define-color card_shade_color alpha(black, .35);
@define-color dialog_bg_color #1e1e22;
@define-color dialog_fg_color #ecedf0;
@define-color popover_bg_color #26262b;
@define-color popover_fg_color #ecedf0;
@define-color thumbnail_bg_color #232328;
@define-color success_bg_color #34d399;
@define-color success_color #5eead4;
@define-color warning_bg_color #fbbf24;
@define-color warning_color #fbbf24;
@define-color error_bg_color #f87171;
@define-color error_color #fb7185;

window, window.background { background: @window_bg_color; }
headerbar { box-shadow: none; border-bottom: 1px solid alpha(white, .05); }
.navigation-sidebar { background: transparent; }
.navigation-sidebar row { border-radius: 12px; margin: 2px 8px; padding: 2px 0; }
.navigation-sidebar row:hover { background: alpha(white, .05); }
.navigation-sidebar row:selected { background: @synk_lime; color: #14170a; }
.navigation-sidebar row:selected .nav-ico { background: alpha(black, .14); color: #14170a; }
.navigation-sidebar row:selected label { color: #14170a; font-weight: 700; }
.sidebar-pane { background: #131316; }

.card, .gauge-card, .metric { background: #232328; border: 1px solid alpha(white, .04); border-radius: 18px; box-shadow: none; }
.dash-hero { background: #232328; border: 1px solid alpha(white, .04); border-radius: 22px; }
.strip { background: alpha(@warning_bg_color, .10); border: 1px solid alpha(@warning_bg_color, .35); border-radius: 12px; }
.strip.info { background: alpha(@synk_lime, .08); border-color: alpha(@synk_lime, .30); }
.strip.error { background: alpha(@error_bg_color, .10); border-color: alpha(@error_bg_color, .35); }

button { border-radius: 12px; }
button.suggested-action { background: @synk_lime; color: #14170a; font-weight: 700; }
button.suggested-action:hover { background: @synk_lime_dim; }
button.flat:hover { background: alpha(white, .07); }
.linked > button { border-radius: 0; }
.linked > button:first-child { border-radius: 12px 0 0 12px; }
.linked > button:last-child { border-radius: 0 12px 12px 0; }
entry, spinbutton, searchentry { background: #1c1c20; border: 1px solid alpha(white, .07); border-radius: 12px; box-shadow: none; }
entry:focus-within, searchentry:focus-within { border-color: alpha(@synk_lime, .7); }
popover > contents, .dialog-box { border-radius: 16px; border: 1px solid alpha(white, .06); }
switch:checked { background: @synk_lime; }
switch:checked slider { background: #14170a; }
tab, tabbar tab { border-radius: 99px; }
tabbar tab:selected, .tab-selected { background: @synk_lime; color: #14170a; }
.codebox { background: #1a1a1e; border: 1px solid alpha(white, .06); border-radius: 14px; }
.data-table, columnview, listview, list { background: transparent; }
columnview > header { background: transparent; }
columnview > header button { font-family: monospace; font-size: 9pt; text-transform: uppercase; letter-spacing: .5px; opacity: .6; }
scale highlight, progressbar progress { background: @synk_lime; border-radius: 99px; }
progressbar trough, scale trough { background: alpha(white, .08); border-radius: 99px; }
progressbar.warn progress { background: #fbbf24; }
progressbar.bad progress { background: #f87171; }
.badge.info { background: alpha(@synk_lime, .16); color: @synk_lime; }
.badge.safe, .badge.ok { color: #5eead4; }
.badge.warn, .badge.review { color: #fbbf24; }
.badge.bad { color: #fb7185; }
.big-num, .ring-num, .size, .tnum { font-family: "JetBrains Mono", "Fira Code", monospace; }
.ring-num.accent { color: @synk_lime; }
.section-title, .page-title { letter-spacing: .2px; }
.chip { background: alpha(white, .07); }
.chip:hover { background: alpha(@synk_lime, .22); }
.user-bubble { background: @synk_lime; color: #14170a; }
.ai-bubble { background: #232328; }
.attn-info { box-shadow: inset 4px 0 @synk_lime; }
toast { background: #2a2a30; border-radius: 14px; }
scrollbar slider { background: alpha(white, .18); border-radius: 99px; }

window, window.background { background: #121214; }
.module-bar {
  padding: 2px 8px;
  background: #111113;
  background-image: none;
  border: none;
  box-shadow: none;
}
.module-nav {
  background: #202023;
  background-image: none;
  padding: 2px;
  border-radius: 99px;
  border: none;
  box-shadow: none;
}
.module-nav > button,
.module-nav > menubutton > button {
  background: transparent;
  background-image: none;
  border: none;
  box-shadow: none;
  text-shadow: none;
  margin: 0;
  padding: 3px 7px;
  min-height: 20px;
  min-width: 0;
  border-radius: 99px;
  color: #99999f;
  font-weight: 600;
  font-size: 9pt;
}
.module-nav > button:hover,
.module-nav > menubutton > button:hover {
  background: #2b2b2f;
  background-image: none;
  color: #e3e3e6;
}
.module-nav > button.active-module,
.module-nav > menubutton.active-module > button {
  background: @synk_lime;
  background-image: none;
  color: #14170a;
  font-weight: 700;
}
.module-nav > button.active-module label,
.module-nav > menubutton.active-module > button label {
  color: #14170a;
}
.module-nav > button.active-module:hover,
.module-nav > menubutton.active-module > button:hover { background: @synk_lime_dim; }
.cleanup-launcher {
  background: #272a21;
  background-image: none;
  border: 1px solid #444b30;
  border-radius: 10px;
  padding: 4px 8px;
  min-height: 23px;
  color: @synk_lime;
  font-size: 9pt;
  font-weight: 700;
  box-shadow: none;
}
.cleanup-launcher:hover { background: #363c29; }
.cleanup-launcher.active-module { background: @synk_lime; color: #14170a; }
.cleanup-launcher.active-module label { color: #14170a; }
.tool-menu > contents {
  background: #202023;
  background-image: none;
  border: 1px solid #343438;
  border-radius: 13px;
  padding: 4px;
  box-shadow: 0 6px 18px alpha(black, .4);
}
.tool-menu-rows { min-width: 170px; padding: 2px; }
.tool-menu-item {
  background: transparent;
  background-image: none;
  border: none;
  box-shadow: none;
  border-radius: 8px;
  padding: 7px 9px;
  min-height: 23px;
  color: #d1d1d5;
  font-size: 10pt;
  font-weight: 500;
}
.tool-menu-item:hover { background: #303034; background-image: none; }
.tool-menu-item.selected-tool { background: alpha(@synk_lime, .12); color: @synk_lime; }
.tool-menu-item.selected-tool label, .tool-menu-item.selected-tool image { color: @synk_lime; }
.tool-menu-item:focus-visible { outline: 1px solid alpha(@synk_lime, .55); outline-offset: -1px; }
headerbar { background: #161618; min-height: 36px; }
.compact-switcher { font-size: 10pt; }
.compact-switcher > button { border-radius: 9px; padding: 3px 8px; }
viewswitcher { background: #232326; border-radius: 18px; padding: 3px; }
viewswitcher button { border-radius: 14px; }
viewswitcher button:checked { background: @synk_lime; color: #14170a; }
.boxed-list { background: #202023; border-radius: 13px; border: 1px solid alpha(white, .05); }
.boxed-list row { padding: 2px 4px; }
.boxed-list row:hover { background: alpha(white, .045); }
.dashboard-layout { font-size: 10pt; }
.dashboard-layout .card { background: #202023; border: 0; border-radius: 15px; }
.monitor-panel { padding: 10px; }
.chart-panel { padding: 9px; background: #151517; border-radius: 9px; }
.chart-panel drawingarea { background: #151517; border-radius: 6px; }
.brand-name { font-size: 17pt; font-weight: 800; color: #f3f3f4; }
.brand-version { font-family: monospace; font-size: 8pt; color: #9c9ba1; border: 1px solid #34343a; border-radius: 99px; padding: 2px 6px; }
.app-brand { padding: 0 3px; }
.disk-dot { color: @synk_lime; }
.network-rate { font-size: 12pt; font-weight: 700; }
.tile-title { font-size: 10pt; font-weight: 700; }
.dashboard-layout .boxed-list { border: 0; background: #27272b; }
.dashboard-layout .boxed-list row { padding: 0 4px; min-height: 36px; }
.dashboard-layout .boxed-list row label { font-size: 9pt; }
.dashboard-layout .boxed-list row .subtitle { font-size: 8pt; }
.dashboard-layout .boxed-list row button { padding: 3px; min-height: 24px; min-width: 24px; }
.dashboard-layout .section-title { font-size: 10pt; }
.dashboard-layout .io-tile { background: #151517; border-radius: 8px; padding: 8px 9px; }
.dashboard-layout .drive-tile { background: #27272b; border-radius: 9px; padding: 7px; }
.dashboard-layout .device-tile { background: #29292d; border-radius: 10px; padding: 9px; min-height: 48px; }
.dashboard-layout .quick-tool { background: #29292d; border-radius: 13px; padding: 9px 8px; }
.dashboard-layout .quick-tool:hover { background: #343438; }
.dashboard-layout .quick-tool .heading { font-size: 9pt; }
.dashboard-layout .quick-tool .caption { font-size: 8pt; }
.dashboard-layout stackswitcher { background: #18181a; padding: 3px; border-radius: 99px; }
.dashboard-layout stackswitcher button { background: transparent; border-radius: 99px; min-height: 23px; padding: 3px 10px; font-size: 9pt; }
.dashboard-layout stackswitcher button:checked { background: #343438; color: @window_fg_color; }

.dashboard-layout .big-num { font-size: 19pt; }
.dashboard-layout .hero-title { font-size: 14pt; }
.dashboard-layout .resource-tile { padding: 9px; }
.dashboard-layout .resource-tile .caption { font-size: 8pt; }
.dashboard-layout .ram-tile .tile-title { color: #7fb6aa; }
.dashboard-layout .gpu-tile .tile-title { color: #c5a1ed; }
.dashboard-layout .disk-tile .tile-title { color: #a99bdc; }
.dash-hero { padding: 12px 16px; }
.hero-title { font-size: 18pt; }
.hero-clock { font-size: 24pt; font-family: monospace; }
.gauge-card { padding: 10px 12px; }
.dashboard-layout .cpu-tile { background: #d7f55e; color: #14170a; }
.cpu-tile label { color: #14170a; }
.cpu-tile .dim-label { opacity: .75; }
.data-table row:nth-child(even) { background: alpha(white, .025); }
.data-table row:selected { background: alpha(@synk_lime, .16); }
actionbar { background: #202023; }
"""
