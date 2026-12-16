# GAP-22 — ask-eyes close-out audit

Lane L12, 2026-12-16 (read-only audit; no server started/stopped, no skill file edited, no
token value reproduced). Writable paths used: this file and `docs/topic/known-false-claims.md`
§43 (truth fix, separate).

## 1. GAP-22 current state (citations)

- **Register row.** `docs/ROADMAP.md:718` — "GAP-22 — ask-eyes close-out (owner-deprioritized):
  the promised receipt does not exist." It records: `Research/eyes_skill_upgrade_2026-11-26.md`
  absent; live script current (`scripts/ask-eyes.ps1:33` `model = "qwen3.5-9b"` in both
  `~/.pi/agent/skills/ask-eyes` and `~/.claude/skills/ask-eyes`); both copies' `SKILL.md:3`/`:10`
  and `REFERENCE.md:10` still document qwen3-vl-8b / b10950; no end-to-end answer on a real frame
  recorded; runtime down (0 `llama-server`, no `:8081` listener); closes only with start from
  `_work/default_start.ps1`, one end-to-end run on a real frame, old-vs-new recorded, the receipt
  written, and docs updated. `REFERENCE.md:41` token rotation stays owner-deprioritized.
- **Status line.** `docs/ROADMAP.md:199` — "ask-eyes runtime switched to Qwen3.5-9B Q5_K_XL; its
  docs stale (owner-deprioritized)" → `host_1_askeyes.md`.
- **Host tooling section.** `docs/ROADMAP.md:300-304` — runtime switched: `llama-server` PID
  15264 on `127.0.0.1:8081`, `Qwen3.5-9B-UD-Q5_K_XL.gguf` + `mmproj-Qwen3.5-9B-BF16.gguf`,
  `/props` `vision:true`, `scripts/ask-eyes.ps1:33` `model = "qwen3.5-9b"`; docs stale; render
  gate is native `Read`.
- **Open-register bullet.** `docs/ROADMAP.md:509` — "ask-eyes docs: `SKILL.md`/`REFERENCE.md`
  stale, restart command is a silent-revert trap, no autostart, plaintext HF token at
  `REFERENCE.md:41` to rotate (`host_1_askeyes.md`) — owner-deprioritized."
- **Owner decision / deprioritization.** `docs/ROADMAP.md:165-166` (TRACK 3: runtime done;
  **owner decision 2026-12-07: not required for the goal — the render gate is native vision via
  `Read`**), `:178-179`, `:820` (decisions log 2026-12-07). `docs/ROADMAP.md:736` source-report row:
  `_staging/roadmap/host_1_askeyes.md` — "ask-eyes runtime switched and proven; docs stale; HF
  token hygiene item".
- **w22 status audit.** `_staging/roadmap/w22/w22_status_audit.md` has **0** hits for
  ask-eyes / qwen3.5 / eyes_skill (measured this session, re-grep); no later w22/w24 ask-eyes
  state is recorded there.
- **Prior audit.** `_staging/roadmap/host_1_askeyes.md` (2026-12-07) — verdict PARTIAL: runtime
  and hot path switched; skill docs not. Live PID 15264 (`:8`), `/props` vision (`:9`), model
  files (`:10`), script switched and copies identical (`:11`), docs untouched at
  2026-09-14 07:44:24 (`:12`), silent-revert trap (`:13`), no autostart (`:14`), `answers.jsonl`
  holds only 2 pre-switch records (`:15`), stale-doc item table (`:36-42`), no post-switch
  benchmark (`:44`), no autostart (`:43`), token hygiene (`:40`).

## 2. What is measured this session

| Item | Measured state | Evidence |
|---|---|---|
| Script (both roots) | **current**, byte-identical | `~/.pi/agent/skills/ask-eyes/scripts/ask-eyes.ps1` and `~/.claude/skills/ask-eyes/scripts/ask-eyes.ps1` sha256 `57cfdf579fd8…`, 2 435 B, mtime 2026-11-26 02:31:20; `:1` header `Qwen3.5-9B Q5_K_XL`; `:33` `model = "qwen3.5-9b"`; posts to `127.0.0.1:$Port/v1/chat/completions` (default 8081) |
| `SKILL.md` (both roots) | **stale**, byte-identical | sha256 `577edcc5a5c9…`, 5 560 B, mtime 2026-09-14 07:44:24; `:3` `qwen3-vl-8b via llama.cpp server`; `:10` `A local qwen3-vl-8b (UD-Q4_K_XL, llama.cpp b10950 CUDA)`; `:62` restart command points at `E:\GNight\.tools\llamacpp\llama-server.exe` + `E:\GNight\.tools\ollama\gguf\Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf` + `-ngl 32 -c 8192`; `:77` log path `E:\GNight\.tools\llamacpp\server.log` |
| `REFERENCE.md` (both roots) | **stale**, byte-identical; 104 lines | sha256 `22caecee2e20…`, 5 935 B, mtime 2026-09-14 07:44:24; `:9-10` b10950 CUDA 13.3 + qwen3-vl-8b UD-Q4_K_XL at `E:\GNight\.tools\…`; `:18-24` b10950 release URLs; `:32-37` old HF model links; `:48-50` old launch command (`-ngl 32 -c 8192`); `:61` old `E:\GNight\.tools\ask-eyes.ps1`; `:41` holds a literal `hf_…` token (37-char token, **value deliberately masked / not reproduced**) |
| `default_start.ps1` (both roots) | **present and current**, byte-identical | `~/.claude/skills/ask-eyes/_work/default_start.ps1` and `~/.pi/agent/skills/ask-eyes/_work/default_start.ps1` sha256 `772c6ace9cf7…`, 641 B; lines 1-9 launch `C:\Users\Ignat\.tools\llamacpp\b12728\llama-server.exe` with `Qwen3.5-9B-UD-Q5_K_XL.gguf`, `mmproj-Qwen3.5-9B-BF16.gguf`, `-ngl 16 -c 4096 -np 1 --image-min-tokens 1024`, `127.0.0.1:8081`, logs `out-default.log` / `srv-default.log`. ⚠ There is **no** repo-root `_work/` (`ls _work/default_start.ps1` → No such file); the path in ROADMAP:718 is the skill's `_work` |
| New model stack on disk | **present** | `C:\Users\Ignat\.tools\llamacpp\gguf\Qwen3.5-9B-UD-Q5_K_XL.gguf` 6 743 680 224 B (Nov 26 02:19); `mmproj-Qwen3.5-9B-BF16.gguf` 921 705 024 B (Nov 26 02:20); `b12728\llama-server.exe` 10 240 B (Nov 25 19:51) |
| Old stack still on disk | **present — silent-revert trap armed** | `E:\GNight\.tools\llamacpp\llama-server.exe` 9 216 B; `E:\GNight\.tools\ollama\gguf\Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf` 5 148 699 488 B; `…\mmproj-BF16.gguf` 1 162 569 280 B; `E:\GNight\.tools\ask-eyes.ps1` 2 060 B (Sep 14 07:20). The stale `SKILL.md:62` command would launch these |
| Runtime | **DOWN** | `Get-NetTCPConnection -LocalPort 8081` → count **0**; `Win32_Process Name='llama-server.exe'` → count **0** (re-measured this session). Server log last write `C:\Users\Ignat\.tools\llamacpp\b12728\srv-default.log` 69 805 B, mtime **2026-12-07 13:25** (last task `15408`); `out-default.log` 0 B, mtime 2026-11-26 02:31 |
| Autostart | **none** | `Get-ScheduledTask` actions matching `llama` → count **0** (measured this session); host_1 `:43` also recorded 0 HKCU Run / startup entries |
| `answers.jsonl` (both roots) | **only 2 PRE-switch records** | 1 047 B, identical copies (`diff -q` SAME); record 1 `tag=old_A`, `ts=2026-11-26T02:12:22`, 2 394 ms, image `E:\GNight\Research\evidence\w73_back_returns_mainmenu.png`; record 2 `tag=old_B`, `ts=2026-11-26T02:12:26`, 3 571 ms, image `E:\GNight\Research\evidence\w92_dawn_win_screen.png`. Both stamped **before** the new model files landed (02:19/02:20) — pre-switch. No post-switch record exists |
| Promised receipt | **ABSENT** | `ls Research/eyes_skill_upgrade_2026-11-26.md` → No such file. No other `skill` / `upgrade` / `ask` receipt in `Research/` (ls filter). The absent path is referenced in existing roadmap/handover docs (e.g. `Research/handover_2026-11-26.md:496`, `_staging/roadmap/docs_3_receipts.md:78`, `_staging/roadmap/INDEX.md:230`, `_staging/roadmap/mining_pi_2026-12-09.md:75`, `docs/ROADMAP.md:718`) |
| Adjacent stale skill (out of GAP-22's two skill roots) | **still stale** | `~/.claude/skills/computer-use-vision/SKILL.md:13` `qwen3-vl-8b via llama.cpp`, `:37` `E:\GNight\.tools\llamacpp\llama-server.exe … -ngl 32` (host_1 `:42` flagged it) |

## 3. What is measured vs unverified

**Measured:** script is switched in both copies; docs are stale in both copies; the new model
files and launcher exist on disk and the old stack also exists; the runtime is currently down
(no listener, no process, last server log activity 2026-12-07 13:25); no autostart scheduled
task; `answers.jsonl` has only two pre-switch answers; the promised receipt is absent.

**UNVERIFIED (cannot be established while the server is down):**
- Whether the new Qwen3.5-9B stack answers a real frame **end-to-end** through
  `scripts/ask-eyes.ps1` — **no post-switch run is recorded anywhere**. (host_1 `:15`, `:30`,
  `:51` recorded an unlabelled image-sized request in `srv-default.log` as serving evidence
  only; not an end-to-end labelled answer.)
- Old-vs-new comparison: the two `old_A`/`old_B` records predate the switch; no `new_*` pair.
- `/props` `vision:true` and `/v1/models` on a freshly started b12728 server in this session
  (host_1 measured them on 2026-12-07; the process is gone now).
- Exact answer quality/latency of the new model vs old (host_1 `:51` notes same-model evidence
  is inference-heavy).

## 4. Exact closure checklist (status: NONE OF IT DONE)

1. **Start the server** — run `~/.claude/skills/ask-eyes/_work/default_start.ps1` (identical
   `~/.pi` copy; the ROADMAP's `_work/default_start.ps1` is that skill `_work` dir, not the repo
   root). Accept: `Get-NetTCPConnection -LocalPort 8081 -State Listen` returns a listener,
   `Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'"` shows the b12728 binary
   with `Qwen3.5-9B-UD-Q5_K_XL.gguf` / `mmproj-Qwen3.5-9B-BF16.gguf`, and `GET /props` reports
   `vision:true`; `srv-default.log` shows the new model + mmproj loaded. **Status: NOT DONE
   (runtime down).**
2. **One end-to-end run on a real frame** — e.g. the same image as `old_A`
   (`Research/evidence/w73_back_returns_mainmenu.png`), command
   `~/.claude/skills/ask-eyes/scripts/ask-eyes.ps1 -Image <png> -Prompt "<question>"`, capture
   stdout, exit code and wall time; confirm `srv-default.log` records the accompanying image
   task. **Status: NOT DONE.**
3. **Record old-vs-new** — keep the two pre-switch `old_A`/`old_B` records as the "old" half;
   append labelled `new_A`/`new_B` records (same images/prompts) to
   `~/.claude/skills/ask-eyes/_work/answers.jsonl` (and mirror `.pi`). Compare answer content
   and `elapsed_ms`. **Status: NOT DONE.**
4. **Write the receipt** — create `Research/eyes_skill_upgrade_2026-11-26.md` with: loaded model
   from `/props` and `srv-default.log`, model/mmproj sizes, script sha256, exact command, raw
   answer and latency, old-vs-new table, and the residuals (token, autostart, duplicate model
   copy). **Status: file ABSENT.**
5. **Update the docs (both copies, then confirm sha256 equality)** —
   - `SKILL.md:3` and `:10` → Qwen3.5-9B / Q5_K_XL / b12728 / `C:\Users\Ignat\.tools\llamacpp\`.
   - `SKILL.md:53-62` restart block → point at `_work/default_start.ps1` (or its exact command
     `-ngl 16 -c 4096 --image-min-tokens 1024`), removing the old `-ngl 32 -c 8192` / 8B trap.
   - `SKILL.md:77` log path → `C:\Users\Ignat\.tools\llamacpp\b12728\srv-default.log`.
   - `REFERENCE.md:9-10`, `:18-24`, `:32-37`, `:48-50`, `:61` → new runtime paths/URLs/launch.
   - **`REFERENCE.md:41` token** — rotate/remove into an env var (owner-deprioritized hygiene
     item; no value is reproduced here).
   - Optional adjacent: `computer-use-vision/SKILL.md:13`, `:37`; retire or forward
     `E:\GNight\.tools\ask-eyes.ps1`; delete/keep old 8B stack; decide autostart (0 scheduled
     tasks today).
   **Status: NOT DONE (docs mtime 2026-09-14, sha unchanged).**

## 5. Does GAP-22 stay owner-deprioritized?

**Yes — it stays owner-deprioritized** under the recorded owner decision of 2026-12-07
(`docs/ROADMAP.md:165-166`, `:178-179`, `:820`): native `Read` vision is the render gate and
ask-eyes is not required for the goal; `docs/ROADMAP.md:718` carries the
"(owner-deprioritized)" label. This lane is read-only and did **not** start the server or edit
the skill docs. The checklist above is executable the moment the owner reopens the item; note
that steps 1 and 5 touch host-level files outside the repo (`~/.claude`, `~/.pi`,
`C:\Users\Ignat\.tools`) and step 5 includes a credential-rotation decision, so closure needs
the owner's go-ahead even if a lane is assigned later.
