import io
p = r"E:\GNight\AGENTS.md"
s = io.open(p, encoding="utf-8").read()
def sub(a, b):
    global s
    assert a in s, "NOT FOUND: " + a[:70]
    s = s.replace(a, b, 1)

# 1. the cutscene row: PIE verification is now DONE, and it is a receipt
sub("Runtime playback is NOT yet proven**: headless it measures `event_keys=7, mirrored_events=0` \u2014 a sequence player at frame zero, because a synthesized `UWorld` does not drive one even with a `GameInstance`. Read it in PIE: `cutscene mirrored \u2026 accepted=1` and `cutscene endpoint FINISHED \u2026 mirrored_events=N`, **N must be > 0**.",
    "Runtime playback is PROVEN, in PIE (`79c43d0`)**: a full 360 s night on `L_ParkNight` logs `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` with six events, all `accepted=1` \u2014 four voice lines, the `CS_INTRO_Arrival` music sting, and the input flag. **N was 6, and the bar is > 0.** Receipt: `Research/evidence/pi_parknight_cutscene_2026-10-01.md`. (Headless it cannot be shown: a synthesized `UWorld` does not drive a sequence player even with a `GameInstance`, so `mirrored_events=0` there is the fixture and not the product.)")

# 2. the park pawn row: a SECOND, independent receipt now exists
sub("**The 360 s `OnNightSurvived` receipt this file carried for two days was a night with no player** \u2014 the win resolves on the clock (`GrandpaNightGameMode.cpp:950-961`) and an empty world satisfies it.",
    "**The 360 s `OnNightSurvived` receipt this file carried for two days was a night with no player** \u2014 the win resolves on the clock (`GrandpaNightGameMode.cpp:950-961`) and an empty world satisfies it. \u2705 **A second, independent receipt (`79c43d0`):** the same night logs `player=(-2500,4400,100)` in both `chase end` lines, so the pawn is at the authored PlayerStart and not a fallback. \u26A0 The header banner used to still list this as OPEN; it is not.")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("2 substitutions applied")