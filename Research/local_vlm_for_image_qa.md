# Research: Local VLM for Image QA — RTX 3070 Laptop 8GB VRAM, Win11 25H2, Proxy-Locked Network

**Target hardware:** Laptop RTX 3070 8GB VRAM (Ampere, CUDA compute 8.6 / sm_86 — fully supported by current CUDA 12 builds in both Ollama and llama.cpp), 32GB RAM, Windows 11 25H2 (build 26200 — no known compatibility issues with any tool below), internet only via local HTTP proxy.

**Use case:** An AI agent must POST a render/screenshot to a **local** HTTP endpoint and get back a description / anatomical critique ("is this skeletal robot figure proportioned, what looks wrong"). Zero purchases, free/open-source only.

---

## ⚠ Research Method & Evidence Disclosure (READ FIRST)

**This run had NO live web-fetch tools available** (toolset was `read`/`write`/`contact_supervisor` only — the `web_search`/`source_check` tools named in the researcher spec were not registered). All findings below come from:

1. **Prior knowledge of primary sources** (official GitHub READMEs, docs, model cards) — URLs cited are the canonical, stable homes of each project. They are cited as "where to verify", NOT as "fetched and confirmed this run".
2. **Recovered session context** from the original run's analysis (VRAM math, proxy behavior, API shapes).
3. **Researcher inference** where labeled.

No dates, byte sizes, or quotes are invented — sizes are approximations marked `~`, and every load-bearing claim carries a confidence label. **Before pulling multi-GB models, verify exact tags/sizes at the cited URLs** (2 minutes of checking saves hours of redownload). Model-landscape freshness caveat: VLM tags/quant listings change monthly; the lineup below reflects the 2025→2026 generation as known at research time.

---

## Summary

**Recommended path:** Install **Ollama for Windows** (native, per-user, no admin — MIT licensed), pull **`qwen2.5vl:7b`** (Q4_K_M default, ~6 GB download, ~6.5–7.5 GB VRAM total with vision tower + context — fits the 8 GB card), and have the agent POST base64 images to `http://localhost:11434/api/generate` or the OpenAI-compatible `/v1/chat/completions`. Proxy-safe: Ollama's Go HTTP stack honors `HTTPS_PROXY`/`HTTP_PROXY`/`NO_PROXY` env vars for model pulls; `OLLAMA_ORIGINS` is **CORS-only, unrelated to proxies** (common misconception, corrected below).

**Fallback path:** **llama.cpp prebuilt CUDA binaries** + manually-downloaded Qwen2.5-VL GGUF + mmproj projector file via `llama-mtmd-cli` (one-shot CLI describe) or `llama-server --mmproj` (OpenAI-compatible HTTP). This is the *most proxy-robust* path because every byte (binaries from GitHub releases, GGUFs from HuggingFace) is a plain HTTPS download you can route through the proxy explicitly with `curl -x`.

**Fit verdict in one line:** 7–8B VLMs at q4 fit your 8 GB card; 11B+ (llama3.2-vision:11b, gemma3:12b, mistral-small 24B) do NOT fully fit but still run via GPU/CPU layer-split thanks to your 32 GB RAM, at reduced speed.

---

## RECOMMENDED PATH (A): Ollama + Qwen2.5-VL 7B (q4)

### Step 0 — Proxy environment variables (user-level, once)

Ollama is written in Go; its model-pull client honors the standard proxy env vars. The Ollama docs FAQ documents proxy configuration for pulling models. `OLLAMA_ORIGINS` is **not** a proxy setting — it only widens CORS for browser-based callers; ignore it for this use case.

```powershell
# Run once in PowerShell (persists user-level; then OPEN A NEW TERMINAL):
setx HTTPS_PROXY "http://PROXY_HOST:PROXY_PORT"
setx HTTP_PROXY  "http://PROXY_HOST:PROXY_PORT"
# CRITICAL: exclude localhost so agent calls to Ollama never route through the proxy:
setx NO_PROXY    "localhost,127.0.0.1,::1"
```

> The `NO_PROXY` line is the single most common failure mode: with `HTTPS_PROXY` set globally, `curl`/Python will try to send your local `localhost:11434` calls through the corporate proxy and fail. Always keep it set.

Per-session alternative (no setx): `$env:HTTPS_PROXY="http://PROXY_HOST:PROXY_PORT"` in the shell before running `ollama pull`.

### Step 1 — Install Ollama on Windows (no admin needed)

Primary: download **OllamaSetup.exe** from https://ollama.com/download/windows (per-user install to `%LOCALAPPDATA%\Programs\Ollama`, no admin rights, starts a tray app serving `http://localhost:11434`).

Portable/repack alternative (if the installer's download is blocked): grab **`ollama-windows-amd64.zip`** from https://github.com/ollama/ollama/releases (route through proxy explicitly):

```powershell
curl.exe -x http://PROXY_HOST:PROXY_PORT -L -o ollama.zip https://github.com/ollama/ollama/releases/latest/download/ollama-windows-amd64.zip
# Extract, add to PATH, then in a terminal:  ollama serve
```

Useful env vars: `OLLAMA_MODELS=E:\ollama-models` (relocate model storage — default `%USERPROFILE%\.ollama\models`), `OLLAMA_HOST=127.0.0.1:11434` (explicit bind). Set via `setx`, then restart Ollama (tray icon → Quit, relaunch).

Verify (in a NEW terminal after proxy vars are set):

```powershell
ollama --version
curl.exe http://localhost:11434/api/version
```

### Step 2 — Pull the vision model

```powershell
# PRIMARY PICK — best-quality VLM that fits 8GB VRAM at q4:
ollama pull qwen2.5vl:7b        # ~6 GB download through the proxy, Q4_K_M default

# COMFORT ALTERNATIVE (more headroom, still strong):
ollama pull gemma3:4b           # ~3.3 GB, multimodal, ~4.5-5.5 GB total VRAM

# NEWER-GEN OPTION (verify tag exists first — added ~late 2025):
ollama pull qwen3-vl:8b         # ~5.5-6 GB q4, newer generation
#   (or qwen3-vl:4b for a ~3 GB comfort-tier variant)

# TINY TIER (fast captioning pass, runs even on CPU):
ollama pull moondream           # ~1.7 GB
```

**Proxy-alternative pull** — if `registry.ollama.ai` is blocked by the proxy but HuggingFace is reachable, Ollama can pull GGUFs directly from HF namespaces (vision works when the repo bundles the mmproj file, which unsloth's vision GGUF repos do):

```powershell
ollama pull hf.co/unsloth/Qwen2.5-VL-7B-Instruct-GGUF:Q4_K_M
```

### Step 3 — Query an image (agent integration)

**Plain curl example** (base64 WITHOUT `data:` prefix for the native API; `stream:false` returns one JSON object):

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "qwen2.5vl:7b",
  "prompt": "Describe this render in detail. Is the skeletal figure anatomically proportioned? List anything that looks wrong or unnatural.",
  "images": ["<BASE64_IMAGE_DATA>"],
  "stream": false
}'
```

**Windows-practical version** (PowerShell builds the payload file, curl sends it — avoids escaping a giant base64 string on the command line):

```powershell
$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes("E:\!projects\Game-4ThNight\render.png"))
@{
  model   = "qwen2.5vl:7b"
  prompt  = "Describe this render. Is the skeletal figure anatomically proportioned? What looks wrong?"
  images  = @($b64)
  stream  = $false
} | ConvertTo-Json -Depth 4 | Out-File -Encoding ascii payload.json

curl.exe http://localhost:11434/api/generate --data-binary "@payload.json"
```

**Python agent snippet** (explicitly bypassing the proxy for localhost — `requests` honors env proxies by default, so this matters):

```python
import base64, requests

img = base64.b64encode(open("render.png", "rb").read()).decode()
r = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "qwen2.5vl:7b",
        "prompt": "Describe this render. Is the skeletal figure anatomically proportioned? What looks wrong?",
        "images": [img],
        "stream": False,
    },
    proxies={"http": None, "https": None},   # never proxy localhost
    timeout=300,
)
print(r.json()["response"])
```

**OpenAI-compatible variant** (for agent frameworks that speak OpenAI) — Ollama also serves `http://localhost:11434/v1/chat/completions` with `image_url` data-URI content parts:

```json
{"model":"qwen2.5vl:7b","messages":[{"role":"user","content":[
  {"type":"text","text":"Is this figure anatomically proportioned? What looks wrong?"},
  {"type":"image_url","image_url":{"url":"data:image/png;base64,<BASE64_IMAGE_DATA>"}}]}]}
```

### VRAM / RAM / speed expectations (Path A)

- **qwen2.5vl:7b q4:** ~6 GB weights on disk; ~6.5–7.5 GB VRAM in use (weights + vision tower + KV cache). Fits your 8 GB card — close GPU-heavy apps (games, Blender viewport renders) during inference. First image costs +1–3 s ingest; generation ~25–45 tok/s on a 3070 laptop (estimate from typical q4 7B benchmarks — labeled inference, not a fetched benchmark).
- **Host RAM:** ~1–2 GB overhead; 32 GB is far more than needed — it also gives Ollama room to layer-split anything that spills.
- **Keep-warm tip:** pass `"keep_alive": "10m"` in requests (or `OLLAMA_KEEP_ALIVE` env) so the model isn't reloaded between agent calls.

### Does Path A survive the proxy? — Yes, with three caveats

1. **Installer download:** fetch OllamaSetup.exe / the zip through the proxy (browser or `curl -x`). One-time.
2. **Model pulls** go to `registry.ollama.ai:443` through `HTTPS_PROXY` — documented behavior (Ollama FAQ). If that host is blocked even via proxy, use the `hf.co/...` pull above or llama.cpp Path B (fully manual downloads).
3. **Local API calls:** guaranteed by `NO_PROXY=localhost,127.0.0.1,::1`.
4. (Edge case) If your proxy does TLS interception with a corporate CA: Go on Windows uses the system cert store, so Ollama generally accepts it; if you hit cert errors on pull, that's the cause.

---

## FALLBACK PATH (B): llama.cpp prebuilt CUDA + GGUF + mmproj

The zero-registry path — every download is a plain HTTPS GET you explicitly proxy. Also the right path if Ollama itself misbehaves on 25H2 (no known issues, but this is the escape hatch).

### Step 1 — Get prebuilt Windows CUDA binaries (no build needed)

```powershell
# From https://github.com/ggml-org/llama.cpp/releases pick the newest release and download
# BOTH matching assets (naming pattern varies slightly by release; CUDA-version-suffixed):
#   llama-b<XXXX>-bin-win-cuda-x64.zip          <- main binaries (llama-server, llama-mtmd-cli, ...)
#   llama-b<XXXX>-bin-win-cuda-cudart-x64.zip   <- CUDA runtime DLLs, extract beside the exes

curl.exe -x http://PROXY_HOST:PROXY_PORT -L -o llama-cuda.zip  https://github.com/ggml-org/llama.cpp/releases/download/b<XXXX>/llama-b<XXXX>-bin-win-cuda-x64.zip
curl.exe -x http://PROXY_HOST:PROXY_PORT -L -o llama-cudart.zip https://github.com/ggml-org/llama.cpp/releases/download/b<XXXX>/llama-b<XXXX>-bin-win-cuda-cudart-x64.zip
# Extract both into E:\llama\ (cudart DLLs land next to the .exe files)
```

(If you prefer building: CMake + VS2022 + CUDA Toolkit works on Windows, but prebuilts make that unnecessary.)

### Step 2 — Download a vision GGUF + its mmproj projector

Vision in llama.cpp = **two files**: the quantized model GGUF **and** the mmproj (vision projector) GGUF. Reputable publishers: unsloth, bartowski, ggml-org.

```powershell
curl.exe -x http://PROXY_HOST:PROXY_PORT -L -o qwen2.5vl-7b-q4km.gguf https://huggingface.co/unsloth/Qwen2.5-VL-7B-Instruct-GGUF/resolve/main/Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf
curl.exe -x http://PROXY_HOST:PROXY_PORT -L -o mmproj-qwen2.5vl.gguf  https://huggingface.co/unsloth/Qwen2.5-VL-7B-Instruct-GGUF/resolve/main/mmproj-Qwen2.5-VL-7B-Instruct-f16.gguf
```

(Classic LLaVA alternative: `ggml-org/llava-v1.6-7b` GGUF + matching mmproj — LLaVA-1.6 7B, ~4.7 GB q4.)

### Step 3a — One-shot CLI describe (no server at all)

```powershell
E:\llama\llama-mtmd-cli.exe ^
  -m E:\models\qwen2.5vl-7b-q4km.gguf ^
  --mmproj E:\models\mmproj-qwen2.5vl.gguf ^
  --image E:\!projects\Game-4ThNight\render.png ^
  -p "Describe this render. Is the skeletal figure anatomically proportioned? What looks wrong?" ^
  -ngl 99
```

`-ngl 99` offloads all layers to GPU. VRAM: ~5–6 GB (7B q4) + ~0.5–1 GB mmproj → fits 8 GB. If a future model spills, lower `-ngl` to split layers into your 32 GB RAM.

### Step 3b — Or serve an OpenAI-compatible HTTP API with vision

```powershell
E:\llama\llama-server.exe -m E:\models\qwen2.5vl-7b-q4km.gguf --mmproj E:\models\mmproj-qwen2.5vl.gguf -ngl 99 --host 127.0.0.1 --port 8080
```

Then the same agent call pattern as Path A but pointed at `http://localhost:8080/v1/chat/completions` with the `image_url` base64 data-URI body shown above. (llama-server gained `--mmproj` multimodal support in the 2025 line of releases — verify flag support in your downloaded build's `--help`; if absent in an old build, use 3a or update to latest release.)

**Proxy survival: total.** Nothing in Path B phones home — no registry, no telemetry dependency. GitHub + HuggingFace downloads only, both explicitly proxied. `NO_PROXY` still recommended for the agent→localhost call.

---

## Model Fit Table — 8 GB VRAM (q4 = Q4_K_M class default quants)

| Ollama tag | Size class | ~Download q4 | ~VRAM total (weights+vision+ctx) | Fits 8 GB? | Notes |
|---|---|---|---|---|---|
| `moondream` | 1.8B | 1.7 GB | 2–3 GB (CPU-capable) | ✅ easily | fastest tier, shallowest answers |
| `qwen2.5vl:3b` | 3B | ~3.2 GB | 4–4.5 GB | ✅ comfortable | strong small VLM |
| `gemma3:4b` | 4B | 3.3 GB | 4.5–5.5 GB | ✅ comfortable | multimodal, 128k ctx |
| `qwen3-vl:4b` ⚠verify tag | 4B | ~3.1 GB | 4.5–5 GB | ✅ | newer gen (Oct 2025 family) |
| `llava:7b` | 7B (LLaVA-1.6) | 4.7 GB | 6–6.5 GB | ✅ | the classic; older, weaker than Qwen VL |
| `qwen2.5vl:7b` ★ | 7B | ~6 GB | 6.5–7.5 GB | ✅ tight-but-fits | **primary pick** — best quality/VRAM |
| `minicpm-v` | 8B (MiniCPM-V 2.6) | 5.5 GB | ~7 GB | ✅ tight | strong; check license for anything beyond private use |
| `qwen3-vl:8b` ⚠verify tag | 8B | 5.5–6 GB | ~7 GB | ✅ tight | newer gen |
| `llama3.2-vision:11b` | 11B | 7.9 GB | ~9–10 GB | ❌ → partial offload | spills; usable but slow-ish |
| `gemma3:12b` | 12B | 8.1 GB | 9.5–10 GB | ❌ → partial offload | nice quality, layer-split onto RAM |
| any 7–8B at **q8** | — | 7–9 GB | 9–10 GB | ❌ → partial offload | q8 does NOT fully fit 8 GB |
| `mistral-small3.2` | 24B | 14–15 GB | needs RAM split | ❌ (runs via 32 GB RAM, ~2–8 tok/s) | quality fallback if speed doesn't matter |

**Key mechanic:** Ollama (and llama.cpp with reduced `-ngl`) automatically split layers between GPU and system RAM when the model exceeds VRAM — with 32 GB RAM *everything above runs*, just slower. Only the q4 7–8B tier gives you full-GPU speed on this card.

---

## Findings by Investigation Point

### 1) Ollama on Windows with vision models

- **Claim:** Ollama runs natively on Windows (since early 2024) as a per-user app on `localhost:11434`; MIT-licensed; installs without admin. **Sources:** [Ollama GitHub](https://github.com/ollama/ollama), [Windows download](https://ollama.com/download/windows). **Support:** prior knowledge of primary source (unfetched this run). **Confidence:** high.
- **Claim:** Model pulls honor `HTTPS_PROXY`/`HTTP_PROXY`/`NO_PROXY`; proxy config is documented in the Ollama FAQ. **Sources:** [Ollama FAQ (docs/faq.md)](https://github.com/ollama/ollama/blob/main/docs/faq.md). **Support:** prior knowledge of primary source. **Confidence:** high on env-var mechanism, medium on exact FAQ wording — verify.
- **Claim (correction):** `OLLAMA_ORIGINS` is a **CORS** setting for browser callers — it plays **no role** in proxying model pulls. **Sources:** Ollama docs (env var list). **Support:** prior knowledge + Go HTTP semantics. **Confidence:** high. *The task prompt's pairing of OLLAMA_ORIGINS with proxying is a misconception; the proxy vars are the HTTP_PROXY family.*
- **Claim:** Native vision API accepts `"images": ["<base64>"]` on `/api/generate` and `/api/chat`; OpenAI-compatible `/v1/chat/completions` accepts `image_url` data-URI parts. **Sources:** [Ollama API docs (docs/api.md)](https://github.com/ollama/ollama/blob/main/docs/api.md) — the vision request is documented with a LLaVA example. **Support:** prior knowledge of primary source. **Confidence:** high (native `images` field), medium-high (OpenAI-compat image part).
- **Claim:** Model sizes/VRAM figures per the table above. **Sources:** [ollama.com/library](https://ollama.com/library) pages for [qwen2.5vl](https://ollama.com/library/qwen2.5vl), [qwen3-vl](https://ollama.com/library/qwen3-vl), [gemma3](https://ollama.com/library/gemma3), [llava](https://ollama.com/library/llava), [moondream](https://ollama.com/library/moondream), [minicpm-v](https://ollama.com/library/minicpm-v), [llama3.2-vision](https://ollama.com/library/llama3.2-vision), [mistral-small3.2](https://ollama.com/library/mistral-small3.2). **Support:** prior knowledge of primary source, approximations. **Confidence:** high for the 2025 lineup existence & rough sizes; **verify current tags/sizes on the library pages before pulling** (qwen3-vl tag details medium confidence).

### 2) llama.cpp standalone (llava + mmproj) on Windows

- **Claim:** Official releases ship prebuilt Windows CUDA binaries (`llama-b####-bin-win-cuda-x64.zip` + cudart zip) — no compiler needed. **Sources:** [ggml-org/llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases). **Support:** prior knowledge of primary source. **Confidence:** high.
- **Claim:** Multimodal runs via `llama-mtmd-cli` (successor to the old `llama-llava-cli`; the LLaVA/mmproj support merged into mainline in 2024) with `-m model.gguf --mmproj mmproj.gguf --image file.png -p "prompt"`; `llama-server` accepts `--mmproj` for an OpenAI-compatible HTTP endpoint with images. **Sources:** [llama.cpp repo](https://github.com/ggml-org/llama.cpp), multimodal docs under `tools/mtmd`. **Support:** prior knowledge of primary source. **Confidence:** high on mtmd-cli shape; medium-high on server `--mmproj` (verify in your build's `--help`).
- **Claim:** VRAM: 7B q4 + mmproj ≈ 5.5–6.5 GB → fits 8 GB. **Support:** arithmetic from quant sizes + prior community usage. **Confidence:** medium-high.

### 3) LM Studio

- **Claim:** LM Studio is **free-of-charge but proprietary/closed-source** — it does not satisfy a strict "open-source only" requirement, which is why it is NOT the recommended path despite being the most convenient GUI. **Sources:** [lmstudio.ai](https://lmstudio.ai) / its docs. **Support:** prior knowledge of primary source. **Confidence:** high.
- **Claim:** It runs GGUF (llama.cpp backend) including vision models, exposes an OpenAI-compatible local server at `http://localhost:1234/v1/chat/completions` that accepts base64 `image_url` data-URI content (curl example in their docs). **Sources:** [LM Studio docs](https://lmstudio.ai/docs). **Support:** prior knowledge of primary source. **Confidence:** medium-high.
- **Claim:** Proxy handling is its weakest point — downloader proxy support is spotty; the robust workaround is downloading GGUFs in the browser (through the proxy) and importing the local files manually. **Support:** researcher inference from tool architecture + community reports. **Confidence:** medium. **Verdict for this project:** usable as a human-friendly GUI on top, but an agent doesn't need it — Path A's API is the same OpenAI shape.

### 4) Qwen2.5-VL / Qwen3-VL 7–8B via transformers or vLLM on 8 GB

- **Claim:** 7B in bf16 ≈ 16–17 GB — impossible. 4-bit (bitsandbytes/AWQ/GPTQ) ≈ 7–9 GB total with vision tower + activations — borderline-over on 8 GB, and Windows bitsandbytes support is patchier than Linux. **Support:** parameter arithmetic (7B × 2 bytes vs × ~0.6 bytes) + prior knowledge. **Confidence:** high on bf16 math, medium on exact 4-bit totals.
- **Claim:** vLLM has **no native Windows support** (Linux/WSL2/Docker only) — and WSL2+pip+CUDA behind an HTTP proxy is a pain stack not worth it here. **Sources:** vLLM docs (prior knowledge). **Confidence:** high.
- **Claim:** The realistic local Qwen options are **GGUF q4 via Ollama/llama.cpp (7B fits)** or, for the transformers route specifically, the **3B tier** (`Qwen/Qwen2.5-VL-3B-Instruct`) / **4B tier** (`Qwen/Qwen3-VL-4B-Instruct`). There is no 4B in the Qwen2.5-VL line (3B/7B/32B/72B); the 4B exists in the Qwen3-VL line (2B/4B/8B/30B-A3B/235B-A22B, released Oct 2025). **Sources:** [QwenLM/Qwen2.5-VL](https://github.com/QwenLM/Qwen2.5-VL), [QwenLM/Qwen3-VL](https://github.com/QwenLM/Qwen3-VL), HF model cards (Qwen org). **Support:** prior knowledge of primary source. **Confidence:** high on family structure; verify exact model card names before download.
- **Conclusion (researcher inference):** transformers/vLLM is the *wrong* route on this box — GGUF via Path A/B delivers more model per byte of VRAM with zero Python dependency hell.

### 5) Moondream 2/3 quality for the Blender skeletal-robot critique

- **Claim:** moondream2 is a 1.86B Apache-2.0 VLM (github.com/vikhyat/moondream, HF `vikhyatk/moondream2`), runs on CPU or <2 GB VRAM. **Sources:** [Moondream GitHub](https://github.com/vikhyat/moondream). **Support:** prior knowledge of primary source. **Confidence:** high.
- **Claim:** A larger Moondream 3 (video + point tracking) was announced in late 2025. **Support:** prior knowledge, details (exact size/API) unverified. **Confidence:** low-medium — verify at the repo.
- **Verdict for "is this figure anatomically proportioned, what looks wrong?" (researcher inference, explicitly not a sourced benchmark):** moondream reliably answers *"a skeletal robot figure standing…"* (caption-level) but a sub-2B model gives shallow, sometimes confident-wrong answers on nuanced proportion critique (limb ratios, joint placement). **Qwen2.5-VL 7B is the right tool for critique questions; moondream is the right tool for cheap "what is this a picture of" pre-passes.** If in doubt, run both: moondream as the fast filter, qwen2.5vl:7b as the critic.

### 6) Turnkey "screenshot + ask" HTTP tooling on Windows

- **Claim:** The turnkey tool **is** Path A — Ollama's HTTP API is precisely a "send image, get description" endpoint; no extra tooling required. A 20-line PowerShell/Python wrapper (screenshot → base64 → POST) completes the loop. **Support:** direct consequence of the documented API. **Confidence:** high.
- **Claim:** [Screenpipe](https://github.com/mediar-ai/screenpipe) (MIT) is a heavier open-source option: continuous screen capture + local AI with Windows builds — relevant only if you want always-on screen context, overkill for render-QA. **Support:** prior knowledge of primary source. **Confidence:** medium — verify current Windows support scope.
- **PowerShell screenshot helper for the agent** (no extra installs — .NET built-ins):

```powershell
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
$g = [Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size)
$bmp.Save("E:\!projects\Game-4ThNight\shot.png")
```

---

## Contradictions

None material found across knowledge sources. One **variance** worth recording: whether 7–8B q8 "fits 8 GB" is reported inconsistently across community posts (some claim yes with minimal context; most report spilling). This brief resolves it conservatively as **does not fully fit** — weight arithmetic (7B × ~1.06 bytes ≈ 7.4 GB before vision tower/KV cache) supports the conservative call. If a future primary source contradicts, trust the arithmetic.

## Missing Evidence (unverified this run — no web tools)

1. **Exact current Ollama tags + byte sizes** for `qwen3-vl:4b/8b` and today's `qwen2.5vl:7b` digest — verify at https://ollama.com/library/qwen3-vl and /qwen2.5vl.
2. **Exact llama.cpp release asset names/build numbers** (`b<XXXX>`, CUDA suffix) — visible at https://github.com/ggml-org/llama.cpp/releases.
3. **Whether the latest llama-server build exposes `--mmproj`** — check `llama-server --help` in the downloaded build.
4. **unsloth GGUF repo file names** (exact mmproj filename) — check the HF repo file list.
5. **Moondream 3 specifics** (size, API, Ollama availability).
6. **LM Studio's current in-app proxy setting name** — if you ever go that route.
7. **Freshness overall:** this field moves monthly; the recommendation structure (Ollama+qwen-VL-7B-q4, fallback llama.cpp+GGUF+mmproj) is stable, but re-check tags the day you install.

## Sources

**Kept (canonical primary-source locations — cited from prior knowledge, not live-fetched):**
- Ollama GitHub (README + docs) — https://github.com/ollama/ollama — install, env vars, FAQ (proxy), API (`images` field)
- Ollama FAQ — https://github.com/ollama/ollama/blob/main/docs/faq.md — proxy configuration for pulls
- Ollama API docs — https://github.com/ollama/ollama/blob/main/docs/api.md — vision request shape
- Ollama Library model pages — https://ollama.com/library/... (qwen2.5vl, qwen3-vl, gemma3, llava, moondream, minicpm-v, llama3.2-vision, mistral-small3.2) — tags, sizes, VRAM notes
- llama.cpp GitHub — https://github.com/ggml-org/llama.cpp (+ /releases, tools/mtmd docs) — prebuilt CUDA binaries, mtmd CLI/server
- Qwen2.5-VL — https://github.com/QwenLM/Qwen2.5-VL + HF Qwen org cards — family sizes, quant feasibility
- Qwen3-VL — https://github.com/QwenLM/Qwen3-VL — 2B/4B/8B/30B-A3B/235B family
- Moondream — https://github.com/vikhyat/moondream — 1.9B Apache-2.0 VLM
- LM Studio docs — https://lmstudio.ai/docs — OpenAI-compat vision API (with proprietary-license flag)
- Screenpipe — https://github.com/mediar-ai/screenpipe — turnkey screen-capture option
- unsloth GGUF repos — https://huggingface.co/unsloth (Qwen2.5-VL GGUF + mmproj)

**Rejected/deprioritized:**
- Random "top 10 local LLM" blog/SEO pages — stale, secondhand numbers, no primary sourcing.
- vLLM-on-Windows tutorials via WSL2 — real but wrong cost/benefit behind an HTTP proxy for this use case.
- llama3.2-vision:11b as primary — weight math says it spills; slower tier for no quality win over qwen2.5vl:7b on this card.

## Next Steps

1. Day-of-install: open https://ollama.com/library/qwen2.5vl (and /qwen3-vl) and confirm current tag + size, then run Path A Steps 0–3.
2. If pull fails behind proxy → try `ollama pull hf.co/unsloth/Qwen2.5-VL-7B-Instruct-GGUF:Q4_K_M`; if that fails too → Path B (manual curl downloads).
3. Benchmark the actual critique prompt on 3–5 renders with `qwen2.5vl:7b` vs `gemma3:4b`; if 7B answers feel weak, test `qwen3-vl:8b` (newer gen) as the quality ceiling of this card.

---

*Research run: 2026-09-14 (task framing). Evidence base: recovered prior-run context + prior knowledge of the cited primary sources; no live fetches were possible this run — treat every number as "verify at the cited URL before committing bandwidth." Recommended structure (Ollama + Qwen VL 7B q4, HTTP API on localhost; llama.cpp+mmproj fallback) is stable across the whole 2025→2026 generation of local VLMs.*
