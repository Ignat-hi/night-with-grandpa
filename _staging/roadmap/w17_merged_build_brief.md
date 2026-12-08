# W17 merged build + suite lane — brief

**Status:** DRAFT, held by the orchestrator. Launch only when EVERY source lane of the w17
implementation wave has closed (receipt on disk) and the w-mat-apply editor lane has closed its
editor. The build slot and the editor are never held by two lanes at once (AGENTS.md §2.1.5–6).

**Why one merged lane and not per-lane builds:** a single build slot; UBT refuses to run while a
live `UnrealEditor.exe` holds the Live Coding mutex; and the suite counts are only meaningful for
the merged tree (never pair a count from one population with a delta from another — §3 trap 5).

## Preconditions (verify each before touching the build)

1. Every w17 lane receipt exists under `_staging/roadmap/w17_*_receipt.md` and its lane is idle.
2. No `UnrealEditor.exe` process is alive (`Get-Process UnrealEditor -ErrorAction SilentlyContinue`).
   If one is alive, do NOT kill it blindly — check whether it is the tail of w-mat-apply and is
   still saving; kill only after its lane reports done (§2.1.5).
3. `git status --porcelain Source/` lists only files owned by closed lanes; record the list in the
   receipt so the suite verdict is tied to a known tree.
4. clangd: if the lint preflight reports a DB problem, follow `.buildfix/lint.ps1` exit codes —
   exit 5 is BROKEN-DB, not a code finding; regenerate the DB (`-RefreshDb`) and re-run.

## Steps

1. **Lint + Editor build** — `pwsh -NoProfile -File .buildfix/build-msvc.ps1` under PowerShell 7
   (NOT Windows PowerShell 5.1). Bound it; log to `_staging/w17_build.log`. `Result: Succeeded`
   is the gate. A failed build ends this lane and routes to the owning lane; never "try in the
   editor anyway".
2. **nullrhi suite** — `_staging\run_suite.ps1 -Tag w17` (it carries the quoting; never hand-roll
   the `-ExecCmds`). Count from the log COPY's own `Test Completed` lines (copy with bounded
   retry — the engine holds `-abslog` open until fully dead). Baseline before this wave:
   **302 found / 301 Success / 1 Fail** (only red = by-design chase-geometry test).
3. **Sabotage recipes** — every lane receipt MUST carry its recipes (red then green). Execute
   each: revert the product line, rebuild (or, where a recipe is assertion-level, run the single
   test), confirm the named test goes red with the named message, restore, confirm green.
   A recipe that cannot fail is a finding against the lane, not a green.

   **Batch by file, because a per-recipe rebuild cannot fit the wave** (~40 recipes from
   w17_gameplay 9 + w17_hud R1-R9 + w17_ui2 4 + w17_diff 5 + w17_narr 11 + w17_clothfix S1-S7
   + w17_physlib; an Editor rebuild is minutes each). Rules for a batch:
   - Group recipes whose sabotaged lines are **disjoint files/lines**; never batch two recipes
     that touch the same line. Data-side recipes (sidecar JSON, `.ini` text, `Content/` copies)
     need no rebuild — run them directly.
   - For one batch: snapshot `git diff > _staging/w17_sab_batchN.patch`, apply every revert,
     rebuild once, run the suite (or the named test filter), and capture **each recipe's own
     red line naming its own test** from that run. A test going red for someone else's revert
     does not count for this recipe.
   - Restore from the snapshot, confirm `git diff` is byte-identical to the pre-batch patch
     (`sha256sum` both), rebuild once, and confirm every named test green in the restored run.
   - Record the batch table in the receipt: `recipe → red line (file:line, exact text) →
     green line`. Any recipe whose test did NOT go red in its batch is re-run alone before
     being called a finding.
   - Budget: aim for ≤6 batches. If a batch rebuild exceeds the lane's wall clock, split it and
     say so; never drop a recipe silently.
4. **RHI suite** — same runner with `-Rhi`. Baseline: **309 found / 308 Success / 1 Fail**.
   RHI-only render tests never appear under `-nullrhi`; never derive one population's count from
   the other.
5. **Receipt** — `_staging/roadmap/w17_merged_receipt.md`: build log line citations, both suite
   banners + arithmetic, every sabotage arm as `recipe → red line → green line`, every red
   routed to an owning lane by name, and the tree state (`git rev-parse HEAD` + dirty list).

## Hard rules carried into this lane

- No `Source/` edit except a fix explicitly routed back to this lane by the orchestrator; the
  lane is a verifier first. Any product fix it makes must itself be sabotage-proven.
- Bound every command; the build is a detached `Start-Process` with a polled log if it exceeds
  ~5 min.
- Do not commit. The orchestrator commits after verifying this receipt.
