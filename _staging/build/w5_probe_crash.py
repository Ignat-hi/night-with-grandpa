"""w5_probe_crash.py -- what keys does breath_modulation() actually return, and which one does
run() ask for?

The 2026-10-05 07:40 run died at emissive_headroom_gate_v43.py:2963 with

    KeyError: 'sigma_floor_luma'

after criterion 5 had already reported its verdict. So the crash is in the RECEIPT-BUILDING step
that follows the verdict, not in the verdict itself -- which matters, because it means the run's
answer to the question exists and only its transcription into JSON failed. That is a different
defect from the one the gate was chasing, and it is the one that produced NO receipt at all.

This compares the keys `breath_modulation` builds against the keys `run()` reads, offline, so the
mismatch is named rather than inferred from a traceback.
"""
import io
import re

P = r"E:\GNight\_staging\build\emissive_headroom_gate_v43.py"

src = io.open(P, encoding="utf-8", errors="replace").read()
lines = src.splitlines()


def keys_in_dict_literal(text):
    """Keys of the dict literals inside one function body, best effort."""
    out = set()
    for m in re.finditer(r'"([A-Za-z_][A-Za-z_0-9]*)"\s*:', text):
        out.add(m.group(1))
    return out


# --- the producer -------------------------------------------------------
i = src.index("def breath_modulation")
j = src.index("\ndef ", i + 10)
producer_body = src[i:j]
producer = keys_in_dict_literal(producer_body)

# --- the consumer at :2963 ---------------------------------------------
k = src.index('"sigma_floor_luma": mod["sigma_floor_luma"]')
ctx_start = src.rfind("\n", 0, src.rfind("\n", 0, k))
consumer_ctx = src[max(0, k - 3000):k + 3000]
consumed = set(re.findall(r'mod\["([A-Za-z_][A-Za-z_0-9]*)"\]', consumer_ctx))
consumed |= set(re.findall(r'breath_modulation"\]\["([A-Za-z_][A-Za-z_0-9]*)"\]', consumer_ctx))

print("=" * 74)
print("breath_modulation()  : defines %d dict keys" % len(producer))
print("run() around :2963   : reads   %d keys off that dict" % len(consumed))
print("=" * 74)

missing = sorted(k2 for k2 in consumed if k2 not in producer)
print()
print("READ BUT NEVER DEFINED  (each is a guaranteed KeyError at runtime):")
for k2 in missing:
    print("   !! %s" % k2)
if not missing:
    print("   none -- so the crash is a keys() scope issue, not a missing literal")

print()
print("DEFINED BUT NEVER READ by run():")
for k2 in sorted(producer - consumed):
    print("      %s" % k2)
