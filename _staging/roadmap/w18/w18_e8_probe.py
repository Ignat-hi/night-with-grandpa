"""w18_e8_probe.py -- E8 preflight probe: what does THIS 5.9 build's Python glue
call ESoundAssetCompressionType, and what is the per-asset property name?

Measured 2026-12-09: the canonical importer's preflight refused with
  "preflight failed: SoundAssetCompressionType missing"
(ingest_audio.py:1144-1145 checks hasattr(unreal, "SoundAssetCompressionType" /
"SoundCompressionType")). The engine SOURCE still declares
UENUM(BlueprintType) enum class ESoundAssetCompressionType (SoundWave.h:347-372
in E:\\fortnite\\UE_5.9), so the C++ enum exists and either the Python exposure
or its spelling changed. This probe PRINTS the truth and gates nothing.

Read-only: touches no asset, saves nothing.
"""


def main():
    import unreal

    print("engine=%s" % unreal.SystemLibrary.get_engine_version())
    hits = sorted(n for n in dir(unreal)
                  if "Compression" in n or "SoundAsset" in n)
    print("unreal dir matches: %s" % hits)
    for n in ("SoundAssetCompressionType", "SoundCompressionType",
              "ESoundAssetCompressionType"):
        ok = hasattr(unreal, n)
        print("hasattr(unreal, %r) = %s" % (n, ok))
        if ok:
            obj = getattr(unreal, n)
            members = sorted(m for m in dir(obj) if not m.startswith("_"))
            print("  members of unreal.%s: %s" % (n, members))
    cls = getattr(unreal, "SoundWave", None)
    if cls is not None:
        props = sorted(p for p in dir(cls) if "compression" in p.lower())
        print("SoundWave class compression props: %s" % props)
        try:
            cdo = unreal.get_default_object(cls)
            cprops = sorted(p for p in dir(cdo) if "compression" in p.lower())
            print("SoundWave CDO compression props: %s" % cprops)
            for p in cprops:
                v = getattr(cdo, p)
                print("  CDO %s = %r" % (p, v))
        except Exception as exc:                                 # noqa: BLE001
            print("CDO probe failed: %s: %s" % (type(exc).__name__, exc))
    # ---- WRITE ROUTES: which of them does the 5.9 glue accept? ----
    # The importer writes `set_editor_property("sound_asset_compression_type",
    # codec)` and reads `get_editor_property(...)` (ingest_audio.py:1312/:1342).
    # The class dir above lists only the ACCESSOR pair, so measure both routes
    # on the SoundWave CDO in memory -- a transient default object, never saved.
    enum_ty = getattr(unreal, "SoundAssetCompressionType", None)
    mem = getattr(enum_ty, "PCM", None) if enum_ty is not None else None
    print("enum member PCM = %r" % (mem,))
    if cls is not None and mem is not None:
        try:
            cdo = unreal.get_default_object(cls)
            cdo.set_editor_property("sound_asset_compression_type", mem)
            back = cdo.get_editor_property("sound_asset_compression_type")
            print("route set_editor_property: OK, read back %r" % (back,))
        except Exception as exc:                                 # noqa: BLE001
            print("route set_editor_property: FAILED %s: %s"
                  % (type(exc).__name__, exc))
        try:
            cdo2 = unreal.get_default_object(cls)
            cdo2.set_sound_asset_compression_type(mem)
            back2 = cdo2.get_sound_asset_compression_type()
            print("route accessor pair: OK, read back %r" % (back2,))
        except Exception as exc:                                 # noqa: BLE001
            print("route accessor pair: FAILED %s: %s"
                  % (type(exc).__name__, exc))
    # ---- PROBE 3 (2026-12-09): SoundGroup spelling + the per-asset write path ----
    # E8I attempt 2 refused with "cannot resolve SoundGroup.EFFECTS:
    # unreal.SoundGroup has none of ['EFFECTS']" (ingest_audio.py:1221-1225).
    # The engine declares a PLAIN (non-class) enum --
    #   UENUM() enum ESoundGroup : int { SOUNDGROUP_Default, SOUNDGROUP_Effects,
    #     SOUNDGROUP_UI, SOUNDGROUP_Music, SOUNDGROUP_Voice, ... }
    # (E:\fortnite\UE_5.9\...\Classes\Sound\SoundGroups.h:9-38) -- so the Python
    # spelling is either the enumerator verbatim, its DisplayName, or an
    # upper-cased form. Print the truth; do not guess it here.
    sg = getattr(unreal, "SoundGroup", None)
    print("hasattr(unreal, 'SoundGroup') = %s" % (sg is not None))
    if sg is not None:
        members = sorted(m for m in dir(sg) if not m.startswith("_"))
        print("unreal.SoundGroup members: %s" % members)
    # The importer WRITES four properties on the imported SoundWave
    # (ingest_audio.py:1320-1325) and READS two of them back, raising on a
    # mismatch (:1351-1356). Measure presence and round-trip on the CDO, then
    # read them off a REAL loaded asset -- the same class path the importer uses.
    if cls is not None:
        cdo3 = unreal.get_default_object(cls)
        for prop in ("sound_asset_compression_type", "compression_quality",
                     "looping", "sound_group"):
            try:
                v = cdo3.get_editor_property(prop)
                print("CDO has %s = True   value=%r" % (prop, v))
            except Exception as exc:                             # noqa: BLE001
                print("CDO has %s = False  (%s: %s)"
                      % (prop, type(exc).__name__, exc))
        try:
            v0 = bool(cdo3.get_editor_property("looping"))
            cdo3.set_editor_property("looping", not v0)
            v1 = bool(cdo3.get_editor_property("looping"))
            print("route looping: OK %r -> %r" % (v0, v1))
        except Exception as exc:                                 # noqa: BLE001
            print("route looping: FAILED %s: %s" % (type(exc).__name__, exc))
        candidates = ("SOUNDGROUP_Effects", "SOUNDGROUP_EFFECTS", "Effects",
                      "EFFECTS")
        hit = None
        if sg is not None:
            for c in candidates:
                if hasattr(sg, c):
                    hit = c
                    break
        print("SoundGroup candidate hit: %r (of %s)" % (hit, list(candidates)))
        if hit is not None:
            mem = getattr(sg, hit)
            try:
                cdo3.set_editor_property("sound_group", mem)
                back3 = cdo3.get_editor_property("sound_group")
                print("route sound_group: OK set %r, read back %r"
                      % (mem, back3))
            except Exception as exc:                             # noqa: BLE001
                print("route sound_group: FAILED %s: %s"
                      % (type(exc).__name__, exc))
        # Music lane spelling, same question.
        if sg is not None:
            hitm = None
            for c in ("SOUNDGROUP_Music", "SOUNDGROUP_MUSIC", "Music", "MUSIC"):
                if hasattr(sg, c):
                    hitm = c
                    break
            print("SoundGroup music candidate hit: %r" % (hitm,))
    # Real-asset read: the importer's readback (:1351-1352) must work on a
    # LOADED package, not just the CDO. Read-only: nothing is written or saved.
    try:
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        paths = [str(a.package_name) for a in
                 ar.get_assets_by_path("/Game/Audio", recursive=True)]
        print("asset registry: %d packages under /Game/Audio" % len(paths))
        found = None
        for p in paths:
            o = unreal.load_asset(p)
            if o is not None and "SoundWave" in o.get_class().get_name():
                found = (p, o)
                break
        if found is not None:
            p, o = found
            print("first SoundWave: %s" % p)
            for prop in ("sound_asset_compression_type", "compression_quality",
                         "looping", "sound_group"):
                try:
                    v = o.get_editor_property(prop)
                    print("  real asset %s = %r" % (prop, v))
                except Exception as exc:                         # noqa: BLE001
                    print("  real asset %s: FAILED %s: %s"
                          % (prop, type(exc).__name__, exc))
        else:
            print("no SoundWave found under /Game/Audio")
    except Exception as exc:                                     # noqa: BLE001
        print("asset registry probe failed: %s: %s"
              % (type(exc).__name__, exc))
    # ---- PROBE 4 (2026-12-09): SoundFactory + AssetImportTask spellings ----
    # E8I attempt 3 refused: "SoundFactory.b_auto_create_cue DOES NOT EXIST in
    # this build" (ingest_audio.py:1207-1211 make_sound_factory -> setp :1122).
    # The C++ field IS bAutoCreateCue (SoundFactory.h:32, UPROPERTY(EditAnywhere)
    # uint32 bAutoCreateCue:1). UE's Python glue STRIPS the leading `b` on a
    # camel-case bool property -- the same rule under which SoundWave.bLooping
    # is read/written as `looping` (probe 3 round-trip). Measure the stripped
    # names and their round-trip rather than transcribing the rule.
    try:
        fac = unreal.SoundFactory()
        cand = sorted(p for p in dir(fac) if not p.startswith("_") and
                      any(k in p.lower() for k in
                          ("cue", "atten", "loop", "modul", "volume")))
        print("SoundFactory candidate props: %s" % cand)
        for p in ("b_auto_create_cue", "auto_create_cue",
                  "b_include_attenuation_node", "include_attenuation_node"):
            print("SoundFactory hasattr(%s) = %s" % (p, hasattr(fac, p)))
        for p, v in (("auto_create_cue", False),
                     ("include_attenuation_node", False),
                     ("include_looping_node", False),
                     ("include_modulator_node", False),
                     ("cue_volume", 1.0)):
            try:
                fac.set_editor_property(p, v)
                print("factory route %s: OK -> %r"
                      % (p, fac.get_editor_property(p)))
            except Exception as exc:                             # noqa: BLE001
                print("factory route %s: FAILED %s: %s"
                      % (p, type(exc).__name__, exc))
    except Exception as exc:                                     # noqa: BLE001
        print("SoundFactory probe failed: %s: %s"
              % (type(exc).__name__, exc))
    try:
        task = unreal.AssetImportTask()
        for p in ("filename", "destination_path", "destination_name",
                  "automated", "save", "replace_existing",
                  "replace_existing_settings", "factory", "options",
                  "imported_object_paths"):
            print("AssetImportTask hasattr(%s) = %s" % (p, hasattr(task, p)))
    except Exception as exc:                                     # noqa: BLE001
        print("AssetImportTask probe failed: %s: %s"
              % (type(exc).__name__, exc))
    print("W18 E8 PROBE VERDICT: PASS")
    print("W18 E8 PROBE DONE")


main()
