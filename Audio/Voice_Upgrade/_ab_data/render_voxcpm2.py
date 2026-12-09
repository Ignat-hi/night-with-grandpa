# -*- coding: utf-8 -*-
"""Render voice lines with VoxCPM2 (openbmb/VoxCPM2, Apache-2.0), cloning from
the SAME Silero reference clips the shipped XTTS-v2 pack used, so the two
packs are voice-identity comparable.

Writes to E:\\GNight\\Audio\\Voice_Upgrade\\<label>\\  (never touches Audio\\Voice).
"""
import sys, os, re, json, time, argparse, traceback
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import torch
import soundfile as sf

SR = 48000
BAK = r"E:\GNight\Audio\Archive\silero_backup"
MODEL = r"E:\GNight\.tools\tts\models\VoxCPM2"

# texts: identical to gen_xtts.py LINES
LINES = {
    "grandpa_01": ("Тс-с-с...", "Shhh..."),
    "grandpa_02": ("Игнаточка...", "Little Ignat..."),
    "grandpa_03": ("Иди сюда, милый. Не бойся.", "Come here, darling. Don't be afraid."),
    "grandpa_04": ("Я всегда проверяю карусели. Всегда.", "I always check the carousel. Always."),
    "grandpa_05": ("Дождь... мой дождь.", "The rain... my rain."),
    "grandpa_06": ("Сапоги промокли. Давно промокли.", "My boots are soaked. Been soaked for years."),
    "grandpa_07": ("В цеху темно. Как тогда.", "It's dark in the workshop. Like back then."),
    "grandpa_08": ("Шесть утра? Не дождёшься.", "Six a.m.? You won't live to see it."),
    "grandma_01": ("Игнаточка, солнышко. Я на смене, вернусь утром.",
                   "Ignat, sweetheart. I'm on my night shift, back in the morning."),
    "grandma_02": ("Не сиди у окна, пожалуйста.", "Don't sit by the window, please."),
    "grandma_03": ("Фонарик деда в шкафу. Если что.", "Your grandpa's flashlight is in the closet. Just in case."),
    "grandma_04": ("Целую. Спи, родной.", "Kisses. Sleep tight, dear."),
    "ignat_01": ("Дедушка?.. Это ты?", "Grandpa?.. Is that you?"),
    "ignat_02": ("Только не шуми... он идёт на звук.", "Don't make noise... he hunts by sound."),
    "ignat_03": ("До шести утра... всего шесть часов.", "Six more hours... just six hours till dawn."),
    "ignat_04": ("Фонарик... только не светить в упор.", "The flashlight... just never point it at his face."),
    "ignat_05": ("Я слышу его сапоги. Они шлёпают по воде.", "I can hear his boots. Splashing through the water."),
    "ignat_06": ("Карусель крутится... сама по себе.", "The carousel is turning... all by itself."),
    "ignat_07": ("Дождь маскирует мои шаги.", "The rain hides my footsteps."),
    "ignat_08": ("Он остановился. Он слушает.", "He stopped. He's listening."),
    "ignat_09": ("Бабушка, возьми трубку... возьми же трубку...", "Grandma, pick up... please pick up..."),
    "ignat_10": ("Запах кожи. Он работал здесь. Полвека.", "Leather. He worked here. Half a century."),
}
# same REF map as gen_xtts.py
REF = {
    ("grandpa", "ru"): "grandpa_04_ru.wav", ("grandpa", "en"): "grandpa_04_en.wav",
    ("ignat", "ru"): "ignat_05_ru.wav", ("ignat", "en"): "ignat_05_en.wav",
    ("grandma", "ru"): "grandma_01_ru.wav", ("grandma", "en"): "grandma_01_en.wav",
}


def trim_edges(w, thr=0.02, margin=0.06, sr=SR):
    idx = np.where(np.abs(w) > thr)[0]
    if idx.size == 0:
        return w
    a = max(0, idx[0] - int(sr * margin))
    b = min(len(w), idx[-1] + int(sr * margin))
    return w[a:b]


def finish(w, sr=SR):
    """Match the shipped pack's finishing: 15 ms fades, >=1.05 s, peak 0.85."""
    n = int(sr * 0.015)
    if w.size > 3 * n:
        ramp = np.linspace(0.0, 1.0, n, dtype=np.float64)
        w = w.copy()
        w[:n] *= ramp
        w[-n:] *= ramp[::-1]
    if w.size < int(sr * 1.05):
        w = np.concatenate([w, np.zeros(int(sr * 1.05) - w.size)])
    return w / (np.abs(w).max() + 1e-9) * 0.85


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="voxcpm2")
    ap.add_argument("--lines", default="", help="comma list of line keys; empty = all")
    ap.add_argument("--mode", default="reference", choices=["reference", "continuation"])
    ap.add_argument("--cfg", type=float, default=2.0)
    ap.add_argument("--timesteps", type=int, default=10)
    a = ap.parse_args()

    out = rf"E:\GNight\Audio\Voice_Upgrade\{a.label}"
    os.makedirs(out, exist_ok=True)

    keys = a.lines.split(",") if a.lines else list(LINES)
    keys = [k for k in keys if k]

    from voxcpm import VoxCPM
    t0 = time.time()
    print(f"loading VoxCPM2 from {MODEL} ...", flush=True)
    m = VoxCPM(voxcpm_model_path=MODEL, enable_denoiser=False, optimize=False,
               device="cuda:0")
    load_s = time.time() - t0
    print(f"loaded in {load_s:.1f}s | VRAM alloc {torch.cuda.memory_allocated()/2**30:.2f} GiB "
          f"| reserved {torch.cuda.memory_reserved()/2**30:.2f} GiB", flush=True)

    log, fails = {}, []
    for k in keys:
        ch = k.rsplit("_", 1)[0]
        for lang in ("ru", "en"):
            text = LINES[k][0 if lang == "ru" else 1]
            ref = os.path.join(BAK, REF[(ch, lang)])
            name = f"{k}_{lang}.wav"
            dst = os.path.join(out, name)
            if os.path.exists(dst):
                print(f"skip {name} (exists)", flush=True)
                continue
            torch.cuda.reset_peak_memory_stats()
            t1 = time.time()
            try:
                if a.mode == "continuation":
                    wav = m.generate(text=text, prompt_wav_path=ref,
                                     prompt_text=LINES[k][0 if lang == "ru" else 1],
                                     cfg_value=a.cfg, inference_timesteps=a.timesteps,
                                     normalize=False)
                else:
                    wav = m.generate(text=text, reference_wav_path=ref,
                                     cfg_value=a.cfg, inference_timesteps=a.timesteps,
                                     normalize=False)
                wav = np.asarray(wav, dtype=np.float64).reshape(-1)
                raw_sr = 48000  # VoxCPM2 is 48 kHz native
                w = finish(trim_edges(wav, sr=raw_sr))
                sf.write(dst, w, SR, subtype="PCM_16")
                dt = time.time() - t1
                peak = torch.cuda.max_memory_allocated() / 2**30
                log[name] = {"dur": round(len(w) / SR, 3), "gen_s": round(dt, 2),
                             "rtf": round(dt / (len(w) / SR), 3),
                             "vram_peak_gib": round(peak, 2), "mode": a.mode}
                print(f"OK  {name:18s} {len(w)/SR:5.2f}s  gen {dt:5.1f}s  "
                      f"RTF {dt/(len(w)/SR):.2f}  VRAMpk {peak:.2f} GiB", flush=True)
            except Exception as e:
                traceback.print_exc()
                fails.append(name)
                print(f"FAIL {name}: {type(e).__name__}: {e}", flush=True)
            finally:
                torch.cuda.empty_cache()

    json.dump(log, open(os.path.join(out, "_render_log.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    tot = sum(v["gen_s"] for v in log.values())
    print(f"\n=== {len(log)} rendered, {len(fails)} failed, total gen {tot:.0f}s ===")
    if fails:
        print("FAILED:", fails)


if __name__ == "__main__":
    main()
