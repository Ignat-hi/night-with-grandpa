import io
p = r"E:\GNight\AGENTS.md"
s = io.open(p, encoding="utf-8").read()

def sub(old, new):
    global s
    assert old in s, "NOT FOUND: " + old[:90]
    s = s.replace(old, new, 1)

# --- 1. header banner -------------------------------------------------------
sub("> 2026-10-01 late.** **The suite is GREEN in both populations** - 166/166 under `-nullrhi`,\n"
    "> 172/172 with RHI up. Four of the defects the 10-01 pass found are **fixed and committed**:\n"
    "> the anim thrash (`2018c69`), the fall-death contract (`3771bca`), `L_HomeDawn`'s missing\n"
    "> stairwell destination (`d220efd`), and the last two render failures (`b57cef6`). Still open:\n"
    "> **`L_ParkNight` shipped with no pawn**, **the cutscenes are inert**, and **Stalk/Charge are\n"
    "> unreachable rather than unproven.** Read \u00a74 before quoting \u00a74.",

    "> 2026-10-01 night.** **The suite is GREEN in both populations** - 168/168 under `-nullrhi`,\n"
    "> 174/174 with RHI up. Five of the defects the 10-01 pass found are **fixed and committed**:\n"
    "> the anim thrash (`2018c69`), the fall-death contract (`3771bca`), `L_HomeDawn`'s missing\n"
    "> stairwell destination (`d220efd`), the last two render failures (`b57cef6`), and the\n"
    "> unobserved escalation ladder (`ff6c9c1` - Stalk and Charge are now SEEN running). Still open:\n"
    "> **`L_ParkNight` shipped with no pawn** and **the cutscenes are inert.** Read \u00a74 before\n"
    "> quoting \u00a74.")

# --- 2. \u00a73 trap 5 counts table --------------------------------------------
sub(">   | `-nullrhi` | **166** | **166** | **0** | `_staging\\testrun_final_nullrhi.log` |\n"
    ">   | RHI up | **172** | **172** | **0** | `_staging\\testrun_render3.log` |",
    ">   | `-nullrhi` | **168** | **168** | **0** | `_staging\\testrun_final2_nullrhi.log` |\n"
    ">   | RHI up | **174** | **174** | **0** | `_staging\\testrun_final2_rhi.log` |")

sub("> - **The last two render failures are fixed** - `b57cef6`.",
    "> - **The last two render failures are fixed** - `b57cef6`.\n"
    "> - **The escalation ladder is now OBSERVED** - `ff6c9c1`. Stalk and Charge had never once\n"
    ">   been seen executing. `GNThreat.Perception.WalkStalksAndSprintCharges` drives the real\n"
    ">   private handler and reads `after a walk (0.5500): state Stalk` /\n"
    ">   `after a sprint (1.6500): state Charge`. Load-bearing: reverting the threshold to 0.60\n"
    ">   gives 162/6 and the log reads `state Wander`.")

# --- 3. \u00a74 Tests row ------------------------------------------------------
sub("| Tests | \u2705 **GREEN IN BOTH POPULATIONS.** `166 found / 166 Success / 0 Fail` under `-nullrhi` (`_staging\\testrun_final_nullrhi.log`) and `172 / 172 / 0` with RHI up (`_staging\\testrun_render3.log`), same build, each counted from its own `Test Completed` lines. Was `161/156/5`. Command unchanged, `+` load-bearing (\u00a73 trap 5) |",
    "| Tests | \u2705 **GREEN IN BOTH POPULATIONS.** `168 found / 168 Success / 0 Fail` under `-nullrhi` (`_staging\\testrun_final2_nullrhi.log`) and `174 / 174 / 0` with RHI up (`_staging\\testrun_final2_rhi.log`), same build, each counted from its own `Test Completed` lines. Was `161/156/5`. Command unchanged, `+` load-bearing (\u00a73 trap 5) |")

# --- 4. next-step 5 ----------------------------------------------------------
sub("   states are C++-only. `known-false-claims.md` \u00a743.",
    "   states were C++-only.\n"
    "   \u2705 **The LADDER is now observed** (`ff6c9c1`) - crouch \u2192 Wander, walk \u2192 Stalk, sprint \u2192 Charge,\n"
    "   read from the real handler. What is still unproven is the **perception pipeline**\n"
    "   (`UAISense_Hearing` distance/occlusion), which the synthesised stimulus deliberately does\n"
    "   not exercise. `known-false-claims.md` \u00a743.")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("4 substitutions applied")