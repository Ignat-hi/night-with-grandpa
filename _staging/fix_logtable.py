import io
p = r"E:\GNight\Research\evidence\pie_all_levels_2026-10-01.md"
s = io.open(p, encoding="utf-8").read()
a = "| `L_TowerNight` | `_staging\\pie_L_TowerNight.log` |"
b = ("| `L_TowerNight` | `_staging\\pie_L_TowerNight_164811.log` (full night, gate instrument on) |\n"
     "| | `_staging\\pie_L_TowerNight.log` (earlier 360 s win \u2014 **superseded**, see below) |")
assert a in s, "log table row not found"
s = s.replace(a, b, 1)

marker = "Every level has now been played as a full night in PIE."
add = (marker + "\n\n"
       "\u26d0 Note the two Tower files. `pie_L_TowerNight.log` is a 200 s diagnostic run\n"
       "that OVERWROTE the 360 s full-night receipt before the clobbering bug was fixed, so it\n"
       "no longer contains the Win it is sometimes quoted for. The full night is\n"
       "`pie_L_TowerNight_164811.log`, which also carries the gate samples. Where this\n"
       "document says \"an earlier 360 s Tower run reached Win\", that run's log no longer\n"
       "exists on disk \u2014 the outcome is reported from the transcript recorded here, and\n"
       "the current full night is the one on file.")
s = s.replace(marker, add, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("log table corrected")