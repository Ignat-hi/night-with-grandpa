import io

SRC = r"E:\GNight\_staging\w76_nav_rebuild.py"
TAIL = r"E:\GNight\_staging\w76_nav_rebuild_tail.py"

src = io.open(SRC, encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
tail = io.open(TAIL, encoding="utf-8", newline="").read().replace("\r\n", "\n").rstrip("\n").split("\n")

assert src[119].startswith("    # ---- 4. wait on the INSTRUMENT"), repr(src[119])
assert src[186].strip() == 'L("post-tick poller registered")', repr(src[186])

new = src[:119] + tail + src[187:]
io.open(SRC, "w", encoding="utf-8", newline="").write("\n".join(new))
print("spliced: %d -> %d lines" % (len(src), len(new)))
