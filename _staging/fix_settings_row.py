import io
p = r"E:\GNight\AGENTS.md"
s = io.open(p, encoding="utf-8").read()
old_start = "| Settings menu |"
i = s.find(old_start)
j = s.find("\n", i)
old = s[i:j]
new = ("| Settings menu | \U0001F6A7 **BUILT and RENDERED - and the settings page's soft-lock is FIXED.** "
       "The menu, pause menu and calibration screen all exist in C++ with real widget trees and were "
       "captured to PNG. `gn_menu_main.png` shows a working main page (Play / Open Settings / Quit). "
       "\u26D4 `gn_settings.png` had shown a single row labelled \"Display Mode\" and no Back button - enter "
       "Settings, you could not leave; the page is now a `UScrollBox` with "
       "`SetScrollBarVisibility(Visible)` and `Back` is reachable. \u26A0 **The scrollbar itself is still "
       "visually unverified** - `FWidgetRenderer` returns a byte-identical capture either way. The "
       "toggle scoreboard behind the settings is unchanged: 14 WORKS / 1 SILENTLY IGNORED / 4 NOT "
       "IMPLEMENTED. Renders: `Research\\evidence\\gn_menu_main.png`, `gn_calib_screen.png`, "
       "`Saved\\shots\\gn_settings.png` |")
s = s[:i] + new + s[j:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("settings row replaced, len %d -> %d" % (len(old), len(new)))