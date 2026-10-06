import io
p = r"E:\GNight\AGENTS.md"
s = io.open(p, encoding="utf-8").read()
def sub(a, b):
    global s
    assert a in s, "NOT FOUND: " + a[:80]
    s = s.replace(a, b, 1)

sub("> 2026-10-01 night.** **The suite is GREEN in both populations** - 168/168 under `-nullrhi`,\n"
    "> 174/174 with RHI up. Five of the defects the 10-01 pass found are **fixed and committed**:\n"
    "> the anim thrash (`2018c69`), the fall-death contract (`3771bca`), `L_HomeDawn`'s missing\n"
    "> stairwell destination (`d220efd`), the last two render failures (`b57cef6`), and the\n"
    "> unobserved escalation ladder (`ff6c9c1` - Stalk and Charge are now SEEN running). Still open:\n"
    "> **`L_ParkNight` shipped with no pawn** and **the cutscenes are inert.** Read \u00a74 before\n"
    "> quoting \u00a74.",

    "> 2026-10-01 night.** **The suite is GREEN in both populations** - 177/177 under `-nullrhi`,\n"
    "> 183/183 with RHI up. Six of the defects the 10-01 pass found are **fixed and committed**:\n"
    "> the anim thrash (`2018c69`), the fall-death contract (`3771bca`), `L_HomeDawn`'s missing\n"
    "> stairwell destination (`d220efd`), the last two render failures (`b57cef6`), the\n"
    "> unobserved escalation ladder (`ff6c9c1` - Stalk and Charge are now SEEN running), and the\n"
    "> uncalled cutscenes (`8bd1597` - the three Sequencers now have a caller and a payload\n"
    "> mirror). Still open: **`L_ParkNight` shipped with no pawn**, the cutscenes carry **no\n"
    "> camera cuts**, and runtime playback is PIE-unverified. Read \u00a74 before quoting \u00a74.")

sub(">   | `-nullrhi` | **168** | **168** | **0** | `_staging\\testrun_final2_nullrhi.log` |\n"
    ">   | RHI up | **174** | **174** | **0** | `_staging\\testrun_final2_rhi.log` |",
    ">   | `-nullrhi` | **177** | **177** | **0** | `_staging\\testrun_cut_final_nullrhi.log` |\n"
    ">   | RHI up | **183** | **183** | **0** | `_staging\\testrun_cut_final_rhi.log` |")

sub("| Tests | \u2705 **GREEN IN BOTH POPULATIONS.** `168 found / 168 Success / 0 Fail` under `-nullrhi` (`_staging\\testrun_final2_nullrhi.log`) and `174 / 174 / 0` with RHI up (`_staging\\testrun_final2_rhi.log`)",
    "| Tests | \u2705 **GREEN IN BOTH POPULATIONS.** `177 found / 177 Success / 0 Fail` under `-nullrhi` (`_staging\\testrun_cut_final_nullrhi.log`) and `183 / 183 / 0` with RHI up (`_staging\\testrun_cut_final_rhi.log`)")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("3 substitutions applied")