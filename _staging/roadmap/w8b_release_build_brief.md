# W8b — fresh Shipping build + cook/pak/archive + packaged smoke

Status when written: 2026-12-07 ~15:00 local. HEAD `b0cb55e` + uncommitted working tree
(E1 cloth asset, 21 lint include fixes, audio seam fixes on 6 masters, W9 code waves).
Owner of this brief: the orchestrator. Launch ONLY after the last code wave's build+suite is
green and the lint gate passes on the final tree.

## Preconditions
1. The W9 DEFEND lane (and the CS_03 seam lane, if it has run) both reported a green gated
   build and a suite receipt; the only red is the by-design chase-geometry test.
2. No `UnrealEditor.exe` / `UnrealEditor-Cmd.exe` running (Live Coding mutex; kill → verify).
3. `.buildfix\lint.ps1` exits 0 on the final tree (run it explicitly; or use the extended
   `build-msvc.ps1 -Target GrandpaNight -Config Shipping` if the lint lane has landed the
   parameterisation — check first, do not assume).

## ⛔ Inherited-pointer trap — do not reuse the old wrapper as-is
`_staging\w48_beta1_build.ps1:18` points RunUAT at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat` — **that directory is EMPTY**
(the engine is `E:\fortnite\UE_5.9`). Running the wrapper unchanged throws "RunUAT not found".
The correct engine path is:
`E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat`.
Copy the wrapper's argv into your own script (or fix the path in a copy you own) and carry over
its two deliberate behaviours: the explicit `-map=` list for all four maps, and the proxy env
clear + `NO_PROXY=127.0.0.1,localhost,::1,[::1]` for the UAT process (beta0 failed three times on
a Zen readiness probe while a loopback proxy answered for 127.0.0.1).

## Steps
1. **Shipping build of the final tree.** Invoke UBT for the game target:
   `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat GrandpaNight Win64 Shipping
   "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022`
   (the Editor build used `GrandpaNightEditor`; Shipping is the un-suffixed target).
   Acceptance: `Result: Succeeded`; record the exe path, size, sha256, and the build log line.
   Expected order of magnitude ~180.9 MB (the last Shipping was 180,968,960 B; a different size
   is fine, a missing binary is not).
2. **Cook + pak + stage + archive, Shipping.** Use RunUAT `BuildCookRun` with the w48 argv
   (`-build -cook -stage -pak -archive -archivedirectory=<ABS PATH> -map=<4 maps> -unattended
   -utf8output -nocompileeditor`). `-Archive` MUST be an absolute path. Archive to
   `E:\GNight\_ship\Roadmap` (a new directory; do not overwrite Beta1/Beta1Dev).
   Acceptance: UAT prints BUILD SUCCESSFUL / AutomationTool exiting with ExitCode=0; the archive
   contains the four-level cook, `pakchunk0-Windows.pak`, and the loose `Audio/` tree.
3. **Verify the archive carries THIS build, not a stale one.** This toolchain is not
   byte-reproducible, so the only proof is: the archived Shipping exe sha256 == the built
   `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` sha256. Record both. Also verify the archived
   `Windows/NightWithGrandpa/Audio/Music/` copies now carry the seam-fixed bytes (e.g.
   `MUS_Menu_Title.wav` sha256 must equal the live `Audio/Music/MUS_Menu_Title.wav` sha256
   `95abf9ea…`) — the old Beta1 archives demonstrably carry the pre-fix bytes.
4. **Packaged-exe smoke.** Launch the archived exe (bounded, `-abslog` if it accepts one),
   confirm the main menu renders, and play one night to a terminal outcome (OnNightSurvived or a
   known death). Screenshot the menu. The electron-style Insights control listener on port 1985
   in Development archives can steal automated clicks; a Shipping exe writes no log, so rely on
   the window/screenshot and the outcome line if any log exists.
5. **Receipt** `_staging/roadmap/w8b_release_receipt.md`: build line, exe size/sha256 (built vs
   archived), UAT exit code + `BUILD SUCCESSFUL` line, archive path/size, the four maps present,
   the audio-copy hash check, the smoke-run evidence (how the outcome was observed), and every
   `UNVERIFIED` item named.

## Rules
- One build slot: nothing else may build or open the editor while this runs.
- Bounded commands; the cook can take tens of minutes — start it detached with a log and poll.
- No commit/push. Do not modify Source/, Config/, Content/, or Audio/ — this lane builds and
  packages what the code waves produced.
- If the cook fails, fix the invocation or report the failure — do not substitute a Development
  cook for the Shipping acceptance.
