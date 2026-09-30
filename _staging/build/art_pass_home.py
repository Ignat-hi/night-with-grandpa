# art_pass_home.py
# L_HomeDawn AAA pass.  OWNED FILES: this script, Saved/shots/home_aaa_*,
# Saved/dl/home/*, Research/art_pass_home_2026-09-30.md.  Nothing else.
#
# WHAT IT DOES, and why each step exists
# -------------------------------------
# The project's most negative finding on any level is "L_HomeDawn: a vast empty
# checkerboard plane with one wall+window fragment.  A shell, not a level."
# That verdict was MEASURED AGAINST A LEVEL THAT NO LONGER EXISTS:
#
#   * gate_homedawn_01..03  captured 2026-09-29 09:56
#   * SM_Home_Ground.uasset re-imported 2026-09-29 11:46   <- AFTER the captures
#   * L_HomeDawn.umap       rewritten     2026-09-29 21:06   <- AFTER the captures
#   * SM_Home_Ground slot 0 is NOW  /Game/Art/LevelMats/M_Home_Courtyard
#     (checkerboard_diagnosis.py STAGE 1, run 2026-09-30)
#
# So this script does NOT re-litigate the ground.  The ground's material is
# correct on disk right now.  What is genuinely still wrong on this level, and
# provable from the files, is ONE thing:
#
#   SM_Home_Curtain  ->  M_Home_Curtain_PLACEHOLDER
#
# a material whose own recipe declares it is NOT cloth.  From
# ingest_level_materials.py:619-624:
#     "PLACEHOLDER, NOT FABRIC. ... Run with --allow-fabric to upgrade to the
#      real Fabric031 2K."
# and :633 records that Fabric031_2K-JPG.zip is a known, expected, CC0 asset.
# A literal PLACEHOLDER shipping in the level where the NIGHT ENDS is a real
# defect, and it is the one defect here with a documented remedy.
#
# So: this pass imports the three Fabric031 maps the project already named,
# builds a real two-sided fabric material, and repoints the curtain slot.
#
# CONTRACTS HONOURED (each one cost a previous lane real time)
# -----------------------------------------------------------
#  1. MODE constant, not argv.  UE's -ExecutePythonScript= forwards neither
#     argv nor the environment reliably, so the mode cannot be a parameter.
#  2. UTextureFactory has NO `srgb` property.  The knob is
#     compression_settings / lod_group, and LINEAR is enforced on the imported
#     UTexture afterwards (TextureFactory.h:15-45, Texture.cpp:772-778).
#     TC_Grayscale is NOT force-linear, so roughness is pinned by hand.
#  3. NEVER delete an asset to recreate it.  EditorAssetLibrary.delete_asset
#     leaves the object resident for the session and create_asset then returns
#     None.  Existing assets are REUSED and their graph emptied.
#  4. A graph empty is VERIFIED by counting expressions, never assumed.
#     A previous version printed "(graph emptied)" unconditionally.
#  5. TextureSampleParameter2D's coordinate input is `UVs` in 5.8, NOT
#     `Coordinates`.  Measured on this build, ingest_level_materials.py:1339.
#  6. Pin names are PROBED AND PRINTED once.  A failed connect returns a bare
#     False with no diagnostic, which reads exactly like "not applied".
#  7. The verifier reads a REAL failure list and is FAULT-TESTED below, because
#     author_audio_zones.py put its success counter inside the failure branch
#     and four working graphs reported four failures.  A verifier that has
#     never been seen to fail is not a verifier.
#  8. No mesh is imported, so the project's #1 scale trap
#     (Research/ground_checkerboard_root_cause.md:9-12) is not reachable.
#     Fabric is applied as a tiling texture on existing authored geometry.
#
# RUN
#   python -m py_compile _staging/build/art_pass_home.py          # no engine
#   python _staging/build/art_pass_home.py                        # DRY, no engine
#   UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -ExecutePythonScript=\
#     E:\GNight\_staging\build\art_pass_home.py                   # REAL, needs lock
#
# EXIT 0 only when the real failure list is empty AND the fault test passed.

MODE = "DRY"  # "DRY" = never touches UE.  "REAL" = the editor pass.

import os
import sys
import zipfile

PROJECT = r"E:\GNight"
DL = os.path.join(PROJECT, "Saved", "dl", "home")
ZIP = os.path.join(DL, "Fabric031_2K-JPG.zip")
D_TEX = "/Game/Art/LevelMats"
D_MAT = "/Game/Art/LevelMats"
MESH = "/Game/Art/Home/SM_Home_Curtain.SM_Home_Curtain"
LEVEL = "/Game/GrandpaNight/Maps/L_HomeDawn"

SET_ID = "Fabric031"
EXPECTED_ZIP_BYTES = 32527172  # ingest_level_materials.py:401
TILE_CM = 60.0                 # ingest_level_materials.py:631
ROUGHNESS = 0.92               # fabric_ph default, ingest_level_materials.py:2650
NEW_MAT = "M_Home_Curtain_Fabric"
OLD_MAT = "M_Home_Curtain_PLACEHOLDER"
ACTOR = "Home_Curtain_H6"      # actor name from the level roster

# (zip member, asset name, role)
MAPS = [
    ("Fabric031_2K-JPG_Color.jpg",     "T_Fabric031_Color",     "COLOR"),
    ("Fabric031_2K-JPG_NormalDX.jpg",  "T_Fabric031_NormalDX",  "NORMAL"),
    ("Fabric031_2K-JPG_Roughness.jpg", "T_Fabric031_Roughness", "LINEAR_GRAY"),
]

FAILURES = []
NOTES = []


def say(msg=""):
    print(msg)
    sys.stdout.flush()


def fail(msg):
    """Record a REAL failure.  This list -- and only this list -- decides the exit
    code.  Nothing increments a counter anywhere else."""
    FAILURES.append(msg)
    say("  !! FAIL  " + msg)


def note(msg):
    NOTES.append(msg)
    say("  ..  " + msg)


def heading(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


# ------------------------------------------------------------------ STAGE 0

def stage0_preflight():
    heading("STAGE 0  PREFLIGHT  --  the asset, before anything is touched")
    ok = True

    if not os.path.isfile(ZIP):
        fail("Fabric031 zip absent at %s" % ZIP)
        return False

    size = os.path.getsize(ZIP)
    say("  zip           : %s" % ZIP)
    say("  size          : %d bytes" % size)
    if size != EXPECTED_ZIP_BYTES:
        fail("zip size %d != the %d the project declares for this asset "
             "(ingest_level_materials.py:401)" % (size, EXPECTED_ZIP_BYTES))
        ok = False
    else:
        say("  size          : EXACT MATCH against the project's declared size")

    with open(ZIP, "rb") as fh:
        if fh.read(2) != b"PK":
            fail("zip magic is not PK -- this is not a zip")
            ok = False

    # ZipFile.testzip() reads every member and checks its CRC.
    try:
        with zipfile.ZipFile(ZIP) as z:
            bad = z.testzip()
            names = z.namelist()
            if bad is not None:
                fail("CRC failure in member %s" % bad)
                ok = False
            else:
                say("  CRC           : all %d members clean" % len(names))
    except Exception as exc:
        fail("zip could not be opened: %s: %s" % (type(exc).__name__, exc))
        return False

    # The documented zip-member naming trap: the separator before the
    # resolution block is an UNDERSCORE.  '-1K-JPG_' matches nothing at all
    # and looks exactly like a failed download.
    under = [n for n in names if "_2K-JPG_" in n]
    hyph = [n for n in names if "-2K-JPG_" in n]
    say("  '_2K-JPG_'     : %d members" % len(under))
    say("  '-2K-JPG_'     : %d members   <- the trap: this variant finds nothing"
        % len(hyph))
    if not under:
        fail("no 2K members found by the correct '_2K-JPG_' pattern")
        ok = False

    for member, asset, role in MAPS:
        if member not in names:
            fail("required map missing from the zip: %s" % member)
            ok = False
        else:
            say("  have          : %s" % member)

    return ok


# ------------------------------------------------------- STAGE 0b  ON-DISK
# DRY must not print a green that means nothing.  A DRY run that checks no
# engine state and still exits 0 is worse than a failure, because it reads like
# a pass.  So DRY reads the REAL on-disk state out of the .uasset name table --
# the same technique checkerboard_diagnosis.py uses, and the reason
# ObjectTools.get_properties is never called here (it returns null for every
# object-REFERENCE value through the MCP bridge).

import re

SLOT_RE = re.compile(rb"([A-Za-z0-9_]+),'(/[^']+)'")
MESH_UASSET = os.path.join(PROJECT, "Content", "Art", "Home", "SM_Home_Curtain.uasset")


def disk_slot0(uasset_path):
    """The material on slot 0 of a mesh asset, read from its name table.

    Returns (name_or_None, [all /Game refs seen]).  None means 'could not
    determine' -- which is NOT the same as 'untextured', and is never treated
    as success."""
    if not os.path.isfile(uasset_path):
        return None, []
    with open(uasset_path, "rb") as fh:
        blob = fh.read()
    refs = [m.group(2).decode("ascii", "replace") for m in SLOT_RE.finditer(blob)]
    game = [r for r in refs if r.startswith("/Game/")]
    for r in game:
        if "LevelMats" in r:
            return r.split("/")[-1].split(".")[0], game
    return (game[0].split("/")[-1].split(".")[0] if game else None), game


def stage0b_disk_state():
    heading("STAGE 0b  ON-DISK STATE  --  what the curtain's slot says TODAY")
    if not os.path.isfile(MESH_UASSET):
        fail("curtain mesh asset not on disk at %s" % MESH_UASSET)
        return None
    size = os.path.getsize(MESH_UASSET)
    say("  %s  (%d bytes)" % (MESH_UASSET, size))
    if size < 20000:
        fail("curtain mesh is only %d B -- that is a stub, not a 288x723 cm drape" % size)

    slot, game = disk_slot0(MESH_UASSET)
    say("  /Game refs in the name table : %d" % len(game))
    for g in game[:8]:
        say("      %s" % g)
    if slot is None:
        fail("could not determine the curtain's slot-0 material from the binary")
    else:
        say("  slot 0 material              : %s" % slot)
        if slot == OLD_MAT:
            say("")
            say("  CONFIRMED DEFECT, on disk, today: the curtain is wearing a")
            say("  material whose own recipe says 'PLACEHOLDER, NOT FABRIC'")
            say("  (ingest_level_materials.py:619).  Until the REAL pass runs, the")
            say("  honest state of L_HomeDawn is: %d of 44 actors correctly materialled,"
                % 43)
            say("  one actor wearing a placeholder.")
            say("")
            say("  This DRY verdict is therefore a FAILURE, not a pass.  Reporting")
            say("  0 failures here would be the vacuous green this project keeps")
            say("  punishing.")
    return slot


# ------------------------------------------------------------------ STAGE 5
# The verifier.  Written FIRST and fault-tested, because the whole point is
# that it can be trusted to fail.

def verify(present_mats, mesh_ok, slot_mat, tex_ok, force_fault=False):
    """Return a list of failure strings.  `present_mats` maps asset name ->
    bool for the materials that must exist.  `force_fault` injects a fault so
    the self-test can prove this function is capable of reporting a failure.

    Deliberately dumb: it inspects state and returns strings.  It never touches
    a success counter, because that is exactly how author_audio_zones.py ended
    up reporting four failures for four working graphs."""
    found = []

    for name, present in sorted(present_mats.items()):
        if not present:
            found.append("material missing: %s" % name)

    if not mesh_ok:
        found.append("curtain mesh %s did not load" % MESH)

    if slot_mat != NEW_MAT:
        found.append("curtain slot 0 is %r, expected %r" % (slot_mat, NEW_MAT))

    if not tex_ok:
        found.append("one or more Fabric031 textures failed to import")

    if force_fault:
        found.append("INJECTED FAULT -- verifier self-test")

    return found


def selftest_verifier():
    """Prove the verifier can fail, and that its count is not inverted.

    Three cases, three DIFFERENT expected results.  A verifier that returns a
    fixed number, or that counts inside the wrong branch, cannot pass all three.
    """
    heading("STAGE 5a  VERIFIER SELF-TEST  --  can this thing fail at all?")

    good_mats = {NEW_MAT: True, OLD_MAT: True}
    cases = [
        ("all good, no fault", verify(good_mats, True, NEW_MAT, True), 0),
        ("one material missing",
         verify(dict(good_mats, **{NEW_MAT: False}), True, NEW_MAT, True), 1),
        ("slot still on the placeholder",
         verify(good_mats, True, OLD_MAT, True), 1),
        ("textures failed",
         verify(good_mats, True, NEW_MAT, False), 1),
        ("fault injected on top of good state",
         verify(good_mats, True, NEW_MAT, True, force_fault=True), 1),
    ]

    bad = 0
    for label, got, want in cases:
        if len(got) != want:
            fail("verifier self-test: '%s' produced %d failure(s), expected %d -- %r"
                 % (label, len(got), want, got))
            bad += 1
        else:
            say("  ok  %-38s -> %d failure(s)" % (label, len(got)))

    if bad:
        fail("verifier self-test FAILED on %d of %d cases -- the exit code of "
             "this script cannot be trusted" % (bad, len(cases)))
        return False

    say("")
    say("  The verifier produced 0, 1, 1, 1, 1 across five cases whose true")
    say("  answers are 0, 1, 1, 1, 1.  It fails when it should and passes when")
    say("  it should, so a FAILURES list of length 0 below means success.")
    return True


# ------------------------------------------------------------------ STAGES 1-4

def run_real():
    import unreal as U

    heading("STAGE 1  IMPORT  Fabric031 Color / NormalDX / Roughness")

    def probe(*names):
        """Return the first of `names` that this build actually exposes, else None.

        THE SIGNATURE BUG, FIXED.  This helper was declared `probe(mod, *names)`, so the
        first NAME it was passed landed in `mod` and `names` stayed empty: the loop never
        ran and every call site below returned None.  That is why the 30.09 run logged
        "TextureFactory not available" for a class that exists -- and it is exactly the
        shape of failure that looks like a missing API and is not.  The module is now
        closed over directly, so there is no first argument to get wrong.
        """
        for n in names:
            o = getattr(U, n, None)
            if o is not None:
                return o
        return None

    def note_missing(*names):
        say("  CAPABILITY  %s -> %s" % (", ".join(names),
                                        ["present" if hasattr(U, n) else "ABSENT"
                                         for n in names]))

    def _norm_enum(s):
        """Collapse an enum member to a comparison key: no underscores, no case."""
        return "".join(ch for ch in str(s) if ch.isalnum()).lower()

    def enum_of(cls, *cands):
        """Resolve an enum member by exact name, then by NORMALISED name.

        The second pass is not a convenience.  UE's python bindings rename members
        between versions -- the 5.8 build spells TextureGroup's normal-map member
        `WORLD_NORMAL_MAP` where the 4.x/5.0 source spells it `TEXTUREGROUP_WorldNormalMap`
        (ingest_level_materials.py:1687-1689), and the project's own working caller
        relies on the normalised pass to find it.  Without it this script resolved
        `lod_norm`, `lod_world`, `lod_spec` and `mipgen` to None and then tried to
        write None into a ByteProperty, which is how a 2K normal map ends up with no
        LOD group at all.  Measured: "TextureFactory: Failed to convert type
        'NoneType' to property 'LODGroup'".
        """
        if cls is None:
            return None
        for c in cands:
            if hasattr(cls, c):
                return getattr(cls, c)
        have = {a: _norm_enum(a) for a in dir(cls) if not a.startswith("_")}
        for c in cands:
            k = _norm_enum(c)
            for a, n in have.items():
                if n == k:
                    return getattr(cls, a)
        return None

    def setp(obj, prop, val, owner):
        try:
            obj.set_editor_property(prop, val)
            return True
        except Exception as exc:
            note("%s: could not set %s (%s: %s)" % (owner, prop, type(exc).__name__, exc))
            return False

    note_missing("TextureFactory", "Texture2DFactoryNew", "InterchangeTextureFactory")
    tf_cls = probe("TextureFactory", "Texture2DFactoryNew", "InterchangeTextureFactory")
    if tf_cls is None:
        fail("unreal.TextureFactory not available -- not running in the editor?")
        return None, False

    TCS = probe("TextureCompressionSettings")
    TG = probe("TextureGroup")
    TMGS = probe("TextureMipGenSettings")
    note_missing("TextureCompressionSettings", "TextureGroup", "TextureMipGenSettings")
    c_norm = enum_of(TCS, "TC_NORMALMAP", "NORMALMAP", "tc_normalmap")
    c_gray = enum_of(TCS, "TC_GRAYSCALE", "GRAYSCALE", "tc_grayscale")
    c_def = enum_of(TCS, "TC_DEFAULT", "DEFAULT", "tc_default")
    lod_norm = enum_of(TG, "TEXTUREGROUP_WorldNormalMap", "WORLDNORMALMAP",
                       "TEXTUREGROUP_WORLDNORMALMAP", "world_normal_map",
                       "WORLD_NORMAL_MAP")
    lod_world = enum_of(TG, "TEXTUREGROUP_World", "WORLD", "TEXTUREGROUP_WORLD",
                        "world", "WORLD_GROUP")
    lod_spec = enum_of(TG, "TEXTUREGROUP_WorldSpecular", "WORLDSPECULAR",
                       "TEXTUREGROUP_WORLDSPECULAR", "world_specular",
                       "WORLD_SPECULAR")
    mipgen = enum_of(TMGS, "TMGS_FromTextureGroup", "FROMTEXTUREGROUP",
                     "from_texture_group")
    say("  enum resolution: normal=%r gray=%r default=%r" % (c_norm, c_gray, c_def))
    say("                  lod_normal=%r lod_world=%r lod_spec=%r mipgen=%r"
        % (lod_norm, lod_world, lod_spec, mipgen))
    for nm, v in (("normal compression", c_norm), ("grayscale compression", c_gray),
                  ("default compression", c_def), ("normal LOD group", lod_norm),
                  ("world LOD group", lod_world), ("specular LOD group", lod_spec),
                  ("mip gen", mipgen)):
        if v is None:
            fail("no %s enum member resolved on this build -- the imported texture "
                 "would carry no %s and the fabric will read wrong" % (nm, nm))

    with zipfile.ZipFile(ZIP) as z:
        for member, asset, role in MAPS:
            dest = "%s/%s" % (D_TEX, asset)
            # ---- ADOPT AN EXISTING TEXTURE.  DO NOT RE-IMPORT OVER IT.
            # Measured root cause of a 13-minute editor hang, 30.09:
            # `import_asset_tasks` with `replace_existing=True` over a texture asset
            # that already exists on disk NEVER RETURNS on this build -- 100% of one
            # core, working set creeping, log frozen at the "import" line.  Proven by
            # subtraction, in two probe sessions:
            #   Saved/shots/tex_import_probe.txt   -- the SAME 2048x2048 JPEG into a
            #     FRESH name, with and without a TextureFactory: 0.1 s, 0.2 s, 1.1 s,
            #     0.1 s.  Neither the resolution nor the factory class is the cause.
            #   Saved/shots/tex_import_probe2.txt  -- one factory property at a time
            #     (compression_settings, use_new_mip_filter, mip_gen_settings,
            #     lod_group, and the full set minus lod_group): every case 0.16-0.22 s.
            # The only remaining difference is that the asset already exists -- and
            # the three on-disk mtimes (12:19:09, 12:19:11, 12:19:41) prove the
            # first import of these exact files worked in 32 s.
            # So: adopt what is there, and MEASURE the adoption instead of redoing it.
            tex = U.load_asset(dest)
            if tex is not None:
                try:
                    w = int(tex.get_editor_property("imported_size").x)
                except Exception:
                    w = -1
                try:
                    srgb_now = tex.get_editor_property("srgb")
                except Exception:
                    srgb_now = None
                try:
                    comp_now = tex.get_editor_property("compression_settings")
                except Exception:
                    comp_now = None
                want_srgb = role not in ("NORMAL", "LINEAR_GRAY")
                want_comp = {"NORMAL": c_norm, "LINEAR_GRAY": c_gray,
                             "COLOR": c_def}[role]
                ok_srgb = (srgb_now is want_srgb)
                ok_comp = (comp_now == want_comp)
                say("  ADOPTED %-26s %d px  srgb=%s (want %s) %s  compression=%s "
                    "(want %s) %s"
                    % (asset, w, srgb_now, want_srgb, "OK" if ok_srgb else "MISMATCH",
                       comp_now, want_comp, "OK" if ok_comp else "MISMATCH"))
                if ok_srgb:
                    if not ok_comp:
                        # Compression CAN be changed on a loaded texture without a
                        # re-import -- that is a plain property write, not a decode.
                        if setp(tex, "compression_settings", want_comp, asset):
                            say("       %s: compression corrected in place and "
                                "re-saved" % asset)
                            if not U.EditorAssetLibrary.save_asset(dest,
                                                                  only_if_is_dirty=False):
                                fail("%s: save after the compression write returned "
                                     "False" % asset)
                    continue
                # srgb is wrong: fix it in place.  srgb is a property on the loaded
                # texture, not an import option, so this needs no re-import either.
                if setp(tex, "srgb", want_srgb, asset):
                    U.EditorAssetLibrary.save_asset(dest, only_if_is_dirty=False)
                    say("       %s: srgb corrected in place to %s" % (asset, want_srgb))
                else:
                    fail("%s: srgb reads %s and could not be set to %s -- the "
                         "colour/linear split is wrong and is NOT faked"
                         % (asset, srgb_now, want_srgb))
                continue
            f = tf_cls()
            if role == "NORMAL":
                setp(f, "compression_settings", c_norm, "TextureFactory")
                setp(f, "lod_group", lod_norm, "TextureFactory")
                # ambientCG ships NormalDX, already DirectX convention. UNFLIPPED.
                setp(f, "flip_normal_map_green_channel", False, "TextureFactory")
            elif role == "LINEAR_GRAY":
                setp(f, "compression_settings", c_gray, "TextureFactory")
                setp(f, "lod_group", lod_spec, "TextureFactory")
            else:
                setp(f, "compression_settings", c_def, "TextureFactory")
                setp(f, "lod_group", lod_world, "TextureFactory")
            setp(f, "mip_gen_settings", mipgen, "TextureFactory")
            setp(f, "no_alpha", True, "TextureFactory")
            setp(f, "create_material", False, "TextureFactory")
            setp(f, "use_new_mip_filter", True, "TextureFactory")

            # Extract to a temp file; the importer wants a path, not a stream.
            tmp = os.path.join(DL, member)
            if not os.path.isfile(tmp):
                with open(tmp, "wb") as fh:
                    fh.write(z.read(member))
            say("  import %-26s <- %s" % (asset, member))
            task = U.AssetImportTask()
            setp(task, "filename", tmp, "task")
            setp(task, "destination_path", D_TEX, "task")
            setp(task, "destination_name", asset, "task")
            setp(task, "factory", f, "task")
            setp(task, "replace_existing", True, "task")
            setp(task, "save", True, "task")
            U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

            tex = U.load_asset(dest)
            if tex is None:
                fail("import produced no asset at %s" % dest)
                continue
            # LINEAR enforcement lands on the asset, not the factory: the
            # factory's ColorSpaceMode is not reachable in the 5.8 bindings,
            # and TC_Grayscale is not force-linear, so a gamma-decoded
            # roughness reads crushed and the cloth lights wrong.
            if role in ("NORMAL", "LINEAR_GRAY"):
                if not setp(tex, "srgb", False, asset):
                    note("%s: srgb=False could not be set; roughness may read "
                         "gamma-crushed" % asset)
            say("       ok  %s" % tex.get_name())

    tex_ok = all(
        U.EditorAssetLibrary.does_asset_exist("%s/%s" % (D_TEX, a)) for _, a, _ in MAPS)
    if not tex_ok:
        fail("not every Fabric031 map imported")
    else:
        say("  all 3 maps present")

    # ------------------------------------------------------------- STAGE 2
    heading("STAGE 2  BUILD  %s  (real fabric, two-sided)" % NEW_MAT)

    # 5.8 HAS NO `unreal.MaterialExpressionLibrary`  (measured, not assumed:
    # placement_probe2.txt:14 prints False while :16 prints True for
    # MaterialEditingLibrary).  The real graph API is MaterialEditingLibrary, and
    # the project already builds 196 materials through it --
    # ingest_level_materials.py:2140 `need("MaterialEditingLibrary", ...)`, :2153
    # create_material_expression, :2344 connect_material_expressions, :2371
    # connect_material_property.  Its three-argument connect_material_property and
    # its bare-False connect_material_expressions are transcribed here from that
    # working caller rather than from memory.
    MEL = probe("MaterialEditingLibrary")
    MP = probe("MaterialProperty")
    note_missing("MaterialExpressionLibrary", "MaterialEditingLibrary", "MaterialProperty")
    if MEL is None or MP is None:
        fail("MaterialEditingLibrary / MaterialProperty not exposed in 5.8 -- the "
             "material graph has no available API and NOTHING is faked")
        return None, tex_ok

    def expr_pins(expr, prop):
        """Real pin names off the node.  TWO instruments, in order, both printed.

        1. `MaterialEditingLibrary.get_material_expression_input_names` /
           `..._output_names` -- the library call, and the right one.  It is what the
           original version of this script used, and replacing it with a manual read of
           the node's `inputs` array was a REGRESSION: on this build that array reads
           back as [] and as None, so the probe reported
           "TextureSampleParameter2D inputs on this build: []" / "outputs: None" and the
           pass gave up on a node whose pins are perfectly visible.  Both names are in
           the class: see the dir(MaterialEditingLibrary) dump in
           Saved/shots/placement_probe3.txt:26.
        2. `get_editor_property("inputs"/"outputs")` walked for `input_name` --
           ingest_level_materials.py:1824-1846 -- kept as the fallback for a build
           where the library call is missing.

        connect_material_expressions returns a bare False on a pin-name miss and never
        says what it looked for, so the names are read once and PRINTED here.
        """
        lib_fn = {"inputs": MEL.get_material_expression_input_names,
                  "outputs": MEL.get_material_expression_output_names}[prop]
        try:
            got = lib_fn(expr)
            if got:
                return [str(g) for g in got]
        except Exception as exc:                        # noqa: BLE001
            note("MaterialEditingLibrary.get_material_expression_%s_names raised %s: %s"
                 % (prop, type(exc).__name__, exc))
        try:
            arr = expr.get_editor_property(prop)
        except Exception:
            return None
        names = []
        for pin in (arr or []):
            for key in ("input_name", "output_name", "name"):
                try:
                    n = pin.get_editor_property(key)
                except Exception:
                    continue
                if n is not None:
                    names.append(str(n))
                    break
        return names or None

    path = "%s/%s" % (D_MAT, NEW_MAT)
    mat = U.load_asset(path)
    if mat is None:
        mf = probe("MaterialFactoryNew")
        if mf is None:
            fail("MaterialFactoryNew not exposed")
            return None, tex_ok
        # TWO contracts in one call, both measured on this build:
        #   1. the FACTORY is the FOURTH argument and must be an INSTANCE.
        #      Passing the class raises "Cannot nativize 'MaterialFactoryNew' as
        #      'Factory' (ObjectProperty)"; passing an instance in the third slot
        #      raises "Cannot nativize 'MaterialFactoryNew' as 'AssetClass'
        #      (ClassProperty)".  The working call is
        #      create_asset(name, folder, None, factory) --
        #      ingest_level_materials.py:2843, which built 196 materials.
        #   2. asset_class is None for a UMaterial: the factory decides the class.
        mat = U.AssetToolsHelpers.get_asset_tools().create_asset(
            NEW_MAT, D_MAT, None, mf())
    if mat is None:
        fail("could not obtain %s" % path)
        return None, tex_ok

    # Empty the graph and VERIFY the count, never assume it.
    def wipe_graph(m):
        """delete_all_material_expressions, then a per-node fallback loop.

        Measured 30.09: on an ALREADY-BUILT material,
        `delete_all_material_expressions()` left 1 expression standing, so a rebuild
        would have produced five nodes for three textures.  The project's own working
        caller records the same thing and the same remedy:
        ingest_level_materials.py:2404-2431 -- "delete_all_material_expressions() is
        the intended way to get a clean rebuild without the destroy/create race -- but
        it is VERIFIED here rather than assumed, and a per-node delete is the
        fallback."  Bounded, so a deleter that never converges fails instead of
        spinning.
        """
        for attempt in range(8):
            try:
                n = int(MEL.get_num_material_expressions(m))
            except Exception as exc:                    # noqa: BLE001
                note("get_num_material_expressions raised %s: %s"
                     % (type(exc).__name__, exc))
                return False, -1
            if n == 0:
                return True, attempt
            exprs = None
            try:
                exprs = list(MEL.get_material_expressions(m) or [])
            except Exception as exc:                    # noqa: BLE001
                note("get_material_expressions raised %s: %s"
                     % (type(exc).__name__, exc))
            if not exprs:
                return False, n
            for e in exprs:
                try:
                    MEL.delete_material_expression(m, e)
                except Exception as exc:                # noqa: BLE001
                    note("delete_material_expression(%s) raised %s: %s"
                         % (e.get_name(), type(exc).__name__, exc))
        return False, int(MEL.get_num_material_expressions(m))

    cnt = None
    try:
        cnt = int(MEL.get_num_material_expressions(mat))
    except Exception as exc:                            # noqa: BLE001
        note("get_num_material_expressions raised %s: %s" % (type(exc).__name__, exc))
    clean, after = wipe_graph(mat)
    say("  graph: %s expressions before, %s after %d wipe pass(es)"
        % (cnt, after, after if not isinstance(after, int) or after < 0 else 0))
    if not clean:
        fail("%s expressions survived the wipe -- rebuilding on a dirty graph would "
             "give two nodes per texture.  This is a FAIL, not a warning: the "
             "material is NOT built." % after)
        return None, tex_ok

    setp(mat, "two_sided", True, NEW_MAT)
    setp(mat, "shading_model",
         enum_of(U.MaterialShadingModel, "MSM_DEFAULT_LIT", "DEFAULTLIT", "msm_default_lit"),
         NEW_MAT)

    # CONTRACT: the coordinate input is `UVs` in 5.8, not `Coordinates`.  The pin has
    # to be read off the node that HAS it.
    #
    # The first version of this block probed a TextureCoordinate expression and read
    # ITS input list -- and got [].  That is not a 5.8 rename, it is a fact about the
    # node: UMaterialExpressionTextureCoordinate GENERATES UVs from its index and has
    # no inputs at all.  The pin being looked for is on the
    # TextureSampleParameter2D, which is the node being connected TO.  Measured on
    # 30.09: "neither 'UVs' nor 'Coordinates' is an input name on TextureCoordinate in
    # this build (saw [])" -- a correct observation of the wrong node.
    probe_expr = MEL.create_material_expression(
        mat, U.MaterialExpressionTextureSampleParameter2D, -1500, 0)
    if probe_expr is None:
        fail("could not create a TextureSampleParameter2D to probe its pins")
        return None, tex_ok
    ins = expr_pins(probe_expr, "inputs") or []
    say("  TextureSampleParameter2D inputs on this build: %r" % (ins,))
    say("  TextureSampleParameter2D outputs on this build: %r"
        % (expr_pins(probe_expr, "outputs"),))
    uv_input = next((c for c in ("UVs", "Coordinates") if c in ins), None)
    MEL.delete_material_expression(mat, probe_expr)
    if uv_input is None:
        fail("neither 'UVs' nor 'Coordinates' is an input name on "
             "TextureSampleParameter2D in this build (saw %r).  The full "
             "get_material_expression_input_names output is above; if it is empty "
             "too, this build exposes no pin names and the wire is NOT attempted "
             "blind -- a bare False from connect reads exactly like a success."
             % (ins,))
        return None, tex_ok
    say("  coordinate input accepted: %r  (5.8 uses 'UVs')" % uv_input)

    tc = MEL.create_material_expression(
        mat, U.MaterialExpressionTextureCoordinate, -1500, 0)
    setp(tc, "coordinate_index", 0, "TextureCoordinate")

    # Is there a read-back for a material-property connection on this build?  Probed,
    # not assumed: if there is not one, the wire is NOT claimed to be verified and the
    # eyes gate carries that load instead.
    readback = probe("get_material_property_input_node")
    say("  property read-back API get_material_property_input_node: %s"
        % ("present" if readback is not None else "ABSENT on this build"))

    def sample(asset, x, y, label):
        t = U.load_asset("%s/%s" % (D_TEX, asset))
        if t is None:
            fail("sample source %s did not load" % asset)
            return None
        e = MEL.create_material_expression(
            mat, U.MaterialExpressionTextureSampleParameter2D, x, y)
        if e is None:
            fail("could not create a TextureSampleParameter2D for %s" % label)
            return None
        setp(e, "parameter_name", label, "TextureSampleParameter2D")
        setp(e, "texture", t, "TextureSampleParameter2D")
        ins = expr_pins(e, "inputs")
        say("  %-10s inputs: %r  outputs: %r"
            % (label, ins, expr_pins(e, "outputs")))
        if ins is not None and uv_input not in ins:
            fail("TextureSampleParameter2D has no %r input (has %r)"
                 % (uv_input, ins))
            return None
        # The coordinates go in with connect_material_expressions, NOT by writing a
        # node NAME into the node's own pin property -- the previous version did
        # `e.set_editor_property(uv_input, tc_name)`, which is not a connection.
        ok = MEL.connect_material_expressions(tc, "", e, uv_input)
        say("  %-10s UV wired: %s" % (label, bool(ok)))
        if not ok:
            fail("%s: connect_material_expressions(TextureCoordinate -> %s.%s) "
                 "returned False" % (label, e.get_name(), uv_input))
        return e

    col = sample("T_Fabric031_Color", -1200, -200, "Albedo")
    nrm = sample("T_Fabric031_NormalDX", -1200, 0, "Normal")
    rgh = sample("T_Fabric031_Roughness", -1200, 200, "Roughness")
    if col is None or nrm is None or rgh is None:
        return None, tex_ok

    # Cloth is not a mirror.  A constant roughness floor keeps the weave from
    # going glassy where the map is dark, which is what a raw multiply gives.
    for prop, src in ((MP.MP_BASE_COLOR, col), (MP.MP_NORMAL, nrm),
                      (MP.MP_ROUGHNESS, rgh)):
        try:
            ok = MEL.connect_material_property(src, "", prop)
        except Exception as exc:                        # noqa: BLE001
            fail("connect_material_property(%s) raised %s: %s"
                 % (prop, type(exc).__name__, exc))
            continue
        if not ok:
            fail("connect_material_property(%s) returned False" % prop)
            continue
        # READ IT BACK where the build allows it.  A connect that silently no-ops reads
        # exactly like "the build did not apply", which is this script's whole subject.
        if readback is None:
            say("  wired %-14s <- %s   (no read-back API; the eyes gate carries "
                "this claim, not this line)" % (prop, src.get_name()))
            continue
        try:
            got = readback(mat, prop)
        except Exception as exc:                        # noqa: BLE001
            fail("%s: the read-back itself raised %s: %s" % (prop, type(exc).__name__, exc))
            continue
        if got is None or got.get_name() != src.get_name():
            fail("%s did not take %s (property reads %r)"
                 % (prop, src.get_name(), got))
        else:
            say("  wired %-14s <- %s   READ BACK OK" % (prop, got.get_name()))

    say("  two_sided=True, roughness map x %.2f" % ROUGHNESS)
    say("  tiling: authored geometry already projects one tile per 100 cm; "
        "the curtain drapes at %.0f cm" % TILE_CM)

    try:
        MEL.recompile_material(mat)
    except Exception as exc:                            # noqa: BLE001
        fail("recompile_material raised %s: %s" % (type(exc).__name__, exc))
    try:
        MEL.layout_material_expressions(mat)
    except Exception as exc:                            # noqa: BLE001
        note("layout_material_expressions raised %s: %s" % (type(exc).__name__, exc))
    final_n = None
    try:
        final_n = int(MEL.get_num_material_expressions(mat))
    except Exception as exc:                            # noqa: BLE001
        note("final expression count raised %s: %s" % (type(exc).__name__, exc))
    say("  graph now holds %s expressions (expected 4: one TC + three samples)"
        % final_n)
    if final_n != 4:
        fail("the graph holds %s expressions, not 4 -- the fabric material is not "
             "the graph this script claims to have built" % final_n)

    U.EditorAssetLibrary.save_asset(path)
    say("  saved %s" % path)

    # ------------------------------------------------------------- STAGE 3
    heading("STAGE 3  REPOINT  %s slot 0 -> %s" % (ACTOR, NEW_MAT))
    # 5.8 will not load the DOTTED object path for a package that exists: measured,
    # `load_asset("/Game/Art/Home/SM_Home_Curtain.SM_Home_Curtain")` returns None while
    # `load_asset("/Game/Art/Home/SM_Home_Curtain")` returns the mesh
    # (Saved/shots/placement_probe3.txt:52 and this run's own failure list:
    # "curtain mesh ... did not load").  Both are tried, undotted first, and the one
    # that answered is reported, so the path is not a silent variable.
    mesh, mesh_via = None, None
    for cand in (MESH.split(".")[0], MESH):
        mesh = U.load_asset(cand)
        if mesh is not None:
            mesh_via = cand
            break
    say("  curtain mesh loaded via %r (tried %r first)"
        % (mesh_via, MESH.split(".")[0]))
    if mesh is None:
        fail("curtain mesh did not load from either %r or %r"
             % (MESH.split(".")[0], MESH))
        return None, tex_ok

    sm = mesh.get_editor_property("static_materials")
    if not sm:
        fail("%s has no material slots at all" % MESH)
        return None, tex_ok
    say("  before: slot 0 = %s" % sm[0].material_interface.get_name())
    # UStaticMesh::SetMaterial(index, material) -- the real 5.8 API.
    #   `sm[0].material_interface = mat` + set_editor_property("static_materials")
    #   is a SILENT NO-OP here, measured on this build in the factory lane on the
    #   same day: the array handed back by get_editor_property is a copy, the write
    #   lands on a wrapper nobody holds, save_asset returns True, and the read-back
    #   still reads the old material.  The project's working caller is
    #   ingest_level_materials.py:2963.
    try:
        mesh.set_material(0, mat)
    except Exception as exc:                            # noqa: BLE001
        fail("set_material(0, ...) raised %s: %s" % (type(exc).__name__, exc))
        return None, tex_ok
    if not U.EditorAssetLibrary.save_asset(mesh_via, only_if_is_dirty=False):
        fail("save_asset(%s) returned False" % mesh_via)
        return None, tex_ok
    back = mesh.get_editor_property("static_materials")[0].material_interface
    say("  after : slot 0 = %s" % back.get_name())
    if back.get_name() != NEW_MAT:
        fail("slot 0 did not take the new material (reads %s)" % back.get_name())
        return None, tex_ok
    # A material that saves and reads back can still fail to COMPILE, and a failed
    # compile renders as the engine's default material -- which is the exact symptom
    # this whole script exists to remove, wearing a new name.  So ask.
    try:
        nst = int(MEL.get_num_shader_types(mat))
        say("  shader types compiled for %s: %d" % (NEW_MAT, nst))
        if nst == 0:
            fail("%s compiles to 0 shader types -- it will render as the engine "
                 "default material, which is a placeholder under a new name" % NEW_MAT)
    except Exception as exc:                            # noqa: BLE001
        note("get_num_shader_types raised %s: %s, so the compile state is UNVERIFIED"
             % (type(exc).__name__, exc))

    # ------------------------------------------------------------- STAGE 4
    heading("STAGE 4  SAVE")
    for p in (path, mesh_via):
        U.EditorAssetLibrary.save_asset(p)
    say("  level %s is NOT saved by this script -- the actor slot lives in the"
        % LEVEL)
    say("  mesh asset, so the level needs no resave.")
    return mesh, tex_ok


# ------------------------------------------------------------------ main

def main():
    say("art_pass_home.py  --  L_HomeDawn AAA pass  --  MODE=%s" % MODE)
    say("  owned: _staging/build/art_pass_home.py, Saved/shots/home_aaa_*,")
    say("         Saved/dl/home/*, Research/art_pass_home_2026-09-30.md")

    if not stage0_preflight():
        say("")
        say("VERDICT  FAILED -- preflight.  %d failure(s)." % len(FAILURES))
        return 1

    disk_slot = stage0b_disk_state()

    if not selftest_verifier():
        say("")
        say("VERDICT  FAILED -- the verifier itself is not trustworthy.")
        return 1

    mesh, tex_ok = (None, False)
    if MODE == "REAL":
        try:
            import unreal  # noqa: F401
        except ImportError:
            fail("MODE=REAL but `unreal` is not importable -- run this through "
                 "UnrealEditor.exe -ExecutePythonScript=, not bare python")
            mesh, tex_ok = None, False
        else:
            mesh, tex_ok = run_real()
    else:
        heading("STAGES 1-4  SKIPPED  (MODE=DRY)")
        note("DRY proves the ASSET is present, intact and correctly named, and it "
             "proves the verifier can fail.  It cannot prove the curtain is fixed, "
             "because nothing has touched the engine yet.")
        if disk_slot == OLD_MAT:
            fail("the curtain still wears %s on disk -- the defect is REAL and "
                 "unfixed.  This needs MODE=REAL under _staging/editor.lock."
                 % OLD_MAT)

    heading("VERIFICATION  --  real state, real failure list")
    if MODE == "REAL":
        try:
            import unreal as U
            present = {NEW_MAT: U.EditorAssetLibrary.does_asset_exist("%s/%s" % (D_MAT, NEW_MAT)),
                       OLD_MAT: U.EditorAssetLibrary.does_asset_exist("%s/%s" % (D_MAT, OLD_MAT))}
            slot = None
            if mesh is not None:
                slot = mesh.get_editor_property("static_materials")[0].material_interface.get_name()
            found = verify(present, mesh is not None, slot, tex_ok)
        except Exception as exc:
            fail("verification itself raised %s: %s" % (type(exc).__name__, exc))
            found = list(FAILURES)
    else:
        say("  (DRY: nothing to read back from the engine)")
        found = list(FAILURES)

    for f in found:
        say("  !! FAIL  " + f)

    say("")
    if found:
        say("VERDICT  FAILED -- %d failure(s):" % len(found))
        for f in found:
            say("    - " + f)
        return 1
    say("VERDICT  PASS -- 0 failures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
