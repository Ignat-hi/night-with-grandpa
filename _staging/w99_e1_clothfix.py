"""w99 E1: repair CA_GN_Cloak's solver constraints in place, twice, with disk hashes.

WHY 7.2 AND NOT 60. RepairClothSimConstraints verifies the authored hem distance
against the asset's RESOLVED MaxDistance at its heaviest weight with a 1.0 cm
tolerance (GNClothCollectionAuthor.cpp:476-484). The CURRENT v4 asset resolves
7.2 cm on range [0.00, 12.00] (measured by the w99w4b suite log line
"lod 0: ... hem_max_distance=7.2cm"), so the C++ default of 60 would refuse with
"the property range and the map have drifted apart". The call passes the measured
value; the range itself is preserved because RepairClothSimConstraints leaves
MaxDistanceLow/High at their -1 "keep the asset's range" default (:725-726).

Two consecutive calls in one process, with the on-disk .uasset sha256 and size
read after each save, so idempotence is measured on bytes rather than asserted.
"""
import hashlib
import io
import os
import sys
import time

import unreal

# write_through is LOAD-BEARING for the wrapper's poll: without it these prints sit in an
# 8 KB block buffer until process exit, and the first attempt's kill therefore never saw
# even `[w99e1] START` in the -abslog. The logic below is unchanged.
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace",
                             write_through=True)

ASSET = "/Game/GN_Character/CA_GN_Cloak"
HEM_CM = 7.2
DISK = r"E:\GNight\Content\GN_Character\CA_GN_Cloak.uasset"


def disk_state(tag):
    """Read the saved package's size + sha256, retrying briefly for the writer."""
    for attempt in range(20):
        try:
            st = os.stat(DISK)
            h = hashlib.sha256()
            with open(DISK, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            print("[w99e1] DISK %-7s size=%d sha256=%s" % (tag, st.st_size, h.hexdigest()))
            return st.st_size, h.hexdigest()
        except OSError as exc:
            print("[w99e1] DISK %-7s read attempt %d failed: %s" % (tag, attempt, exc))
            time.sleep(1.0)
    print("[w99e1] DISK %-7s UNREADABLE" % tag)
    return None, None


def run_once(tag):
    fn = getattr(unreal.GNClothAuthorLibrary, "repair_cloth_sim_constraints", None)
    if fn is None:
        print("[w99e1] FATAL: repair_cloth_sim_constraints is not exposed")
        return None
    try:
        raw = fn(ASSET, HEM_CM)
        print("[w99e1] RAW %s type=%s" % (tag, type(raw).__name__))
        print("[w99e1] RAW %s %.4000r" % (tag, raw))
        return raw
    except Exception as exc:  # noqa: BLE001 -- the raw exception text is the receipt
        print("[w99e1] EXC %s %s: %s" % (tag, type(exc).__name__, str(exc)[:1500]))
        return None


print("[w99e1] START asset=%s hem_cm=%.1f" % (ASSET, HEM_CM))
before = disk_state("before")
res1 = run_once("run1")
after1 = disk_state("after1")
res2 = run_once("run2")
after2 = disk_state("after2")

passed1 = bool(getattr(res1, "b_passed", getattr(res1, "bPassed", False)))
passed2 = bool(getattr(res2, "b_passed", getattr(res2, "bPassed", False)))
print("[w99e1] SUMMARY before=%s after1=%s after2=%s pass1=%s pass2=%s"
      % (before, after1, after2, passed1, passed2))
print("[w99e1] IDEMPOTENT_BYTES=%s"
      % (after1 is not None and after1 == after2 and after1[0] is not None))
print("[w99e1] DONE")
