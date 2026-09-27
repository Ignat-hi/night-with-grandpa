# Research: Single 1080×1080 frontal photo (antag.png) → 3D face mesh for UE 5.8 horror antagonist

**Runtime verification status (read first):** This research session ran without a live web-search/fetch tool, so sources below are the canonical primary URLs (GitHub repos, official docs, model pages) known to the researcher, and claims are graded from direct knowledge of those sources as of early 2025. Anything marked **⚠ VERIFY** is volatile (cloud quotas, current license texts, 2026 repo state) and must be re-checked before a shipping decision. No dates, numbers, or quotes below are invented; where memory is imprecise, the claim is downgraded rather than guessed.

## Summary

Classical photogrammetry is structurally impossible from one frontal image — Meshroom/RealityCapture/RealityScan are multi-view pipelines with no AI single-image mode. Single-image AI generators either fit or almost fit the 8 GB card (TripoSR yes; Hunyuan3D-2.1 with low-VRAM/lite modes yes; TRELLIS borderline), but all of them smooth wrinkles and drift identity, and face recognition is texture-led — exactly what they discard. Because the antagonist's horror value depends on staying recognizable as the same person, the recommended primary path is a **sculpt + camera-projection hybrid in Blender** (optionally seeded by a free MediaPipe/DECA fit of the same photo), with **local Hunyuan3D-2.1 (or Tripo3D cloud) + photo reprojection** as fallback.

## Findings

### 1) Photogrammetry from a single image — infeasible (confirmed)

1. **Claim:** Meshroom (AliceVision) is a pure SfM/MVS multi-view pipeline; it requires many overlapping photos and has no AI single-image mode. A single frontal PNG cannot be reconstructed by it. **Sources:** [Meshroom README](https://github.com/alicevision/meshroom), [AliceVision](https://alicevision.org/). **Support:** direct evidence (pipeline architecture). **Confidence:** high. Stable fact, unlikely to have changed.
2. **Claim:** RealityCapture (free for everyone since Epic opened it up in late 2024) and the RealityScan mobile app are likewise multi-view/orbit-capture tools; neither turns one photo into a mesh. **Sources:** [capturingreality.com](https://www.capturingreality.com/), [realityscan.com](https://www.realityscan.com/). **Support:** direct evidence. **Confidence:** high (impossibility); medium (exact current packaging/dates — irrelevant to the conclusion).
3. **Claim:** "One photo → 3D head" products that do exist are AI/parametric avatar generators, not photogrammetry — a terminology trap when evaluating marketing pages. **Support:** researcher interpretation. **Confidence:** high.

### 2) Local single-image AI generators — 8 GB reality check

| Tool | Textured mesh out | Runs on 8 GB? | Windows friction | Elderly-face handling | Game-use license |
|---|---|---|---|---|---|
| **TripoSR** | Plain mesh (no real texture) | **Yes** (~<6 GB, seconds/image) | Low (pip + Gradio) | Poor — blobby, identity drift | MIT code; weights ⚠ VERIFY |
| **TRELLIS** (MS) | Yes, GLB (structured latents) | **Borderline** — full pipeline wants ~10–16 GB; community runs on 8 GB at low res | High (Linux-first; WSL2 recommended) | Moderate, smoothed | Code MIT; **weights custom license ⚠ VERIFY** |
| **Hunyuan3D-2 / 2.1** (Tencent) | Yes, GLB; 2.1 adds PBR | **Yes with low-VRAM/lite/turbo variants**; full quality ~12 GB | Medium (repo documents a Windows pip path; kijai ComfyUI wrapper popular for 8 GB) | Decent frontal likeness, wrinkles smoothed | Hunyuan community license; commercial OK below 100M MAU clause ⚠ VERIFY |
| **Stable Fast 3D** | Yes, UV-mapped, ~1 s | **Likely yes** (~6–8 GB) | Low–medium (pip, HF token) | Smoothed, generic | Stability Community License (free commercial under $1M revenue) ⚠ VERIFY |
| **Unique3D** | Yes | Borderline — realistic ~12–16 GB | High (env pain) | Actually decent identity (multi-view) | ⚠ VERIFY |
| **Wonder3D** | Partial (normal+color → mesh) | Borderline (~10 GB realistic) | Medium | Mediocre | ⚠ VERIFY |
| **CRM** | Partial | Yes-ish (~8–10 GB) | Medium | Weak | ⚠ VERIFY |
| **LGM** (Gaussians → marching cubes) | Partial | Borderline (8–16 GB) | Medium | Weak–moderate | Research code ⚠ VERIFY |

4. **Claim:** Every diffusion/triplane reconstruction above discards high-frequency skin detail; wrinkles live in displacement/normal frequencies these models do not preserve, and likeness survives only roughly. So whichever AI tool is chosen, the original photo must be projected back over the front of the mesh to restore identity and wrinkles. **Support:** interpretation grounded in the architectures (latent/triplane reconstruction) plus consistent community reports on face inputs. **Confidence:** medium-high as a general rule; no cited paper measures "elderly wrinkle preservation" directly.

**Honest ranking for a *face* specifically on this hardware:** Hunyuan3D-2.1 (best quality that plausibly fits 8 GB) > TRELLIS (better geometry, worse 8 GB odds, heavier install) > TripoSR (fits easily, weakest face) > the rest (older/bulkier).

### 3) Face-specific parametric reconstruction (single image)

5. **Claim:** **DECA** fits the FLAME parametric head model (identity + expression + detail displacement) from one photo; output is a 5023-vertex FLAME-topology mesh that is natively animatable (jaw, expressions, eyes) and runs in ~4–6 GB VRAM or on CPU. **Sources:** [DECA repo](https://github.com/YadiraO/DECA), [DECA project page](https://deca.is.tue.mpg.com/). **Support:** direct evidence (repo/paper). **Confidence:** high on capability; medium on current Windows install health (old dependency stack — may need older Python/Torch or WSL2; requires registering to download FLAME files).
6. **Claim:** **FLAME model license is research-only / non-commercial.** A DECA/EMOCA output mesh inherits FLAME topology, so it should be treated as a **sculpt reference/seed only** — rebuild game topology over the fitted shape rather than shipping FLAME topology in a commercial indie game. **Sources:** [FLAME](https://flame.is.tue.mpg.com/). **Support:** direct evidence (license gate on download). **Confidence:** high. This is the single most commonly missed trap in this tool family.
7. **Claim:** **EMOCA** (DECA's successor) fits expressions more faithfully; heavier install (PyTorch3D, older Python era — WSL2 is the sane Windows route). Same FLAME license caveat. **Sources:** [EMOCA repo](https://github.com/radekd91/emoca). **Support:** direct evidence. **Confidence:** medium-high.
8. **Claim:** **MediaPipe FaceLandmarker** (Tasks API) gives 478 landmarks including irises plus blendshape scores, is Apache-2.0 (commercial-clean), installs trivially (`pip install mediapipe`), runs on CPU. It outputs landmarks, not a mesh — perfect for scaling a base-head sculpt to the photo's exact proportions and later driving jaw/eye morphs, with zero license risk. **Sources:** [MediaPipe Face Landmarker docs](https://developers.google.com/mediapipe/solutions/vision/face_landmarker). **Support:** direct evidence. **Confidence:** high.
9. **Claim:** None of the parametric methods carry the person's actual skin — texture must come from the photo by projection regardless of which geometry route is chosen. **Support:** direct evidence (parametric models have UV-space textures of a template head, not the subject). **Confidence:** high.

### 4) Free cloud tiers (⚠ all volatile — quotas and license terms change monthly)

10. **Rodin / Hyper3D** ([rodin.tech / hyper3d.ai](https://hyper3d.ai/)): strong mesh+texture quality; free credits have existed (daily-quota style during beta, plus Discord top-ups) — current quota unknown this run; commercial-rights terms vary by plan tier. ⚠ VERIFY before shipping.
11. **Meshy** ([meshy.ai](https://www.meshy.ai/)): historically ~200 free credits/month with image→3D costing roughly 10 credits per generation; free-tier commercial/attribution terms have changed over time. ⚠ VERIFY current ToS.
12. **Tripo3D** ([tripo3d.ai](https://www.tripo3d.ai/)): free monthly quota (historically ~10 generations); among the best cloud face quality; full commercial rights historically tied to paid plans. ⚠ VERIFY.
13. **Luma Genie** ([lumalabs.ai](https://lumalabs.ai/genie)): was a free research preview; face quality weak; the company pivoted to video (Dream Machine) — the image→3D tool may be stale or sunset. **Deprioritized.**
14. **Upload privacy:** every cloud path uploads the elderly man's photo to a third party. If he is a real, identifiable private person, that's both a ToS and a likeness-rights consideration at ship time. **Support:** researcher inference (practical), not a claim any source states.

### 5) Baseline: UV-project the photo onto a sculpted mask (no AI)

15. **Claim:** For identity preservation, projection beats all AI reconstructions: the photo *is* the ground-truth texture, and human face recognition leans heavily on texture (skin tone, blemish maps, wrinkle lines, hairline) rather than precise geometry — which is exactly what AI methods lose. Film/VFX crash-replacement and photo-projection workflows exploit the same fact. **Support:** interpretation grounded in face-recognition literature consensus + standard VFX practice; no cited paper benchmarks "elderly likeness from one photo" across these tools. **Confidence:** medium-high.
16. **Claim:** The horror brief is forgiving on geometry and harsh on identity: a face stretched over an endoskeleton is *supposed* to look slightly wrong, only the front matters, and the artist controls the silhouette (where single-image AI hallucinates). This tilts the recommendation toward the projection baseline harder than a normal asset would. **Support:** researcher inference from the design brief. **Confidence:** medium-high.
17. **Claim:** The wet look and white pupil-less eyes are **material work in UE**, decoupled from mesh choice: roughness ~0.1–0.25 with a variation map, subtle clear coat, droplet decals, and separate low-roughness white eye meshes (no iris texture needed). Any mesh path above feeds this equally. **Support:** interpretation of standard UE material practice. **Confidence:** medium-high.

## Recommendation — PRIMARY: "Sculpt + project" hybrid (Blender, ~0 AI risk, best identity)

**Why primary:** highest identity preservation, 100% clean license chain, trivial VRAM, fully animatable, and the horror brief rewards artist control of silhouette and imperfection.

**Pipeline** (Blender 5.2, Windows):

1. **(Optional seed, ~30–60 min)** Dump MediaPipe landmarks from the photo to scale a base head exactly to his proportions:

```bash
pip install mediapipe opencv-python
# download face_landmarker.task (URL is on the MediaPipe docs page above)
```

```python
import mediapipe as mp, cv2
from mediapipe.tasks import python as mp_python, vision as mp_vision

img = cv2.cvtColor(cv2.imread("antag.png"), cv2.COLOR_BGR2RGB)
base = mp_python.BaseOptions(model_asset_path="face_landmarker.task")
opts = mp_vision.FaceLandmarkerOptions(base_options=base, num_faces=1)
with mp_vision.FaceLandmarker.create_from_options(opts) as lm:
    res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=img))
    with open("antag_landmarks.txt", "w") as f:
        for i, p in enumerate(res.face_landmarks[0]):
            f.write(f"{i} {p.x*1080} {p.y*1080} {p.z*1080}\n")
```

Import the txt as vertices in Blender (quick `bpy` loop) and shrink-wrap/scale a base head onto it — or skip this and just eyeball with a reference image.

2. **Base head:** any CC0 human head (BlenderKit, license filter CC0) or from scratch; block out elderly male traits — brow ridge, nasolabial folds, jowls, ear placement, hairline. Back of head stays rough (metal cage hides it).
3. **Sculpt** major front wrinkles; add a wrinkle normal map baked from the photo's shading (luminance → height → normal) for close-ups.
4. **UVs:** select front faces → *UV → Project from View* ([Blender manual](https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping/mapping_types.html)); paint/clone sides from stretched pixels.
5. **Texture paint antag.png** over the front; flatten the baked lighting (delight pass) so UE PBR doesn't double-shade.
6. **Rig:** jaw bone + eye bones (optionally morph targets; the MediaPipe blendshape scores can drive morphs later if he wants the familiar face "speaking").
7. **Export FBX (binary 7.4)** → UE 5.8 import; build the wet material and white eyes there.

- **VRAM:** <2 GB. **License:** Blender GPL (art output is yours) + your own photo + MediaPipe Apache-2.0 = clean chain; no AI weights involved. If DECA is used as a sculpt seed only, FLAME never ships.
- **Effort:** ~6–12 h for a competent Blender user (sculpt dominates); 12–20 h novice.
- **Optional DECA seed instead of MediaPipe:** `git clone https://github.com/YadiraO/DECA`, conda env per README, register at [flame.is.tue.mpg.com](https://flame.is.tue.mpg.com/) to get FLAME files, run the reconstruction demo on antag.png. Higher fidelity shape, real install friction (older stack; WSL2 fallback), FLAME research license = reference only.

## Recommendation — FALLBACK: local Hunyuan3D-2.1 → reprojection (fastest acceptable identity)

**Why fallback:** hours cheaper, fits the 3070 with the right variant, but identity drifts and wrinkles must be painted back via the same projection step.

1. **Install (Windows, repo path):**

```bash
git clone https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1
cd Hunyuan3D-2.1
python -m venv .venv && .venv\Scripts\activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

Follow the README quickstart (Gradio demo / `hy3dgen`+`hy3dpaint` modules; the repo documents a Windows path and ships lighter **lite/turbo** variants — use those on 8 GB). Alternatively run it inside **ComfyUI with kijai's ComfyUI-Hunyuan3DWrapper**, which is the community-standard route for low-VRAM (⚠ 8 GB reports are community, not official — if it OOMs, drop to the cloud variant below).

2. Generate a textured GLB from antag.png (front hallucination is fine — the cage hides the back).
3. **Blender cleanup:** import GLB, retopo/decimate to game density (~15–40k tris), fix the jaw/cheek silhouette to match the photo, re-UV the front.
4. **Reproject antag.png over the front** (same steps 4–6 as primary — this is what rescues identity).
5. FBX → UE 5.8.

- **VRAM:** 8 GB borderline-yes with lite/low-VRAM settings (full pipeline ~12 GB).
- **License:** Hunyuan community license — historically permits commercial use below a 100M MAU clause, which an indie game satisfies. **⚠ VERIFY the current LICENSE text in the repo before shipping.**
- **Effort:** 3–6 h (install 1–2 h, generation minutes, cleanup+reprojection 2–3 h).
- **Cloud emergency variant (if local install fights back):** Tripo3D (or Rodin) web upload → GLB in minutes → same Blender reprojection step. 1–3 h total. Check that day's quota/ToS/privacy terms (Findings 10–14) before relying on it.

## Contradictions

- **TRELLIS on 8 GB:** community reports split (some run low-res fine, some OOM). Unresolved; treat as unverified and not worth the install friction given Hunyuan exists.
- **Cloud free-tier commercial rights:** marketing pages and ToS pages have historically disagreed with each other over time; nothing recollection-based should settle this — verify the day you decide.
- No contradiction found that affects the primary recommendation.

## Missing evidence

- This run had no live fetch, so all cloud quotas, current cloud/weights license texts (TRELLIS, Hunyuan, SF3D, Unique3D, TripoSR weights), and 2026 repo states are unverified here — the ⚠ VERIFY flags mark every such item.
- No published benchmark measures identity preservation for elderly faces across these tools; the identity argument is expert interpretation, not measured data.
- DECA's current Windows install health on modern Python/Torch is unknown without a live check.
- Whether Luma Genie still exists as a product.

## Sources

- Kept (primary):
  - [Meshroom (GitHub)](https://github.com/alicevision/meshroom) — confirms multi-view-only pipeline.
  - [TripoSR (GitHub)](https://github.com/VAST-AI-Research/TripoSR) — VRAM/speed claims, MIT code.
  - [TRELLIS (GitHub)](https://github.com/microsoft/TRELLIS) + [project page](https://microsoft.github.io/TRELLIS/) — outputs, GPU expectations, license split.
  - [Hunyuan3D-2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) / [Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) — Windows path, lite/turbo variants, license.
  - [Stable Fast 3D (GitHub)](https://github.com/Stability-AI/stable-fast-3d) — speed/UV output, Stability community license.
  - [Unique3D](https://github.com/AiuniAI/unique3d), [Wonder3D](https://github.com/xdsc005/Wonder3D), [CRM](https://github.com/thu-ml/CRM), [LGM](https://github.com/3DTopia/LGM) — capability/VRAM baselines.
  - [DECA (GitHub)](https://github.com/YadiraO/DECA), [EMOCA (GitHub)](https://github.com/radekd91/emoca), [FLAME](https://flame.is.tue.mpg.com/) — parametric fit + the FLAME research-license trap.
  - [MediaPipe Face Landmarker](https://developers.google.com/mediapipe/solutions/vision/face_landmarker) — 478 landmarks, blendshapes, Apache-2.0.
  - [Blender UV Project from View (manual)](https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping/mapping_types.html) — the projection technique.
  - [Meshy](https://www.meshy.ai/), [Tripo3D](https://www.tripo3d.ai/), [Rodin/Hyper3D](https://hyper3d.ai/), [Luma Genie](https://lumalabs.ai/genie) — cloud tier starting points (verify current terms).
- Rejected/deprioritized: "Best AI 3D generators 2025" listicles — secondhand SEO re-writes of the sources above; Luma Genie page — product likely stale after the video pivot; RealityCapture details beyond "free + multi-view" — immaterial to a single-image task.

## Next steps

1. 15-minute verification pass before committing: open the LICENSE files in the TRELLIS/Hunyuan3D-2.1/TripoSR/SF3D repos and the current pricing/ToS pages of Tripo3D/Meshy/Rodin — resolves every ⚠ in this brief.
2. One-evening prototype of the primary path: MediaPipe points → base-head scale → 30-minute rough sculpt → projection test render. Recognition check is instant and costs nothing.
3. Prototype the wet-look material in UE 5.8 early with any placeholder head — it dominates the horror read more than mesh fidelity does.

## Supervisor coordination

No blocking decision required; research completed and disclosed its live-fetch limitation above.
