import re
p = r"E:\GNight\Audio\REAPER\_a8\A8_SFX_B2_MONO_24b_1ch.rpp"
t = open(p, encoding="utf-8", errors="surrogateescape").read()
for k in ("RENDER_RANGE","RENDER_TAILFLAG","RENDER_TAILMS","RENDER_FMT","RENDER_1X","RENDER_SRATE","RENDER_SETTINGS","RENDER_BOUNDSFLAG","RENDER_CHANNELS"):
    for m in re.finditer(r'(?m)^\s*'+k+r'.*$', t):
        print(repr(m.group(0)))
