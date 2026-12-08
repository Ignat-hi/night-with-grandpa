# LANE HOST-1 — ask-eyes vision skill state

Read-only audit, 2026-12-07. Nothing was started, stopped, installed or edited outside this file.

## Summary

- Verdict: **PARTIAL** — the *runtime* and the *hot path* are switched to Qwen3.5-9B Q5_K_XL; the *skill documentation* is not.
- Live server: PID **15264**, `llama-server.exe` from `C:\Users\Ignat\.tools\llamacpp\b12728\`, started 26.11.2026 02:31:34, listening on `127.0.0.1:8081`, command line carries `-m ...\Qwen3.5-9B-UD-Q5_K_XL.gguf --mmproj ...\mmproj-Qwen3.5-9B-BF16.gguf -ngl 16 -c 4096 -np 1 --image-min-tokens 1024`.
- The server itself confirms it: `srv-default.log:5` loads `Qwen3.5-9B-UD-Q5_K_XL.gguf`, `:6` loads the new mmproj, `:9` listens on 8081; `/props` reports `"modalities":{"vision":true,"video":true}` and `model_ftype":"Q5_K - Medium"`.
- Both model files are on disk and byte-complete by published content-length: `Qwen3.5-9B-UD-Q5_K_XL.gguf` **6 743 680 224 B**, `mmproj-Qwen3.5-9B-BF16.gguf` **921 705 024 B** (`C:\Users\Ignat\.tools\llamacpp\gguf\`).
- The callable script is switched: `scripts/ask-eyes.ps1:1` says `Qwen3.5-9B Q5_K_XL`, `:33` sends `model = "qwen3.5-9b"`. Identical copy in `.pi` (diff clean).
- `SKILL.md` and `REFERENCE.md` were **never touched** — both still `LastWriteTime 14.09.2026 7:44:24`, still describe `qwen3-vl-8b` / `UD-Q4_K_XL` / `b10950` / `E:\GNight\.tools\...`.
- The restart command printed in `SKILL.md:62` would still succeed today (old binary and old GGUF both exist) and would **silently revert the runtime to the 8B model** while the script keeps working — the worst failure shape: no error, wrong model.
- No autostart: 193 scheduled tasks, **0** whose actions mention llama; no HKCU Run entry; startup folder holds only `SleepOnLan.lnk`. If the machine reboots, nothing restores the server.
- No labelled post-switch quality receipt: `_work/answers.jsonl` holds only 2 records, both tagged `old_A`/`old_B`, timestamped `2026-11-26T02:12` (before the 02:19 model download). Server log nonetheless shows a real image-sized request `prompt processing, n_tokens = 1415` at t=75 s and 13 314 tasks since.

## DONE / FIXED

| item | evidence citation | confidence |
|---|---|---|
| New Q5_K_XL model downloaded, complete | `ls -la C:\Users\Ignat\.tools\llamacpp\gguf`: `Qwen3.5-9B-UD-Q5_K_XL.gguf 6743680224 Nov 26 02:19`; `downloads/dl-progress.txt`: `DONE model rc=0 size=6743680224 2026-11-26T02:19:01` | HIGH |
| New bf16 mmproj downloaded, complete | same dir: `mmproj-Qwen3.5-9B-BF16.gguf 921705024 Nov 26 02:20`; `dl-progress.txt`: `DONE mmproj rc=0 size=921705024 2026-11-26T02:20:26` | HIGH |
| New llama.cpp build b12728 installed beside CUDA 13.5 DLLs | `C:\Users\Ignat\.tools\llamacpp\b12728\llama-server.exe` (10 240 B, Nov 25 19:51) + `cudart64_13.dll`, `cublas64_13.dll`, `ggml-cuda.dll` 216 456 192 B | HIGH |
| Server is running the NEW model + NEW mmproj | `srv-default.log:5` `loading model '...\Qwen3.5-9B-UD-Q5_K_XL.gguf'`; `:6` `loaded multimodal model, '...\mmproj-Qwen3.5-9B-BF16.gguf'`; `:9` `listening on http://127.0.0.1:8081` | HIGH |
| Server reports vision capability | `curl /props`: `"modalities":{"vision":true,"video":true,"audio":false}`, `"model_ftype":"Q5_K - Medium"`, `"n_ctx":4096` | HIGH |
| Port 8081 is live and owned by that process | `Get-NetTCPConnection -LocalPort 8081 -State Listen`: `127.0.0.1 8081 15264`; PID 15264 = `llama-server` started 26.11.2026 2:31:34 | HIGH |
| Hot-path script sends the new model id | `scripts\ask-eyes.ps1:1` header `Qwen3.5-9B Q5_K_XL`; `:33` `model = "qwen3.5-9b"`; `:43` posts to `127.0.0.1:$Port/v1/chat/completions` (default `:8081`) | HIGH |
| `.claude` and `.pi` skill copies are byte-identical | `diff` of `scripts/ask-eyes.ps1`, `SKILL.md`, `REFERENCE.md` across the two roots: `SAME_PS1`, `SAME_SKILL`, `SAME_REF` | HIGH |
| Working launch command exists | `_work\default_start.ps1:1-9`: b12728 server, new model/mmproj, `-ngl 16 -c 4096 -np 1 --image-min-tokens 1024`, port 8081, logs `out-default.log`/`srv-default.log` — matches the live PID's command line verbatim | HIGH |
| switch has actually served inference | `srv-default.log` first task: `prompt processing, n_tokens = 1415` then `n_gen = 1245` at `tg ≈ 14 t/s`; log tail shows task `13314` (11 days uptime, 2026-12-07 10:23) | HIGH for "served"; MEDIUM for "vision answer was correct" |

## OPEN / NOT DONE

| item | last-known state | evidence citation | what remains |
|---|---|---|---|
| `SKILL.md` stale | still says `qwen3-vl-8b` in frontmatter and body; mtime 14.09.2026 | `SKILL.md:3` description `(qwen3-vl-8b via llama.cpp server)`; `:10` `A local qwen3-vl-8b (UD-Q4_K_XL, llama.cpp b10950 CUDA)`; file `LastWriteTime 14.09.2026 7:44:24` | Rewrite description + body to Qwen3.5-9B Q5_K_XL / b12728 / `C:\Users\Ignat\.tools\llamacpp\`; mirror to `.pi` copy |
| `SKILL.md` restart command is a silent-revert trap | points at old E: binary + old 8B / Q4 GGUF; those files still exist | `SKILL.md:62` `Start-Process ... "E:\GNight\.tools\llamacpp\llama-server.exe" ... "Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf" ... "-ngl","32","-c","8192"`; old files on disk: `E:\GNight\.tools\ollama\gguf\Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf` 5 148 699 488 B | Replace with `_work\default_start.ps1`'s command (`-ngl 16 -c 4096 --image-min-tokens 1024`) or delete the inline command and point at that file |
| `SKILL.md` log path stale | error-handling section points at E: log | `SKILL.md:77` `E:\GNight\.tools\llamacpp\server.log` | Point at `C:\Users\Ignat\.tools\llamacpp\b12728\srv-default.log` (stderr carries the log; `out-default.log` is 0 B) |
| `REFERENCE.md` wholly stale (cold-start doc) | server b10950/CUDA 13.3, old model, old paths, old release URLs; mtime 14.09.2026 | `REFERENCE.md:9-10` (`b10950`, `qwen3-vl-8b unsloth UD-Q4_K_XL`, `E:\GNight\.tools\...`); `:36-37` old HF links; `:48-50` old launch; `:64` smoke-test path | Rewrite for b12728/CUDA 13.5 + `unsloth/Qwen3.5-9B-GGUF` URLs + `C:\Users\Ignat\.tools\llamacpp\gguf\` + new launch/smoke test; mirror to `.pi` |
| Plaintext HF token in `REFERENCE.md` | token embedded in a doc | `REFERENCE.md:41` `hf_...` (value deliberately not copied here) | Rotate/remove or move to an env var; hygiene, unrelated to the model switch |
| Old duplicate launcher `E:\GNight\.tools\ask-eyes.ps1` | old model id, no port param; mtime 14.09.2026 | `E:\GNight\.tools\ask-eyes.ps1:1` `(qwen3-vl-8b ...)`, `:29` `model = "qwen3-vl"`; still referenced by `REFERENCE.md:61` | Retire, or replace body with a forward to `C:\Users\Ignat\.claude\skills\ask-eyes\scripts\ask-eyes.ps1` |
| `computer-use-vision` docs stale | calls ask-eyes "qwen3-vl-8b" and points at the old restart | `computer-use-vision\SKILL.md:13` `qwen3-vl-8b via llama.cpp`; `:37` `E:\GNight\.tools\llamacpp\llama-server.exe ... -ngl 32` | Update the two lines; `see-screen.ps1:33` already delegates to the switched script, so code needs no change |
| No autostart / watchdog | process has run 11 days but nothing re-creates it | 193 scheduled tasks, `llama_action_hits=0`; no HKCU Run value; Startup folder = `SleepOnLan.lnk` only | Either register `default_start.ps1` at logon (scheduled task / shortcut) or document manual start in `SKILL.md` |
| No recorded post-switch benchmark | `answers.jsonl` only has two pre-switch answers | `_work\answers.jsonl` 2 lines, `"tag":"old_A"`/`"old_B"`, `"ts":"2026-11-26T02:12:22"`, elapsed 2394/3571 ms; model files landed 02:19-02:20 | Run one labelled `ask-eyes.ps1` query on a known image (e.g. `Research\evidence\w73_back_returns_mainmenu.png`) and append the receipt to `answers.jsonl` |
| Duplicate 7.5 GB model copy | a second complete pair under `models\` | `C:\Users\Ignat\.tools\llamacpp\models\`: same sizes, `fetch.log` `2026-11-30T23:47:24 DONE ... 6743680224/6743680224` and `:23:50:33 ALL DONE` | Optional: delete `models\` after confirming the server loads from `gguf\` (it does) |

## CONFLICTS / UNVERIFIED

- **Model branding vs goal wording.** The goal says "Qwen3.5-VL 9B"; the artifact, repo and server id carry **no "VL" token** (`Qwen3.5-9B-UD-Q5_K_XL.gguf`, `unsloth/Qwen3.5-9B-GGUF`). The loaded model does report `input_modalities:["text","image","video"]` via `/v1/models`, so it is functionally a vision model. Whether the official name includes "VL" is **UNVERIFIED** — the switch's substance is met either way.
- **`SKILL.md` is what this session's skill listing shows.** The listing text `qwen3-vl-8b via llama.cpp server` is `SKILL.md:3` verbatim, confirming the loaded skill metadata is the stale file, not a cached artifact.
- **Same-model evidence is inference-heavy.** No post-switch answer is labelled with the model that produced it; `srv-default.log` proves a 1415-token prompt (image-sized under `--image-min-tokens 1024`) was processed at t=75 s, but not which client or image.
- **`/v1/models` id is the full path, while the script sends `"qwen3.5-9b"`.** llama.cpp ignores the model field, and the 13k-task log shows no rejection; no error was found. Marked as design smell, not a defect.
- **The `models\` pair was re-downloaded on 2026-11-30** after the server had already been running the `gguf\` pair since 11-26. Both are complete; why the duplicate exists is **UNVERIFIED** (the fetch script's own comment cites ~30 KB/s link speed).
- **No inference test was run by this lane** (read-only): only GET `/health`, `/v1/models`, `/props`. A chat completion would have been a write to temp and is outside the lane's remit.

## Notes for the synthesizer

- Operational status: **the eyes are looking through Qwen3.5-9B Q5_K_XL right now**, on :8081, PID 15264, and have been since 2026-11-26 02:31. Do not schedule "switch the model" work — that part is done.
- The remaining work is documentation and durability, not inference: 5 stale docs (`SKILL.md`, `REFERENCE.md`, `computer-use-vision\SKILL.md`, `E:\GNight\.tools\ask-eyes.ps1`, and the `.pi` mirrors), one silent-revert trap (`SKILL.md:62`), no autostart, no labelled smoke receipt.
- Suggested single work item: "Update ask-eyes skill docs to the live Qwen3.5-9B runtime; replace the restart command with `default_start.ps1`'s; add a labelled smoke receipt." Estimated 4 file edits + 1 command, no rebuild, no editor.
- The old 8B stack (~6.3 GB under `E:\GNight\.tools\`) plus the duplicate ~7.5 GB under `C:\Users\Ignat\.tools\llamacpp\models\` are reclaimable disk, but only after the docs stop pointing at them, otherwise the revert trap stays armed.
