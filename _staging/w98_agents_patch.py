import io

p = 'AGENTS.md'
raw = io.open(p, encoding='utf-8', newline='').read()
orig = raw
report = []


def sub(old, new, label):
    global raw
    n = raw.count(old)
    report.append('%s: %d occurrence(s)' % (label, n))
    if n != 1:
        return
    raw = raw.replace(old, new, 1)


# --- the Tests row ------------------------------------------------------------------
sub('**259 / 258 / 1 under `-nullrhi`',
    '**262 / 261 / 1 under `-nullrhi`',
    'tests-count')

sub("Re-counted 2026-11-05 after the w93 chase fix from the run's own",
    "Re-counted 2026-11-08 after the w98 cloth and mesh-scale fixes from the run's own",
    'tests-date')

sub('so the run was not abandoned part-way). The **+3** against the previous row is '
    '`ChaseLureReachesItsOwnGates`, `ContactMustBeEstablishedBeforeItCanBeLost` and '
    '`NoThreatIsNotContact`, all in `Tests\\GNChaseTests.cpp`.',
    'so the run was not abandoned part-way). The **+3** against this row is '
    '`Cloth.SimConstraintsAreAuthored` (`Tests\\GNClothAssetTests.cpp`), '
    '`GNThreat.Mesh.RenderedHeightMatchesTheCapsule` and `GNThreat.Mesh.AnimationsDoNotScaleBones` '
    '(`Tests\\GNNThreatCollisionTests.cpp`) - the two defects and the animation question of w98 '
    '(`Research\\w98_grandpa_artifacts_2026-11-08.md`). The `+3` this row used to credit '
    '(`ChaseLureReachesItsOwnGates`, `ContactMustBeEstablishedBeforeItCanBeLost`, '
    '`NoThreatIsNotContact`, all in `Tests\\GNChaseTests.cpp`) landed in the 2026-11-05 measurement.',
    'tests-delta')

# --- the Chaos Cloth row: append the w98 half that is now done ----------------------
sub('Test 9 `GrandpaNight.Cloth.SimStaysFiniteAndBounded` reproduces it in-suite and stays RED until then. '
    'Receipt `_staging/w30_CLOTH_NARROW.md` |',
    'Test 9 `GrandpaNight.Cloth.SimStaysFiniteAndBounded` reproduces it in-suite and stays RED until then. '
    'Receipt `_staging/w30_CLOTH_NARROW.md`. '
    '**UPDATE 2026-11-08 (w98): the light-show half is measured and FIXED, and it was a THIRD '
    'defect - the asset had NO distance constraints at all.** `CA_GN_Cloak` measured '
    '`0/1 lod(s) had MaxDistance enabled` and `512 tethers of which 512 were self-attachments` - a '
    'tether from a vertex to itself, i.e. zero length and zero effect - so nothing held the '
    'dynamic vertices near their animated position and the sheet left the body. '
    '`GNClothCollectionAuthor::ApplySimulationConstraints()` now authors them: `tethers=4330 '
    'untethered_dynamic=0 bad_anchor=0 max_tether_cm=139.891 maxdistance_high=100 '
    'maxdistance_hem_cm=60`, asset 1 244 571 -> **1 275 734 B**, second run byte-idempotent, '
    'in-suite span 627.7 -> **227.2 cm** (still a non-gating diagnostic). Load-bearing by revert: '
    'the pre-fix backup gives `tethers=512 untethered=4074 bad_anchor=256` and '
    '`Cloth.SimConstraintsAreAuthored` red. ⛔ **The mesh is also no longer 1.7x oversized**: '
    '`GN_Grandpa_v43` imports 325.1 cm against a 192 cm capsule, so `GNThreat.cpp:1226-1231` now '
    'derives the component scale from the two bounds (`192/325.1 = 0.5906`, logged '
    '`threat mesh scale 0.5906: mesh 325.1 cm -> capsule 192.0 cm`); a correct reimport yields '
    '1.0 with no edit. ⛔ **And the animation is CLEARED as the carrier**: all four clips carry '
    '**no bone scale** (worst deviation 0.0000 over 25 bones x 3 times x 4 clips) and **no bone '
    'translation** away from the bind pose (0.0 cm), with a cross-clip fingerprint control '
    '(1771.14/1771.53/1771.92/1772.22) proving the compressed stream is really decoded. '
    'Receipt `Research\\w98_grandpa_artifacts_2026-11-08.md` |',
    'cloth-row')

if raw != orig:
    io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print('\n'.join(report))
print('changed' if raw != orig else 'UNCHANGED')
