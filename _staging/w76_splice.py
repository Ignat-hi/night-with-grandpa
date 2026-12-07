import io, sys

SRC = r"E:\GNight\Source\GrandpaNight\Tests\GameplayParkTests.cpp"
BLK = r"E:\GNight\_staging\w76_block.txt"

with io.open(SRC, "r", encoding="utf-8-sig", newline="") as f:
    text = f.read()
# normalise to LF for slicing, remember the original line ending
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.replace("\r\n", "\n").split("\n")

# 1-based anchors, verified by content before any write
def at(n):
    return lines[n - 1]

assert at(1884).startswith("\t// "), "line 1884 unexpected: %r" % at(1884)
assert "THIS TEST CORRECTS THE FILE" in at(1884), at(1884)
assert at(1901).strip().startswith("static constexpr float DesignSpawnX = 2100.0f"), at(1901)
assert at(1922).strip() == "DesignSpawnY < 0.0f);", at(1922)
assert at(1923).strip() == "", repr(at(1923))
assert "the ACCIDENT spawn is outside the ring" in at(1924), at(1924)

with io.open(BLK, "r", encoding="utf-8", newline="") as f:
    block = f.read().replace("\r\n", "\n").rstrip("\n").split("\n")

new = lines[:1883] + block + lines[1922:]
out = nl.join(new)
with io.open(SRC, "w", encoding="utf-8-sig", newline="") as f:
    f.write(out)

print("lines before=%d after=%d  (replaced 1884..1922 = %d lines with %d)"
      % (len(lines), len(new), 1922 - 1884 + 1, len(block)))
