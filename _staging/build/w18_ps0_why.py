"""W18 JOB 3 step 6: why is my static analysis wrong?

The engine says pawn_fits=0 at PlayerStart_0 (reproduced fresh, log line 6458 of
w18_ps0_night.log). My static analysis says nothing blocks it: find_actors with
the capsule's AABB returns only AAA_Treeline_05, and the capsule centre lands
218 cm BELOW that mesh's own local bounds.

Both cannot be true, so one of my two instruments is wrong. Candidates:

  H1 find_actors' `bounds` is NOT an AABB-overlap test against the actor's own
     world bounds -- it may be testing a COLLIDING-ONLY box (get_actor_bounds'
     bCollideOnly variant), or it may be a shape query, or it may return actors
     whose collision EXTENT reaches the box even when the visual mesh does not.
  H2 the blocker is not reachable by find_actors at all -- e.g. it is a Landscape,
     a spline mesh, a per-instance actor, or something the AABB query skips.
  H3 the capsule is not where I think. Read the pawn CDO's real radius/half-height
     instead of assuming 34/82: CanPawnFitAt reads them off the CDO
     (GrandpaNightGameMode.cpp:394-401) and the brief's "164 cm capsule" is the
     HEIGHT, not the half-height. A half-height of 82 gives a 164 cm capsule; but
     if the CDO says something else the query box is wrong at the z ends.
  H4 the overlap is with something that is WorldStatic but has NO static mesh
     component at all (a brush, a spline, an instanced actor), and find_actors'
     channel filter did not return it because it has no bounds to test.

The cheapest discriminator: read the actual pawn CDO capsule via a component on
the live PIE pawn, and query a GENEROUS box around the marker with every channel
the engine queries (WorldStatic) plus no filter, and record the FULL actor
census near the marker rather than only find_actors hits.

This pass: stop PIE, then measure the pawn CDO capsule radius/half-height from
the Blueprint's class defaults on disk (via the C++ default, which is the source
of truth the engine actually uses).
"""
import sys, json, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---- H3: the real capsule dimensions, from the source the engine reads ----
src = open(r"E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp",
           encoding="utf-8", errors="replace").read()
i = src.find("CanPawnFitAt")
blk = src[max(0, i - 4000):i + 2000]
for mm in re.finditer(r"(Radius|HalfHeight|CapsuleRadius|CapsuleHalfHeight|GetDefault|CDO|InitCapsuleSize)[^\n]*", blk):
    print("  GameMode:", mm.group(0).strip()[:150])

print()
ch = open(r"E:\GNight\Source\GrandpaNight\Character\GNCharacter.cpp",
          encoding="utf-8", errors="replace").read()
for mm in re.finditer(r"InitCapsuleSize\([^)]*\)", ch):
    print("  GNCharacter:", mm.group(0))

hdr = open(r"E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp",
           encoding="utf-8", errors="replace").read()
# print the whole CanPawnFitAt function
start = hdr.find("bool AGrandpaNightGameMode::CanPawnFitAt")
if start < 0:
    start = hdr.find("CanPawnFitAt(const")
end = hdr.find("\n}\n", start)
print("\n--- CanPawnFitAt, verbatim ---")
print(hdr[start:end + 2])