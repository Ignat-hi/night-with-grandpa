"""Fix the doubled backslash-s that my own placeholder produced."""
import io

BS = chr(92)
PATH = "AGENTS.md"

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

bad = "Binaries" + BS + "sWin64" + BS + "sGrandpaNight"
good = "Binaries" + BS + "Win64" + BS + "GrandpaNight"
assert text.count(bad) == 1, "expected one bad token, found %d" % text.count(bad)
text = text.replace(bad, good)

with io.open(PATH, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(text)
print("fixed: " + good)
print("remaining '\\s' tokens: %d" % text.count(BS + "s"))
