import io

p = "_staging/w22_sweep.ps1"
s = io.open(p, encoding="utf-8").read()
n = s.count("W7CAM")
# the escaped regex form `\[W7CAM\] armed\.` is what actually gates the run
s = s.replace("W7CAM", "W22CAM")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("replaced", n, "occurrences of W7CAM -> W22CAM")
