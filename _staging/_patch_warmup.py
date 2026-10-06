import re

P = r'E:\GNight\_staging\capture_subtitles.py'
src = open(P, encoding='utf-8').read()

# 1. A subtitle lasts ~0.87 s. Auto-exposure cannot settle inside that window, so every frame
#    taken during the opening cutscene carries the PREVIOUS adaptation state and reads black.
#    The cure is not a longer burst inside the window - it is to hunt LATER, when exposure has
#    already converged. The chase beats fire voice lines at clock-1.00h and clock-3.00h.
src = src.replace(
    'GRACE_TICKS = 30          # ticks before we start PIE ourselves',
    'GRACE_TICKS = 30          # ticks before we start PIE ourselves\n'
    'WARMUP_TICKS = 2400      # ~40 s of pumping BEFORE hunting: exposure must converge first')

# 2. Do the warmup between the world appearing and the hunt beginning.
src = src.replace(
    '''        _s["phase"] = "hunt"
        _s["t0"] = time.time()
        out("  PIE world present")
        return''',
    '''        _s["phase"] = "warmup"
        _s["t0"] = time.time()
        _s["warm"] = 0
        out("  PIE world present; warming %d ticks for exposure" % WARMUP_TICKS)
        return

    if ph == "warmup":
        if pie_world() is None:
            _s["phase"] = "finish"
            _s["note"] = "PIE world vanished during warmup"
            return
        _s["warm"] += 1
        if _s["warm"] % 600 == 0:
            out("  warmup %d/%d ticks" % (_s["warm"], WARMUP_TICKS))
        if _s["warm"] < WARMUP_TICKS:
            return
        out("  warmup done, hunting")
        _s["phase"] = "hunt"
        _s["t0"] = time.time()
        return''')

# 3. One shot per BURST_EVERY ticks, settle RESET each time. The previous code never reset
#    _s["settle"], so 21 shots fired inside one second and no settling happened at all.
src = src.replace(
    '''        _s["shot"] += 1
        _s["after"] = time.time() - 1.0''',
    '''        _s["shot"] += 1
        _s["settle"] = 0          # RESET, or every subsequent shot fires on the next tick
        _s["after"] = time.time() - 1.0''')
src = src.replace(
    '''            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "%s_b%d" % (TAG, _s["shot"]))
            _s["settle"] = 0''',
    '''            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "%s_b%d" % (TAG, _s["shot"]))''')

# 4. A burst far longer than the subtitle window is pointless; the subtitle is the gate.
src = src.replace('BURST = 5            # frames in the burst',
                  'BURST = 4            # frames in the burst')
src = src.replace('BURST_EVERY = 2      # ticks between frames - a subtitle line can be only ~0.87 s long',
                  'BURST_EVERY = 4      # ticks between frames, with _s["settle"] reset each shot')

# 5. A real total-run budget, since warmup now eats into it.
src = src.replace('TIMEOUT_S = 200.0', 'TIMEOUT_S = 900.0')

open(P, 'w', encoding='utf-8').write(src)

# ASSERT EVERY EDIT LANDED. A no-op replace writes the original back and raises nothing, which
# has already cost more time in this project than any single real bug.
for probe in ('WARMUP_TICKS = 2400', 'if ph == "warmup":',
              '_s["settle"] = 0          # RESET', 'TIMEOUT_S = 900.0', 'BURST = 4'):
    print('  %-34s landed=%s' % (probe.split('=')[0].strip(),
                                probe in open(P, encoding='utf-8').read()))