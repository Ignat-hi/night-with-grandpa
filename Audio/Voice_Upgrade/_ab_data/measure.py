# -*- coding: utf-8 -*-
"""Measure TTS renders: format, level, DC, clipping, silence, WER + difflib sim.

The difflib metric is deliberately identical to the shipped baseline
(E:\\GNight\\.tts\\asr_audit.py) so VoxCPM/Kokoro numbers are comparable with
Audio\\Archive\\legacy_voice_audits\\_asr_audit.json. True Levenshtein WER is added on top because
SequenceMatcher inflates similarity for short strings.

Usage:
  python measure.py <label> <dir1> [dir2 ...]      # measure whole dirs
  python measure.py --audit <label> <dir>           # reuse cached ASR
"""
import sys, os, re, json, glob, argparse, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf

SR_REQ = 48000
PUNCT = re.compile(r"[.,!?;:()\[\]\"'…—\-«»]+")

# ground truth, identical to gen_xtts.py LINES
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


def norm(t, lang):
    t = unicodedata.normalize("NFC", t or "").lower()
    t = PUNCT.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if lang == "ru":
        t = t.replace("ё", "е")
    return t


def levenshtein(a, b):
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def wer(ref, hyp):
    r, h = ref.split(), hyp.split()
    if not r:
        return 0.0 if not h else 1.0
    return levenshtein(r, h) / len(r)


def analyse(path):
    x, sr = sf.read(path, always_2d=False, dtype="float64")
    ch = 1 if x.ndim == 1 else x.shape[1]
    m = x if x.ndim == 1 else x.mean(axis=1)
    info = sf.info(path)
    n = len(m)
    dur = n / sr
    peak = float(np.max(np.abs(m))) if n else 0.0
    rms = float(np.sqrt(np.mean(m ** 2))) if n else 0.0
    dc = float(np.mean(m)) if n else 0.0
    # clipping: at or within 1 LSB of digital full scale for 16-bit
    clip = int(np.sum(np.abs(m) >= 0.9990)) if n else 0
    # silence threshold -50 dBFS
    thr = 10 ** (-50 / 20.0)
    loud = np.abs(m) > thr
    if n and loud.any():
        idx = np.where(loud)[0]
        lead, trail = idx[0] / sr, (n - 1 - idx[-1]) / sr
        interior = (n - len(idx)) / sr - lead - trail
    else:
        lead = trail = dur
        interior = 0.0
    # longest interior silent run (for breath/trailing-artifact detection)
    maxsil = 0.0
    if n:
        gaps = np.diff(np.where(~loud)[0]) - 1 if (~loud).sum() > 1 else np.array([], dtype=int)
        if gaps.size:
            maxsil = float(gaps.max() + 1) / sr
    return {
        "sr": sr, "ch": ch, "subtype": info.subtype, "dur": round(dur, 3),
        "peak_dbfs": round(20 * np.log10(peak) if peak > 0 else -999, 2),
        "rms_dbfs": round(20 * np.log10(rms) if rms > 0 else -999, 2),
        "dc_offset": round(dc, 6),
        "clipped": clip, "clip_pct": round(100.0 * clip / n, 5) if n else 0.0,
        "lead_sil_s": round(lead, 3), "trail_sil_s": round(trail, 3),
        "interior_sil_s": round(max(0.0, interior), 3), "max_sil_run_s": round(maxsil, 3),
        "ok_48k_mono_16": bool(sr == SR_REQ and ch == 1 and info.subtype == "PCM_16"),
    }


def load_asr(cache_path):
    with open(cache_path, encoding="utf-8") as f:
        return json.load(f)


def build_asr():
    from faster_whisper import WhisperModel
    # float32 on CPU: UE5 is holding ~3 GB of the 8 GB VRAM, and CPU keeps
    # the ASR bit-exact-comparable with the transformers fp16 CUDA baseline
    # while leaving the GPU free for the TTS model under test.
    print("loading faster-whisper small (cpu float32)...", file=sys.stderr)
    return WhisperModel("small", device="cpu", compute_type="float32")


def run(label, dirs, cache_path, force_asr=False):
    cache = load_asr(cache_path) if os.path.exists(cache_path) else {}
    asr = None
    rows = {}
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
            base = os.path.splitext(os.path.basename(p))[0]
            m = re.match(r"^([a-z]+)_(\d+)_([a-z]{2})$", base)
            if not m:
                continue
            key, lang = f"{m.group(1)}_{m.group(2)}", m.group(3)
            if key not in LINES:
                continue
            rec = analyse(p)
            rec["model"] = label
            rec["dir"] = os.path.basename(os.path.normpath(d))
            rec["line"] = base
            rec["lang"] = lang
            ref = LINES[key][0 if lang == "ru" else 1]
            rec["ref"] = ref
            ck = f"{label}|{base}"
            skip = len(norm(ref, lang)) <= 5      # bare interjections: ASR meaningless
            if ck not in cache or force_asr:
                if not skip:
                    if asr is None:
                        asr = build_asr()
                    segs, _ = asr.transcribe(p, language=lang, task="transcribe",
                                             beam_size=5, condition_on_previous_text=False)
                    hyp = " ".join(s.text for s in segs).strip()
                else:
                    hyp = ""
                cache[ck] = {"hyp": hyp, "skip": skip}
            hyp = cache[ck]["hyp"]
            import difflib
            rec["asr"] = hyp
            rec["skip_asr"] = skip
            rec["sim"] = 1.0 if skip else round(
                difflib.SequenceMatcher(None, norm(hyp, lang), norm(ref, lang)).ratio(), 3)
            rec["wer"] = None if skip else round(wer(norm(ref, lang), norm(hyp, lang)), 4)
            rows[base] = rec
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=1)
    return rows


HDR = (f"{'line':14s} {'dur':>6s} {'sr':>6s} {'ch':>2s} {'sub':>7s} "
       f"{'peak':>7s} {'rms':>7s} {'DC':>9s} {'clip%':>7s} {'lead':>5s} "
       f"{'trail':>5s} {'maxsil':>6s} {'sim':>5s} {'wer':>6s}")


def table(rows):
    out = [HDR, "-" * len(HDR)]
    for k in sorted(rows):
        r = rows[k]
        w = "  n/a" if r["wer"] is None else f"{r['wer']*100:5.1f}%"
        out.append(
            f"{k:14s} {r['dur']:6.2f} {r['sr']:6d} {r['ch']:2d} {r['subtype']:>7s} "
            f"{r['peak_dbfs']:7.2f} {r['rms_dbfs']:7.2f} {r['dc_offset']:+9.5f} "
            f"{r['clip_pct']:7.4f} {r['lead_sil_s']:5.2f} {r['trail_sil_s']:5.2f} "
            f"{r['max_sil_run_s']:6.2f} {r['sim']:5.3f} {w}")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--cache", default=r"E:\GNight\.tools\tts\logs\asr_cache.json")
    ap.add_argument("--force-asr", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.cache), exist_ok=True)
    rows = run(a.label, a.dirs, a.cache, a.force_asr)
    print(f"\n===== {a.label}  ({len(rows)} files) =====")
    print(table(rows))
    print("\n-- transcripts --")
    for k in sorted(rows):
        r = rows[k]
        if r["skip_asr"]:
            print(f"  {k:14s} [interjection, ASR skipped]  ref={r['ref']}")
        else:
            print(f"  {k:14s} sim={r['sim']:.3f} wer={r['wer']*100:5.1f}%\n"
                  f"      ref: {r['ref']}\n      hyp: {r['asr']}")
    json.dump(rows, open(os.path.join(os.path.dirname(a.cache), f"meas_{a.label}.json"),
                         "w", encoding="utf-8"), ensure_ascii=False, indent=1)
