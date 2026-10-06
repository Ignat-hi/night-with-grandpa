import io, os
src = r"E:\GNight\Research\cutscene_endpoint_2026-10-01.md"
L = io.open(src, encoding="utf-8").read().split("\n")

def block(a, b):
    """1-indexed fence lines: content strictly between them."""
    return "\n".join(L[a:b-1])

out = r"E:\GNight\_staging\cutscene_patch"
os.makedirs(out, exist_ok=True)

# 5.2 header: fence at 401 .. 656  -> content 402..655 (1-indexed) = idx 401..654
h = block(401, 656)
# 5.3 cpp:   fence at 662 .. 1399 -> content 663..1398
c = block(662, 1399)
# 5.5 tests: fence at 1523 .. 2009 -> content 1524..2008
t = block(1523, 2009)

for name, txt, expect in (("GNCutsceneEndpoint.h", h, 250), ("GNCutsceneEndpoint.cpp", c, 730), ("GNCutsceneEndpointTests.cpp", t, 480)):
    p = os.path.join(out, name)
    io.open(p, "w", encoding="utf-8", newline="\r\n").write(txt + "\n")
    n = txt.count("\n") + 1
    print("  %-32s %5d lines  (expected ~%d)" % (name, n, expect))