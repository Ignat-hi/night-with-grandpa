# -*- coding: utf-8 -*-
"""Render the same voice lines with Chatterbox (ResembleAI/chatterbox, MIT),
cloning from the SAME Silero reference clips as the shipped XTTS-v2 pack, so
all three packs are directly voice-comparable.

Output: E:\\GNight\\Audio\\Voice_Upgrade\\<label>\\
"""
import sys, os, json, time, argparse, traceback
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import torch
import soundfile as sf
import librosa

SR = 48000
BAK = r"E:\GNight\Audio\Voice\Voice_refs_silero"   # not used; real path below
BAK = r"E:\GNight\Audio\Archive\silero_backup"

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
REF = {
    ("grandpa", "ru"): "grandpa_04_ru.wav", ("grandpa", "en"): "grandpa_04_en.wav",
    ("ignat", "ru"): "ignat_05_ru.wav", ("ignat", "en"): "ignat_05_en.wav",
    ("grandma", "ru"): "grandma_01_ru.wav", ("grandma", "en"): "grandma_01_en.wav",
}
EXAG = {"grandpa": 0.35, "ignat": 0.5, "grandma": 0.4}


def trim_edges(w, thr=0.02, margin=0.06, sr=SR):
    idx = np.where(np.abs(w) > thr)[0]
    if idx.size == 0:
        return w
    return w[max(0, idx[0] - int(sr * margin)):min(len(w), idx[-1] + int(sr * margin))]


def finish(w, sr=SR):
    n = int(sr * 0.015)
    if w.size > 3 * n:
        ramp = np.linspace(0.0, 1.0, n, dtype=np.float64)
        w = w.copy(); w[:n] *= ramp; w[-n:] *= ramp[::-1]
    if w.size < int(sr * 1.05):
        w = np.concatenate([w, np.zeros(int(sr * 1.05) - w.size)])
    return w / (np.abs(w).max() + 1e-9) * 0.85


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="chatterbox")
    ap.add_argument("--lines", default="")
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    out = rf"E:\GNight\Audio\Voice_Upgrade\{a.label}"
    os.makedirs(out, exist_ok=True)
    keys = a.lines.split(",") if a.lines else list(LINES)

    from chatterbox import ChatterboxMultilingualTTS
    t0 = time.time()
    print("loading ChatterboxMultilingualTTS ...", flush=True)
    # Multilingual variant is required: the base ChatterboxTTS has no language_id
    # and cannot speak Russian.
    m = ChatterboxMultilingualTTS.from_pretrained(device=a.device)
    src_sr = getattr(m, "sr", 24000)
    print(f"loaded in {time.time()-t0:.1f}s | model sr={src_sr} | "
          f"VRAM {torch.cuda.memory_allocated()/2**30:.2f} GiB", flush=True)

    log, fails = {}, []
    for k in keys:
        ch = k.rsplit("_", 1)[0]
        for lang in ("ru", "en"):
            text = LINES[k][0 if lang == "ru" else 1]
            ref = os.path.join(BAK, REF[(ch, lang)])
            name = f"{k}_{lang}.wav"
            dst = os.path.join(out, name)
            if os.path.exists(dst):
                print(f"skip {name}", flush=True); continue
            torch.cuda.reset_peak_memory_stats()
            t1 = time.time()
            try:
                wav = m.generate(text, audio_prompt_path=ref, language_id=lang,
                                 exaggeration=EXAG[ch])
                w = np.asarray(wav, dtype=np.float64).reshape(-1)
                w = librosa.resample(w, orig_sr=src_sr, target_sr=SR)  # 24k -> 48k
                w = finish(trim_edges(w))
                sf.write(dst, w, SR, subtype="PCM_16")
                dt = time.time() - t1
                peak = torch.cuda.max_memory_allocated() / 2**30
                log[name] = {"dur": round(len(w)/SR, 3), "gen_s": round(dt, 2),
                             "rtf": round(dt/(len(w)/SR), 3), "vram_peak_gib": round(peak, 2),
                             "resampled": f"{src_sr}->{SR}"}
                print(f"OK  {name:18s} {len(w)/SR:5.2f}s gen {dt:5.1f}s "
                      f"RTF {dt/(len(w)/SR):.2f} VRAMpk {peak:.2f} GiB", flush=True)
            except Exception as e:
                traceback.print_exc(); fails.append(name)
                print(f"FAIL {name}: {type(e).__name__}: {e}", flush=True)
            finally:
                torch.cuda.empty_cache()

    json.dump(log, open(os.path.join(out, "_render_log.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n=== {len(log)} rendered, {len(fails)} failed, "
          f"total gen {sum(v['gen_s'] for v in log.values()):.0f}s ===")
    if fails:
        print("FAILED:", fails)


if __name__ == "__main__":
    main()
