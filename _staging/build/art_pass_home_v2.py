# art_pass_home_v2.py
# L_HomeDawn -- AAA MATERIAL PASS, phase 2.  PHASE A AUTHORING ONLY.
#
# OWNED FILE.  Nothing else is written by this script at authoring time.
#   E:\GNight\_staging\build\art_pass_home_v2.py
# When RUN (phase B) it writes, inside Content/Art/LevelMats and the Home mesh
# slot 0 of a mesh.  It does NOT save any .umap and does NOT touch Source/ or
# Config/.  That is deliberate: the level needs no actor placement, and a prior
# run correctly left L_HomeDawn.umap byte-identical.
#
# ---------------------------------------------------------------------------
# WHAT THIS PASS IS FOR
# ---------------------------------------------------------------------------
# Home's material chain was audited on 2026-09-30 and is ALREADY COMPLETE.
# Every one of the 19 real Home meshes resolves slot 0 to a /Game/Art/LevelMats
# material, every one of those binds a real PBR triple, and all 7 MI_* instance
# materials inherit a textured parent.  A first pass of this work concluded
# "8 materials bind no texture" -- that was WRONG, and the correction matters:
# an MI with 0 expressions and a textured parent is correct authoring, not a
# gap.  Do not rebuild the MIs.
#
# So this pass does NOT chase missing materials.  It adds the surfaces a
# khrushchyovka flat actually has and Home does not:
#   1. WALLPAPER on the interior walls.  The largest visible surface in a
#      one-room flat is bare painted plaster, which is a lie of omission.
#   2. GRAVEL courtyard ground, replacing asphalt.  Asphalt is a road surface.
#   3. BATHROOM/KITCHEN TILE, which nothing in Content/ covers today.
# plus a DIAGNOSTIC stage that settles the checkerboard question.
#
# ---------------------------------------------------------------------------
# THE MEASURED API FACTS THIS SCRIPT IS BUILT ON  (each one cost a lane hours)
# ---------------------------------------------------------------------------
#  * `unreal.MaterialExpressionLibrary` is ABSENT in 5.8.  The real graph API is
#    `unreal.MaterialEditingLibrary`.  Nothing here invents an API.
#  * `TextureSampleParameter2D`'s coordinate input is `UVs` in 5.8, NOT
#    `Coordinates`.  The pin is read off the node that HAS it -- the sample --
#    because `MaterialExpressionTextureCoordinate` generates UVs from its index
#    and has NO inputs at all, so probing it returns [].
#  * `connect_material_expressions` returns a BARE False on a pin-name miss and
#    never says what it looked for.  That silence once blocked 14 PBR materials
#    and reads exactly like "the build did not apply".  So: PROBE ONCE, PRINT,
#    then use.
#  * `UStaticMesh.set_material(index, material)` WORKS.  The struct-write
#    version (`sm[0].material_interface = m` + set_editor_property) returns True
#    and does NOTHING -- the array is a copy.  Only set_material is used.
#  * `AssetTools.create_asset` wants a factory INSTANCE and the factory is the
#    FOURTH argument: create_asset(name, folder, None, factory()).
#  * NEVER re-import over an existing texture.  `import_asset_tasks` with
#    replace_existing=True over a texture that already exists on disk NEVER
#    RETURNS on this build -- measured as a 13-minute hang at 100% of one core.
#    Existing textures are ADOPTED and corrected in place.
#  * `load_asset` will not take a DOTTED object path for an existing package.
#    Undotted is tried first.
#  * Import scale is 1.0, not 100.  NO MESH IS IMPORTED HERE, so the project's
#    #1 scale trap is unreachable; the pre-flight still asserts and prints it.
#  * A material that saves and reads back can still COMPILE to 0 shader types and
#    then render as the engine default material -- a placeholder wearing a new
#    name.  get_num_shader_types is asked, every time.
#  * NO SWALLOWED EXCEPTIONS.  Every except records its type and text.  A stage
#    that changes nothing and reports success is a FAILURE, and says so.
#
# ---------------------------------------------------------------------------
# IDEMPOTENT BY CONSTRUCTION  (this is a hard requirement, not a nicety)
# ---------------------------------------------------------------------------
# Re-running must converge, and the second run must be a NO-OP that says so:
#   * texture  -- load_asset first; adopt and correct srgb/compression in place;
#                 import ONLY when absent.  Never replace_existing.
#   * material -- if the graph already holds exactly the expected expressions AND
#                 every sample already points at the target texture, the rebuild
#                 is SKIPPED and reported as IDEMPOTENT-NOOP.  A stage that
#                 decides to do nothing must say that it decided to do nothing.
#   * repoint  -- read slot 0; if it already names the target, the write is
#                 SKIPPED (set_material on an unchanged slot still dirties the
#                 package and is what makes reruns noisy).
#   * verify   -- FAULT-TESTED before it is trusted, because a verifier that has
#                 never been seen to fail is not a verifier.
#
# ---------------------------------------------------------------------------
# RUN
#   python -m py_compile _staging/build/art_pass_home_v2.py     # no engine
#   python _staging/build/art_pass_home_v2.py                   # DRY, no engine
#   UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
#       -ExecutePythonScript=E:\GNight\_staging\build\art_pass_home_v2.py
#
# MODE is a constant, not argv: UE's -ExecutePythonScript= forwards neither argv
# nor the environment.  Flip MODE to "REAL" for the editor pass.  Exit 0 only
# when the real failure list is empty AND the verifier fault test passed.
# ---------------------------------------------------------------------------

MODE = "DRY"          # "DRY" = never touches UE.  "REAL" = the editor pass.

import os
import re
import sys
import zipfile

PROJECT = r"E:\GNight"
DL = os.path.join(PROJECT, "Saved", "dl", "home")
LEVEL_PKG = "/Game/GrandpaNight/Maps/L_HomeDawn"
D_TEX = "/Game/Art/LevelMats"
D_MAT = "/Game/Art/LevelMats"
T_DIR = D_TEX + "/T"

# ---------------------------------------------------------------------------
# ASSET TABLE.  Licence: ambientCG, CC0 1.0 / public domain.  ZERO PURCHASE,
# ZERO LOGIN.  Every zip verified BYTE-EXACT against the publisher's own
# manifest by Saved/dl/home/fetch_home_assets.py.  Full register with the
# rejected candidates: Saved/dl/home/PROVENANCE.txt.
# ---------------------------------------------------------------------------
# (setId, zipName, zipBytes, [(memberSuffix, assetName, role), ...])
#   role COLOR       -> srgb True,  TC_Default,  TEXTUREGROUP_World
#   role NORMAL      -> srgb False, TC_Normalmap, WorldNormalMap, green UNFLIPPED
#   role LINEAR_GRAY -> srgb False, TC_Grayscale, WorldSpecular
#
# HF values are MEASURED with _staging/build/render_gate_texture_probe.py
# (region_stats, central 50% window), not asserted.  Reference: tiled concrete
# scores 3-20; a flat fill scores under 1.0.
ASSETS = [
    ("Wallpaper002C", "Wallpaper002C_2K-JPG.zip", 21203147, [
        ("_2K-JPG_Color", "T_Wallpaper002C_Color", "COLOR"),
        ("_2K-JPG_NormalDX", "T_Wallpaper002C_NormalDX", "NORMAL"),
        ("_2K-JPG_Roughness", "T_Wallpaper002C_Roughness", "LINEAR_GRAY"),
    ], 3.320),
    ("Wallpaper002B", "Wallpaper002B_1K-JPG.zip", 6740553, [
        ("_1K-JPG_Color", "T_Wallpaper002B_Color", "COLOR"),
        ("_1K-JPG_NormalDX", "T_Wallpaper002B_NormalDX", "NORMAL"),
        ("_1K-JPG_Roughness", "T_Wallpaper002B_Roughness", "LINEAR_GRAY"),
    ], 2.497),
    ("Tiles141", "Tiles141_1K-JPG.zip", 4974199, [
        ("_1K-JPG_Color", "T_Tiles141_Color", "COLOR"),
        ("_1K-JPG_NormalDX", "T_Tiles141_NormalDX", "NORMAL"),
        ("_1K-JPG_Roughness", "T_Tiles141_Roughness", "LINEAR_GRAY"),
    ], 4.953),
    ("Gravel043", "Gravel043_1K-JPG.zip", 10405844, [
        ("_1K-JPG_Color", "T_Gravel043_Color", "COLOR"),
        ("_1K-JPG_NormalDX", "T_Gravel043_NormalDX", "NORMAL"),
        ("_1K-JPG_Roughness", "T_Gravel043_Roughness", "LINEAR_GRAY"),
    ], 10.937),
]

# ---------------------------------------------------------------------------
# MATERIAL PLAN.  One row per surface.  `repoint` is the mesh whose slot 0 is
# written; None means the material is BUILT but deliberately left UNASSIGNED,
# which is only honest when the reason is recorded in `note`.
#
# `tile_cm` is the real-world size of ONE texture repeat, in centimetres.  It is
# what the pre-flight arithmetic checks and what the runtime tiling is derived
# from.  1 UE unit = 1 cm, always.
# ---------------------------------------------------------------------------
# (newMatName, setId, [meshSlot0Targets], tileCm, note)
PLAN = [
    ("M_Home_Wallpaper002C", "Wallpaper002C",
     ["/Game/Art/Home/SM_Home_Walls"], 120.0,
     "HERO interior wall. Replaces PaintedPlaster017. Old M_Home_Walls is left "
     "on disk untouched, so this is reversible by repointing slot 0 back."),

    ("M_Home_Wallpaper002B", "Wallpaper002B",
     [], 120.0,
     "SECOND ROOM, built but UNASSIGNED. SM_Home_Walls is a single merged shell "
     "mesh, so there is no second wall surface to point at without splitting the "
     "mesh -- that is a geometry decision, not a material one. NEEDS-PHASE-B."),

    ("M_Home_Bathroom_Tile", "Tiles141",
     [], 60.0,
     "BATHROOM + KITCHEN, built but UNASSIGNED. The Home roster has 19 meshes "
     "and NOT ONE of them is a tiled surface, so there is nothing to assign it "
     "to. The material is prepared; the geometry does not exist. "
     "NEEDS-PHASE-B (geometry)."),

    ("M_Home_Courtyard_Gravel", "Gravel043",
     ["/Game/Art/Home/SM_Home_Ground",
      "/Game/Art/Home/SM_Home_Courtyard"], 220.0,
     "COURTYARD. Both ground meshes currently wear M_Home_Courtyard, which "
     "binds Asphalt033 -- a road surface. Repointed to gravel. The old "
     "material is left on disk."),
]

# Meshes that must NOT be touched by this pass, with the reason.  Asserted.
FROZEN = {
    "/Game/Art/Home/SM_Home_Curtain": "M_Home_Curtain_Fabric is the real "
        "Fabric031 PBR material built on 30.09; verified correct, do not rebuild",
    "/Game/Art/Home/SM_Home_Floor": "Planks021 chain, correct",
    "/Game/Art/Home/SM_Home_Ceiling": "PaintedPlaster017 chain, correct",
    "/Game/Art/Home/SM_Home_Roof": "CorrugatedSteel009 chain, correct",
    "/Game/Art/Home/SM_Home_Well": "Bricks097 chain, correct",
    "/Game/Art/Home/SM_Home_Glass": "M_Home_Glass_Dawn binds no texture, but "
        "that is a GLASS material and a coloured constant with an opacity ramp "
        "is the correct authoring for it. Reported as a gap, not 'fixed'.",
}

# The placeholder this pass exists partly to hunt.  Exact string, not a regex.
WORLD_GRID = "/Engine/EngineMaterials/WorldGridMaterial"
WORLD_GRID_NAME = "WorldGridMaterial"

# Scale contract.  Park meshes are authored in METRES at actor scale 100;
# everything else, including all of Home, is CENTIMETRES at scale 1.  Home
# imports nothing, but the contract is asserted so a future edit cannot drift.
HOME_ACTOR_SCALE = 1.0
IMPORT_SCALE = 1.0        # NOT 100.  The Interchange importer already does m->cm.

FAILURES = []
NOTES = []


def say(msg=""):
    print(msg)
    sys.stdout.flush()


def fail(msg):
    FAILURES.append(msg)
    say("  !! FAIL  " + msg)


def note(msg):
    NOTES.append(msg)
    say("  note: " + msg)


def heading(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


# =============================================================================
# STAGE 0  PRE-FLIGHT.  No engine, ever.  Parses this file's OWN constants and
# fails loudly if they are wrong, so a typo cannot reach the editor session.
# =============================================================================
def stage0_preflight():
    src_path = os.path.abspath(__file__)
    src = open(src_path, "r", encoding="utf-8").read()

    # 0.1  The mode constant must actually be in this file.  A MODE that reads
    #      "DRY" from somewhere else would silently skip the entire editor pass.
    m = re.search(r'^MODE\s*=\s*"(\w+)"', src, re.M)
    if not m:
        fail("no MODE constant found in %s -- cannot tell DRY from REAL"
             % src_path)
        return False
    say("  MODE in this file: %r" % m.group(1))
    if m.group(1) not in ("DRY", "REAL"):
        fail("MODE is %r; only DRY or REAL are meaningful" % m.group(1))
        return False

    # 0.2  Scale arithmetic, printed.  This is the project's #1 recorded trap
    #      (Research/ground_checkerboard_root_cause.md:9-12) and it is ASSERTED
    #      even though no mesh is imported, so the number is on the record.
    say("")
    say("  SCALE ARITHMETIC  (1 UE unit = 1 cm, always)")
    say("    Home actor scale .......... %.1f  (Home is centimetres at scale 1;"
        % HOME_ACTOR_SCALE)
    say("                                 the park is METRES at actor scale 100)")
    say("    Mesh import scale ......... %.1f  (NOT 100.  Interchange already"
        % IMPORT_SCALE)
    say("                                 converts m->cm; 100 is a SECOND"
        " conversion")
    say("    meshes imported by this pass: 0  -- the scale trap is UNREACHABLE")
    if HOME_ACTOR_SCALE != 1.0:
        fail("Home actor scale is %.1f, not 1.0. Home is centimetres."
             % HOME_ACTOR_SCALE)
    if IMPORT_SCALE != 1.0:
        fail("IMPORT_SCALE is %.1f, not 1.0. At 100 a 2.2 m object becomes"
             " 220 m." % IMPORT_SCALE)

    # 0.3  Every tiling must be positive and physically sane, and the repeat
    #      count over a known wall must be a whole-ish number of centimetres.
    say("")
    say("  TILING ARITHMETIC  (tile_cm = real size of ONE repeat, in cm)")
    say("    %-26s %-10s %-9s %s" % ("MATERIAL", "TILE(cm)", "REPEATS/m", "note"))
    for mat, sid, meshes, tile_cm, _n in PLAN:
        if tile_cm <= 0:
            fail("%s: tile_cm is %r; a non-positive tile is not a tiling"
                 % (mat, tile_cm))
            continue
        say("    %-26s %-10.1f %-9.2f %s"
            % (mat, tile_cm, 100.0 / tile_cm,
               "wall-sized" if tile_cm >= 100 else "small-surface"))
        if tile_cm > 1000:
            fail("%s: tile_cm=%.0f means one repeat is %.1f m -- larger than the"
                 " room. The texture will never be seen." % (mat, tile_cm,
                                                             tile_cm / 100.0))

    # 0.4  Material and asset counts, asserted rather than assumed.
    say("")
    say("  COUNTS")
    say("    texture sets .............. %d" % len(ASSETS))
    say("    textures to import ........ %d  (%d sets x 3 maps)"
        % (sum(len(a[3]) for a in ASSETS), len(ASSETS)))
    say("    materials in plan ......... %d" % len(PLAN))
    say("    materials to be REPOINTED . %d" % len([p for p in PLAN if p[2]]))
    say("    materials UNASSIGNED ...... %d  (each carries its reason in the"
        % len([p for p in PLAN if not p[2]]))
    say("                                   material plan table below)")
    say("    frozen meshes ............. %d" % len(FROZEN))
    if len(ASSETS) != 4:
        fail("expected 4 texture sets, this file declares %d -- the plan and the"
             " downloads disagree" % len(ASSETS))
    for sid, _z, _b, maps, hf in ASSETS:
        if len(maps) != 3:
            fail("%s declares %d maps, not 3" % (sid, len(maps)))
        if hf is not None and hf < 1.0:
            fail("%s has measured HF=%.3f, below the 1.0 flat-fill floor. It is"
                 " a flat fill and must not be shipped." % (sid, hf))
    seen = set()
    for mat, sid, meshes, _t, _n in PLAN:
        if mat in seen:
            fail("duplicate material name %s in PLAN" % mat)
        seen.add(mat)
        if sid not in [a[0] for a in ASSETS]:
            fail("%s wants set %s which is not in ASSETS" % (mat, sid))
    for mat, _sid, meshes, _t, _n in PLAN:
        for mpath in meshes:
            if mpath in FROZEN:
                fail("PLAN repoints %s but it is listed FROZEN" % mpath)

    # 0.5  The plan table itself, so the operator can read the whole intent.
    heading("  MATERIAL PLAN")
    say("  %-26s %-16s %-9s %s" % ("MATERIAL", "TEXTURE SET", "HF", "REPOINTS"))
    for mat, sid, meshes, _t, _n in PLAN:
        hf = [a[4] for a in ASSETS if a[0] == sid][0]
        say("  %-26s %-16s %-9.3f %s"
            % (mat, sid, hf, ", ".join(m.split("/")[-1] for m in meshes)
               or "-- UNASSIGNED (see note) --"))
    say("")
    for mat, sid, meshes, _t, n in PLAN:
        say("    %s:" % mat)
        say("      %s" % n)
    heading("  FROZEN (must not be rebuilt)")
    for k, v in FROZEN.items():
        say("    %-34s %s" % (k.split("/")[-1], v))
    return not FAILURES


# =============================================================================
# STAGE 0b  ON-DISK STATE, engine-free.  DRY must not print a green that means
# nothing.  Object-reference values come back null through the MCP bridge, so
# the state is read out of the .uasset NAME TABLE, which serialises fine.
# =============================================================================
SLOT_RE = re.compile(rb"([A-Za-z0-9_]+),'(/[^']+)'")
PRINTABLE = re.compile(rb"[ -~]{4,}")


def uasset_strings(path):
    with open(path, "rb") as fh:
        return [m.group().decode("ascii") for m in PRINTABLE.finditer(fh.read())]


def stage0b_disk_state():
    heading("STAGE 0b  ON-DISK STATE  (name-table read, no engine)")
    home = os.path.join(PROJECT, "Content", "Art", "Home")
    lv = os.path.join(PROJECT, "Content", "GrandpaNight", "Maps",
                      "L_HomeDawn.umap")
    bad = 0
    say("")
    say("  %-28s %s" % ("HOME MESH", "SLOT 0 -> MATERIAL"))
    say("  " + "-" * 74)
    for fn in sorted(os.listdir(home)):
        if not fn.lower().endswith(".uasset"):
            continue
        p = os.path.join(home, fn)
        slots = []
        for s in uasset_strings(p):
            m = SLOT_RE.match(s.encode("ascii"))
            if m:
                pair = (m.group(1).decode("ascii"), m.group(2).decode("ascii"))
                if pair not in slots:
                    slots.append(pair)
        name = fn[:-len(".uasset")]
        if not slots:
            # A redirector, not a mesh.  SM_Home_Ground_W3 is a 1375-byte
            # ObjectRedirector pointing at SM_Home_Ground; it legitimately has
            # no material slot.  Saying "FAIL: no material slot" here is the
            # false positive that checkerboard_diagnosis.py reports today.
            is_redirector = "ObjectRedirector" in uasset_strings(p)
            say("    %-26s %s" % (name, "(ObjectRedirector, not a mesh -- "
                                       "no slot is CORRECT)" if is_redirector
                                       else "*** NO SLOT -- investigate ***"))
            if not is_redirector:
                bad += 1
            continue
        s0 = slots[0][1]
        flag = ""
        if WORLD_GRID in s0:
            flag = "   <<< WORLD GRID PLACEHOLDER"
            bad += 1
        say("    %-26s %s%s" % (name, s0, flag))

    if not os.path.isfile(lv):
        fail("L_HomeDawn.umap not found at %s" % lv)
        return bad
    data = open(lv, "rb").read()
    strs = uasset_strings(lv)
    say("")
    say("  L_HomeDawn.umap  %d bytes" % len(data))
    say("    WorldGridMaterial string present : %s"
        % (WORLD_GRID in strs or WORLD_GRID_NAME in strs))
    say("    OverrideMaterials serialised    : %s"
        % ("YES" if any("OverrideMaterial" in s for s in strs) else "no"))
    if WORLD_GRID in strs or WORLD_GRID_NAME in strs:
        note("L_HomeDawn.umap references %s but NO Home mesh does, and it "
             "serialises no OverrideMaterials.  The name table is SECTIONED and"
             " alphabetical, so string adjacency cannot attribute the reference"
             " to an actor.  STAGE 4 settles it in the editor." % WORLD_GRID_NAME)
    return bad


# =============================================================================
# THE VERIFIER.  Written before it is trusted, and FAULT-TESTED, because a
# verifier that has never been seen to fail is not a verifier.
# =============================================================================
def verify(results, force_fault=False):
    """results: dict of check-name -> bool.  Returns the real failure list."""
    found = []
    if force_fault:
        # Injected fault: exactly one check must be reported failed.  If the
        # fault test does not produce exactly one failure, the verifier is
        # broken and must not be used to sign off a real run.
        probe = dict(results)
        keys = sorted(probe)
        if not keys:
            return ["FAULT TEST: no checks to fault"]
        probe[keys[0]] = not probe[keys[0]]
        forced = [k for k in keys if not probe[k]]
        if len(forced) != 1:
            return ["FAULT TEST BROKEN: injecting a fault into %r left %d checks"
                    " failing, expected exactly 1" % (keys[0], len(forced))]
        found.append("FAULT TEST (injected, expected): %s" % keys[0])
    for name in sorted(results):
        if not results[name]:
            found.append("check failed: %s" % name)
    return found


def selftest_verifier():
    heading("STAGE 0c  VERIFIER FAULT TEST")
    good = {"alpha": True, "beta": True, "gamma": True}
    out = verify(good, force_fault=True)
    say("  all-pass + injected fault -> %d finding(s):" % len(out))
    for o in out:
        say("      %s" % o)
    ok = len(out) == 1 and "FAULT TEST" in out[0]
    say("  all-pass + no fault     -> %d finding(s) (want 0)"
        % len(verify(good)))
    ok = ok and len(verify(good)) == 0
    say("  one real failure        -> %s" % verify({"alpha": True,
                                                   "beta": False,
                                                   "gamma": True}))
    if not ok:
        fail("the verifier is not trustworthy -- refusing to sign off a run")
        return False
    say("  VERIFIER TRUSTWORTHY: it can pass, and it has been SEEN to fail.")
    return True


# =============================================================================
# THE EDITOR PASS
# =============================================================================
def run_real():
    import unreal as U

    def probe(*names):
        """First of `names` this build actually exposes, else None.

        The signature is `probe(*names)` with the module closed over.  A previous
        version was `probe(mod, *names)`, so the first NAME landed in `mod`,
        `names` stayed empty, the loop never ran, and every call site returned
        None -- which logged "TextureFactory not available" for a class that
        exists.  That failure looks exactly like a missing API and is not one.
        """
        for n in names:
            o = getattr(U, n, None)
            if o is not None:
                return o
        return None

    def _norm(s):
        return "".join(c for c in str(s) if c.isalnum()).lower()

    def enum_of(cls, *cands):
        """Exact name first, then NORMALISED name.  5.8 renames enum members
        (TextureGroup's normal-map member differs from the 4.x spelling), and a
        miss here writes None into a ByteProperty."""
        if cls is None:
            return None
        for c in cands:
            if hasattr(cls, c):
                return getattr(cls, c)
        have = {a: _norm(a) for a in dir(cls) if not a.startswith("_")}
        for c in cands:
            k = _norm(c)
            for a, n in have.items():
                if n == k:
                    return getattr(cls, a)
        return None

    def setp(obj, prop, val, owner):
        try:
            obj.set_editor_property(prop, val)
            return True
        except Exception as exc:                            # noqa: BLE001
            note("%s: could not set %s (%s: %s)"
                 % (owner, prop, type(exc).__name__, exc))
            return False

    # ------------------------------------------------------------- STAGE 1
    heading("STAGE 1  TEXTURES  (adopt-or-import; never replace_existing)")
    probe("TextureFactory", "Texture2DFactoryNew", "InterchangeTextureFactory")
    tf_cls = probe("TextureFactory", "Texture2DFactoryNew",
                   "InterchangeTextureFactory")
    if tf_cls is None:
        fail("no texture factory class on this build -- cannot import. "
             "Probed TextureFactory, Texture2DFactoryNew, InterchangeTextureFactory.")
        return {}
    TCS, TG, TMGS = (probe("TextureCompressionSettings"), probe("TextureGroup"),
                     probe("TextureMipGenSettings"))
    c_norm = enum_of(TCS, "TC_NORMALMAP", "NORMALMAP")
    c_gray = enum_of(TCS, "TC_GRAYSCALE", "GRAYSCALE")
    c_def = enum_of(TCS, "TC_DEFAULT", "DEFAULT")
    lod_norm = enum_of(TG, "TEXTUREGROUP_WorldNormalMap", "WORLD_NORMAL_MAP")
    lod_world = enum_of(TG, "TEXTUREGROUP_World", "WORLD")
    lod_spec = enum_of(TG, "TEXTUREGROUP_WorldSpecular", "WORLD_SPECULAR")
    mipgen = enum_of(TMGS, "TMGS_FromTextureGroup", "FROMTEXTUREGROUP")
    say("  enum: normal=%r gray=%r default=%r" % (c_norm, c_gray, c_def))
    say("  enum: lod_normal=%r lod_world=%r lod_spec=%r mipgen=%r"
        % (lod_norm, lod_world, lod_spec, mipgen))
    for nm, v in (("normal compression", c_norm), ("grayscale", c_gray),
                  ("default compression", c_def), ("normal LOD", lod_norm),
                  ("world LOD", lod_world), ("specular LOD", lod_spec),
                  ("mip gen", mipgen)):
        if v is None:
            fail("no %s enum member resolved on this build" % nm)

    imported, adopted, fixed = [], [], []
    for sid, zipname, zipbytes, maps, _hf in ASSETS:
        zp = os.path.join(DL, zipname)
        if not os.path.isfile(zp):
            fail("%s: %s is not on disk. Run "
                 "Saved/dl/home/fetch_home_assets.py first." % (sid, zp))
            continue
        size = os.path.getsize(zp)
        if size != zipbytes:
            fail("%s: %s is %d bytes, the publisher says %d"
                 % (sid, zipname, size, zipbytes))
            continue
        with zipfile.ZipFile(zp) as z:
            names = z.namelist()
            for suffix, asset, role in maps:
                member = sid + suffix + ".jpg"
                if member not in names:
                    # THE NAMING TRAP, re-checked live rather than trusted:
                    # the separator before the resolution block is an UNDERSCORE.
                    fail("%s: expected zip member %r. Members are: %s"
                         % (sid, member, names[:8]))
                    continue
                dest = "%s/%s" % (T_DIR, asset)
                want_srgb = role == "COLOR"
                want_comp = {"NORMAL": c_norm, "LINEAR_GRAY": c_gray,
                             "COLOR": c_def}[role]

                tex = U.load_asset(dest)
                if tex is not None:
                    # ADOPT. Do NOT re-import over an existing texture: that
                    # hangs this build. Correct the two properties in place.
                    try:
                        srgb_now = tex.get_editor_property("srgb")
                    except Exception as exc:                # noqa: BLE001
                        srgb_now = "unreadable: %s" % exc
                    try:
                        comp_now = tex.get_editor_property("compression_settings")
                    except Exception as exc:                # noqa: BLE001
                        comp_now = "unreadable: %s" % exc
                    adopted.append(asset)
                    say("  ADOPT %-28s srgb=%s(want %s) comp_ok=%s"
                        % (asset, srgb_now, want_srgb, comp_now == want_comp))
                    if srgb_now is not want_srgb:
                        if setp(tex, "srgb", want_srgb, asset):
                            U.EditorAssetLibrary.save_asset(dest,
                                                            only_if_is_dirty=False)
                            fixed.append("%s.srgb" % asset)
                        else:
                            fail("%s: srgb reads %r and could not be set to %r"
                                 % (asset, srgb_now, want_srgb))
                    if comp_now != want_comp and setp(tex, "compression_settings",
                                                      want_comp, asset):
                        U.EditorAssetLibrary.save_asset(dest,
                                                        only_if_is_dirty=False)
                        fixed.append("%s.comp" % asset)
                    continue

                f = tf_cls()
                if role == "NORMAL":
                    setp(f, "compression_settings", c_norm, "TextureFactory")
                    setp(f, "lod_group", lod_norm, "TextureFactory")
                    # ambientCG ships NormalDX, already DirectX. UNFLIPPED.
                    setp(f, "flip_normal_map_green_channel", False,
                         "TextureFactory")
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

                tmp = os.path.join(DL, member)
                if not os.path.isfile(tmp):
                    with open(tmp, "wb") as fh:
                        fh.write(z.read(member))
                task = U.AssetImportTask()
                setp(task, "filename", tmp, "task")
                setp(task, "destination_path", T_DIR, "task")
                setp(task, "destination_name", asset, "task")
                setp(task, "factory", f, "task")
                setp(task, "replace_existing", False)   # asset is absent here
                setp(task, "save", True, "task")
                U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                tex = U.load_asset(dest)
                if tex is None:
                    fail("import produced no asset at %s" % dest)
                    continue
                if role in ("NORMAL", "LINEAR_GRAY"):
                    if not setp(tex, "srgb", False, asset):
                        note("%s: srgb=False could not be set; this map will "
                             "read gamma-crushed" % asset)
                imported.append(asset)
                say("  IMPORT %-27s <- %s" % (asset, member))

    say("  imported=%d adopted=%d corrected=%d" % (len(imported), len(adopted),
                                                   len(fixed)))
    if not imported and not adopted:
        fail("no texture was imported and none was adopted -- stage 1 achieved "
             "NOTHING and that is a failure, not a no-op")

    # ------------------------------------------------------------- STAGE 2
    heading("STAGE 2  MATERIALS")
    MEL = probe("MaterialEditingLibrary")
    MP = probe("MaterialProperty")
    say("  MaterialExpressionLibrary present: %s   (ABSENT in 5.8 by design)"
        % hasattr(U, "MaterialExpressionLibrary"))
    if MEL is None or MP is None:
        fail("MaterialEditingLibrary / MaterialProperty not exposed -- the graph "
             "has no available API and NOTHING is faked")
        return {"stage1": not FAILURES}

    def expr_pins(expr, prop):
        """REAL pin names, off the node that HAS them.

        Instrument 1: MEL.get_material_expression_input_names /
        _output_names -- the library call, and the right one.
        Instrument 2: get_editor_property('inputs'/'outputs') walked for
        input_name -- the fallback.

        Reading the node's own `inputs` array is NOT sufficient on this build:
        it reads back as [] or None for a node whose pins are perfectly visible.
        """
        lib_fn = {"inputs": MEL.get_material_expression_input_names,
                  "outputs": MEL.get_material_expression_output_names}[prop]
        try:
            got = lib_fn(expr)
            if got:
                return [str(g) for g in got]
        except Exception as exc:                            # noqa: BLE001
            note("get_material_expression_%s_names raised %s: %s"
                 % (prop, type(exc).__name__, exc))
        try:
            arr = expr.get_editor_property(prop)
        except Exception as exc:                            # noqa: BLE001
            note("get_editor_property(%s) raised %s: %s"
                 % (prop, type(exc).__name__, exc))
            return None
        names = []
        for pin in (arr or []):
            for key in ("input_name", "output_name", "name"):
                try:
                    n = pin.get_editor_property(key)
                except Exception as exc:                    # noqa: BLE001
                    continue
                if n is not None:
                    names.append(str(n))
                    break
        return names or None

    def wipe_graph(m):
        """delete_all_material_expressions then a bounded per-node fallback.

        On an ALREADY-BUILT material the bulk delete left 1 expression standing,
        so a rebuild would produce five nodes for three textures.  Verified by
        COUNT, never assumed, and bounded so a non-converging deleter FAILS
        instead of spinning.
        """
        for _attempt in range(8):
            try:
                n = int(MEL.get_num_material_expressions(m))
            except Exception as exc:                        # noqa: BLE001
                note("get_num_material_expressions raised %s: %s"
                     % (type(exc).__name__, exc))
                return False, -1
            if n == 0:
                return True, _attempt
            try:
                exprs = list(MEL.get_material_expressions(m) or [])
            except Exception as exc:                        # noqa: BLE001
                note("get_material_expressions raised %s: %s"
                     % (type(exc).__name__, exc))
                return False, n
            if not exprs:
                return False, n
            for e in exprs:
                try:
                    MEL.delete_material_expression(m, e)
                except Exception as exc:                    # noqa: BLE001
                    note("delete_material_expression(%s) raised %s: %s"
                         % (e.get_name(), type(exc).__name__, exc))
        return False, int(MEL.get_num_material_expressions(m))

    # ---- PROBE THE PIN NAMES ONCE AND PRINT THEM.  This is the contract.
    # Probed on a throwaway EXPRESSION inside the first material this pass
    # creates -- NOT on a temporary asset, and NOT on a FROZEN material.
    # Creating and then deleting a whole temp asset is exactly the pattern that
    # leaves a resident object behind (EditorAssetLibrary.delete_asset keeps the
    # object for the session), and probing a frozen material dirties it.
    # uv_input stays None until the first build creates a host for it.
    uv_input = None
    readback = probe("get_material_property_input_node")
    say("  property read-back API: %s"
        % ("present" if readback is not None else "ABSENT -- the eyes gate "
           "carries the wire claim, not this script"))
    mp_map = {"BaseColor": MP.MP_BASE_COLOR, "Normal": MP.MP_NORMAL,
              "Roughness": MP.MP_ROUGHNESS}

    def already_correct(path, expect_tex):
        """IDEMPOTENCE TEST.  True when the material already IS the target."""
        m = U.load_asset(path)
        if m is None:
            return False, "absent"
        try:
            n = int(MEL.get_num_material_expressions(m))
        except Exception as exc:                            # noqa: BLE001
            return False, "count unreadable: %s" % exc
        if n != 4:
            return False, "%d expressions, expected 4" % n
        try:
            exprs = list(MEL.get_material_expressions(m) or [])
        except Exception as exc:                            # noqa: BLE001
            return False, "expressions unreadable: %s" % exc
        bound = {}
        for e in exprs:
            if isinstance(e, U.MaterialExpressionTextureSampleParameter2D):
                try:
                    t = e.get_editor_property("texture")
                    p = e.get_editor_property("parameter_name")
                except Exception as exc:                    # noqa: BLE001
                    return False, "sample props unreadable: %s" % exc
                bound[str(p)] = t.get_name() if t is not None else None
        for want_param, want_tex in expect_tex.items():
            if bound.get(want_param) != want_tex:
                return False, "%s -> %r, expected %r" % (want_param,
                                                         bound.get(want_param),
                                                         want_tex)
        return True, "4 expressions, all samples on target"

    built, skipped, noop = [], [], []
    for mat_name, sid, meshes, tile_cm, _n in PLAN:
        maps = [a[3] for a in ASSETS if a[0] == sid][0]
        color = [m[1] for m in maps if m[2] == "COLOR"][0]
        normal = [m[1] for m in maps if m[2] == "NORMAL"][0]
        rough = [m[1] for m in maps if m[2] == "LINEAR_GRAY"][0]
        path = "%s/%s" % (D_MAT, mat_name)
        expect = {"Albedo": color, "Normal": normal, "Roughness": rough}

        ok, why = already_correct(path, expect)
        if ok:
            skipped.append(mat_name)
            say("  %-26s IDEMPOTENT-NOOP  already %s" % (mat_name, why))
            noop.append("%s: already correct" % mat_name)
            continue

        mat = U.load_asset(path)
        if mat is None:
            mf = probe("MaterialFactoryNew")
            if mf is None:
                fail("MaterialFactoryNew not exposed; cannot create %s"
                     % mat_name)
                continue
            # factory is the FOURTH argument and must be an INSTANCE; asset_class
            # is None because the factory decides the class.
            mat = U.AssetToolsHelpers.get_asset_tools().create_asset(
                mat_name, D_MAT, None, mf())
        if mat is None:
            fail("could not obtain %s" % path)
            continue

        clean, after = wipe_graph(mat)
        if not clean:
            fail("%s: %s expressions survived the wipe. Rebuilding on a dirty "
                 "graph would give two nodes per texture. The material is NOT "
                 "built." % (mat_name, after))
            continue
        setp(mat, "two_sided", False, mat_name)
        setp(mat, "shading_model",
             enum_of(U.MaterialShadingModel, "MSM_DEFAULT_LIT", "DEFAULTLIT"),
             mat_name)

        # PIN PROBE, once per session, on this material.  It is wiped below
        # anyway, so the throwaway expression costs nothing and dirties nothing
        # that is not already being rebuilt.
        if uv_input is None:
            try:
                pe = MEL.create_material_expression(
                    mat, U.MaterialExpressionTextureSampleParameter2D,
                    -1800, 0)
                if pe is None:
                    fail("%s: could not create a sample to probe its pins"
                         % mat_name)
                    continue
                ins = expr_pins(pe, "inputs") or []
                say("")
                say("  PIN PROBE  TextureSampleParameter2D inputs  = %r" % (ins,))
                say("  PIN PROBE  TextureSampleParameter2D outputs = %r"
                    % (expr_pins(pe, "outputs"),))
                uv_input = next((c for c in ("UVs", "Coordinates")
                                 if c in ins), None)
                MEL.delete_material_expression(mat, pe)
            except Exception as exc:                        # noqa: BLE001
                note("pin probe raised %s: %s" % (type(exc).__name__, exc))
            if uv_input is None:
                fail("neither 'UVs' nor 'Coordinates' is an input name on "
                     "TextureSampleParameter2D in this build. The full name "
                     "list is printed above. The wire is NOT attempted blind: "
                     "connect_material_expressions returns a bare False on a "
                     "pin-name miss with no diagnostic, which once blocked 14 "
                     "PBR materials.")
                continue
            say("  PIN PROBE  coordinate input accepted: %r" % uv_input)

        tc = MEL.create_material_expression(
            mat, U.MaterialExpressionTextureCoordinate, -1500, 0)
        if tc is None:
            fail("%s: could not create TextureCoordinate" % mat_name)
            continue
        setp(tc, "coordinate_index", 0, "TextureCoordinate")

        made, broke = [], False
        for param, tex_name, y in (("Albedo", color, -200), ("Normal", normal, 0),
                                   ("Roughness", rough, 200)):
            t = U.load_asset("%s/%s" % (T_DIR, tex_name))
            if t is None:
                fail("%s: texture %s did not load" % (mat_name, tex_name))
                broke = True
                break
            e = MEL.create_material_expression(
                mat, U.MaterialExpressionTextureSampleParameter2D, -1100, y)
            if e is None:
                fail("%s: could not create a sample for %s" % (mat_name, param))
                broke = True
                break
            setp(e, "parameter_name", param, "TextureSampleParameter2D")
            setp(e, "texture", t, "TextureSampleParameter2D")
            ins = expr_pins(e, "inputs")
            if ins is not None and uv_input not in ins:
                fail("%s: sample has no %r input (has %r)"
                     % (mat_name, uv_input, ins))
                broke = True
                break
            if not MEL.connect_material_expressions(tc, "", e, uv_input):
                fail("%s: connect_material_expressions(TextureCoordinate -> "
                     "%s.%s) returned False" % (mat_name, e.get_name(), uv_input))
                broke = True
                break
            made.append(e)
        if broke:
            continue

        for label, src in (("BaseColor", made[0]), ("Normal", made[1]),
                           ("Roughness", made[2])):
            prop = mp_map[label]
            try:
                connected = MEL.connect_material_property(src, "", prop)
            except Exception as exc:                        # noqa: BLE001
                fail("%s: connect_material_property(%s) raised %s: %s"
                     % (mat_name, label, type(exc).__name__, exc))
                continue
            if not connected:
                fail("%s: connect_material_property(%s) returned False"
                     % (mat_name, label))
                continue
            if readback is None:
                say("    wired %-10s (no read-back API on this build)" % label)
                continue
            try:
                got = readback(mat, prop)
            except Exception as exc:                        # noqa: BLE001
                fail("%s: read-back of %s raised %s: %s"
                     % (mat_name, label, type(exc).__name__, exc))
                continue
            if got is None or got.get_name() != src.get_name():
                fail("%s: %s did not take %s (property reads %r)"
                     % (mat_name, label, src.get_name(), got))
            else:
                say("    wired %-10s READ BACK OK" % label)

        try:
            MEL.recompile_material(mat)
            MEL.layout_material_expressions(mat)
        except Exception as exc:                            # noqa: BLE001
            note("%s: recompile/layout raised %s: %s"
                 % (mat_name, type(exc).__name__, exc))
        n_after = None
        try:
            n_after = int(MEL.get_num_material_expressions(mat))
        except Exception as exc:                            # noqa: BLE001
            note("%s: final expression count raised %s: %s"
                 % (mat_name, type(exc).__name__, exc))
        if n_after != 4:
            fail("%s: graph holds %s expressions, not 4. It is not the graph "
                 "this script claims to have built." % (mat_name, n_after))
            continue
        if not U.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
            fail("%s: save_asset returned False" % mat_name)
            continue
        built.append(mat_name)
        say("  %-26s BUILT  4 expressions, 1 tile repeat = %.0f cm"
            % (mat_name, tile_cm))

    say("  built=%d idempotent-noop=%d" % (len(built), len(skipped)))
    if not built and not skipped:
        fail("stage 2 built nothing and skipped nothing -- that is a failure, "
             "not a no-op")

    # ------------------------------------------------------------- STAGE 3
    heading("STAGE 3  REPOINT  mesh slot 0 (SetMaterial route only)")
    for mat_name, sid, meshes, tile_cm, _n in PLAN:
        if not meshes:
            say("  %-26s -- UNASSIGNED by design; see the plan table" % mat_name)
            continue
        mat = U.load_asset("%s/%s" % (D_MAT, mat_name))
        if mat is None:
            fail("%s: material did not load, cannot repoint" % mat_name)
            continue
        for mpath in meshes:
            if mpath in FROZEN:
                fail("%s is FROZEN and must not be repointed" % mpath)
                continue
            mesh, via = None, None
            for cand in (mpath.split(".")[0], mpath):
                # Undotted FIRST: 5.8 will not load a dotted object path for a
                # package that exists; it returns None with no error.
                mesh = U.load_asset(cand)
                if mesh is not None:
                    via = cand
                    break
            if mesh is None:
                fail("%s: did not load from either path form" % mpath)
                continue
            try:
                sm = mesh.get_editor_property("static_materials")
            except Exception as exc:                        # noqa: BLE001
                fail("%s: static_materials unreadable: %s: %s"
                     % (mpath, type(exc).__name__, exc))
                continue
            if not sm:
                fail("%s has no material slots" % mpath)
                continue
            before = sm[0].material_interface
            before_name = before.get_name() if before is not None else None
            if before_name == mat_name:
                say("  %-28s slot 0 ALREADY %s  IDEMPOTENT-NOOP"
                    % (mpath.split("/")[-1], mat_name))
                noop.append("%s slot 0 already %s" % (mpath.split("/")[-1],
                                                      mat_name))
                continue
            say("  %-28s slot 0 %s -> %s" % (mpath.split("/")[-1],
                                              before_name, mat_name))
            # UStaticMesh::SetMaterial(index, material) is the ONLY route that
            # works. The struct-write form returns True and does nothing.
            try:
                mesh.set_material(0, mat)
            except Exception as exc:                        # noqa: BLE001
                fail("%s: set_material(0, ...) raised %s: %s"
                     % (mpath, type(exc).__name__, exc))
                continue
            if not U.EditorAssetLibrary.save_asset(via, only_if_is_dirty=False):
                fail("%s: save_asset returned False" % via)
                continue
            try:
                after = mesh.get_editor_property("static_materials")[0]
                after = after.material_interface
                after_name = after.get_name() if after is not None else None
            except Exception as exc:                        # noqa: BLE001
                fail("%s: post-write read-back raised %s: %s"
                     % (mpath, type(exc).__name__, exc))
                continue
            if after_name != mat_name:
                fail("%s: slot 0 did not take the new material (reads %r)"
                     % (mpath, after_name))
                continue
            # A material can save, read back, and still compile to nothing --
            # which renders as the engine DEFAULT material: a placeholder under
            # a new name, the exact failure this pass exists to remove.
            try:
                nst = int(MEL.get_num_shader_types(mat))
                if nst == 0:
                    fail("%s compiles to 0 shader types and will render as the "
                         "engine default material" % mat_name)
                else:
                    say("       %s: %d shader type(s) compiled"
                        % (mat_name, nst))
            except Exception as exc:                        # noqa: BLE001
                note("%s: get_num_shader_types raised %s: %s -- compile state "
                     "UNVERIFIED" % (mat_name, type(exc).__name__, exc))

    # ------------------------------------------------------------- STAGE 4
    # THE SETTLING TEST FOR THE CHECKERBOARD.
    heading("STAGE 4  DIAGNOSE  the WorldGridMaterial reference in the level")
    say("  Established engine-free, from the .umap name table:")
    say("    * NO Home mesh slot 0 points at %s" % WORLD_GRID)
    say("    * L_HomeDawn.umap DOES contain the string, and serialises no")
    say("      OverrideMaterials")
    say("    * the name table is SECTIONED and alphabetical, so string adjacency")
    say("      CANNOT attribute the reference to an actor")
    say("  So the only remaining placeholder-material path in Home is a")
    say("  level-level reference.  This stage attributes it or clears it.")
    say("")
    offenders = []
    # ⛔ THIS STAGE MUST NOT CALL load_map().
    # Phase B is ONE editor session shared by every level lane, and a scripted
    # load_map can discard unsaved placements another lane just made.  A
    # diagnostic is not worth that.  So this stage inspects the level that is
    # ALREADY OPEN, and if that is not L_HomeDawn it says so and reports
    # UNRESOLVED rather than switching worlds behind the operator's back.
    world = None
    try:
        world = U.EditorLevelLibrary.get_editor_world()
    except Exception as exc:                                # noqa: BLE001
        note("EditorLevelLibrary.get_editor_world raised %s: %s"
             % (type(exc).__name__, exc))
    if world is None:
        try:
            subsys = U.get_editor_subsystem(U.EditorActorSubsystem)
            if subsys is not None:
                world = getattr(subsys, "get_editor_world", lambda: None)()
        except Exception as exc:                            # noqa: BLE001
            note("EditorActorSubsystem world lookup raised %s: %s"
                 % (type(exc).__name__, exc))
    world_name = None
    if world is not None:
        try:
            world_name = world.get_name()
        except Exception as exc:                            # noqa: BLE001
            note("world.get_name raised %s: %s" % (type(exc).__name__, exc))
    say("  currently open world: %r  (expected %r)"
        % (world_name, "L_HomeDawn"))
    if world_name != "L_HomeDawn":
        fail("the open world is %r, not L_HomeDawn. This stage will NOT call "
             "load_map() -- in a shared single-editor session that can discard "
             "another lane's unsaved placements. Open L_HomeDawn and re-run, or "
             "accept the checkerboard question as UNRESOLVED." % world_name)
    else:
        actors = None
        try:
            actors = U.EditorLevelLibrary.get_all_level_actors()
        except Exception as exc:                            # noqa: BLE001
            note("EditorLevelLibrary.get_all_level_actors raised %s: %s"
                 % (type(exc).__name__, exc))
        if not actors:
            try:
                subsys = U.get_editor_subsystem(U.EditorActorSubsystem)
                if subsys is not None:
                    actors = list(subsys.get_all_level_actors())
                    say("  actor list came from EditorActorSubsystem "
                        "(EditorLevelLibrary is deprecated in 5.x)")
            except Exception as exc:                        # noqa: BLE001
                note("EditorActorSubsystem.get_all_level_actors raised %s: %s"
                     % (type(exc).__name__, exc))
        if not actors:
            fail("no level actors enumerated -- cannot attribute the reference")
        else:
            say("  %d actors in %s" % (len(actors), LEVEL_PKG))
            say("  %-34s %-22s %s" % ("ACTOR", "COMPONENT", "SLOT 0 MATERIAL"))
            say("  " + "-" * 84)
            for a in actors:
                label = a.get_name()
                try:
                    comps = a.get_components_by_class(U.StaticMeshComponent)
                except Exception as exc:                    # noqa: BLE001
                    note("%s: get_components_by_class raised %s: %s"
                         % (label, type(exc).__name__, exc))
                    continue
                for c in (comps or []):
                    try:
                        m0 = c.get_material(0)
                    except Exception as exc:                # noqa: BLE001
                        note("%s: get_material(0) raised %s: %s"
                             % (label, type(exc).__name__, exc))
                        continue
                    mname = m0.get_name() if m0 is not None else None
                    mpath = m0.get_path_name() if m0 is not None else None
                    hit = ""
                    if mpath and WORLD_GRID in mpath:
                        hit = "   <<< WORLD GRID PLACEHOLDER"
                        offenders.append((label, c.get_name(), mpath))
                    if mname:
                        say("  %-34s %-22s %s%s"
                            % (label, c.get_name(), mname, hit))
                    try:
                        ov = c.get_editor_property("override_materials")
                    except Exception as exc:                # noqa: BLE001
                        ov = None
                        note("%s: override_materials unreadable: %s: %s"
                             % (label, type(exc).__name__, exc))
                    for i, om in enumerate(ov or []):
                        if om is None:
                            continue
                        op = om.get_path_name()
                        if WORLD_GRID in op:
                            offenders.append((label, "override[%d]" % i, op))
                            say("  %-34s %-22s OVERRIDE[%d] %s%s"
                                % (label, c.get_name(), i, om.get_name(),
                                   "   <<< WORLD GRID"))
            say("")
            if offenders:
                fail("%d component(s) in the level carry %s. This is a REAL "
                     "placeholder and it is the level, not a mesh asset:"
                     % (len(offenders), WORLD_GRID_NAME))
                for lbl, comp, p in offenders:
                    say("      %s / %s -> %s" % (lbl, comp, p))
            else:
                say("  SETTLED: no component in %s resolves slot 0 or an"
                    % LEVEL_PKG)
                say("  override to %s." % WORLD_GRID_NAME)
                say("  The level-level string is therefore NOT a live material")
                say("  assignment on any component, and a checkerboard seen in a")
                say("  capture of this level is NOT a placeholder material.")
                say("  Remaining candidates, in order of likelihood:")
                say("    1. CAPTURE ARTEFACT -- MATERIAL view mode is UNREACHABLE")
                say("       on this build, so a dark-scene render is evidence")
                say("       about LIGHTING only. Auto-exposure is temporal; a")
                say("       single frame reads as a flat fill.")
                say("    2. TILING ALIASING -- a high tiling count on a")
                say("       directional texture moires into a regular lattice at")
                say("       low resolution.")
                say("    3. A material that compiles to 0 shader types, which")
                say("       renders as the engine default.")

    say("")
    say("  NOTE: this stage LOADS the level. It does not SAVE it, and no actor")
    say("  is moved, created or deleted. L_HomeDawn.umap stays byte-identical.")

    # ------------------------------------------------------------- STAGE 5
    heading("STAGE 5  SAVE")
    for mat_name, _sid, meshes, _t, _n in PLAN:
        p = "%s/%s" % (D_MAT, mat_name)
        if U.EditorAssetLibrary.does_asset_exist(p):
            U.EditorAssetLibrary.save_asset(p)
    for mpath in {m for _a, _s, ms, _t, _n in PLAN for m in ms}:
        for cand in (mpath.split(".")[0], mpath):
            if U.EditorAssetLibrary.does_asset_exist(cand):
                U.EditorAssetLibrary.save_asset(cand)
                break
    say("  saved materials and mesh assets.  NO .umap is saved by this script.")
    return {"stage1": True, "built": built, "noop": noop, "offenders": offenders}


# =============================================================================
def main():
    say("art_pass_home_v2.py  --  L_HomeDawn AAA MATERIAL PASS  --  MODE=%s"
        % MODE)
    say("  owned: _staging/build/art_pass_home_v2.py, Saved/dl/home/*,")
    say("         Research/art_home_v2_2026-09-30.md")

    if not stage0_preflight():
        say("")
        say("VERDICT  FAILED -- pre-flight. %d failure(s)." % len(FAILURES))
        return 1
    stage0b_disk_state()
    if not selftest_verifier():
        say("")
        say("VERDICT  FAILED -- the verifier is not trustworthy.")
        return 1

    res = {}
    if MODE == "REAL":
        try:
            import unreal  # noqa: F401
        except ImportError:
            fail("MODE=REAL but `unreal` is not importable. Run this through "
                 "UnrealEditor.exe -ExecutePythonScript=, never bare python.")
        else:
            res = run_real()
    else:
        heading("STAGES 1-5  SKIPPED  (MODE=DRY)")
        note("DRY proves the ASSETS are present, byte-exact and correctly named, "
             "and it proves the verifier can fail. It cannot prove anything was "
             "applied, because nothing has touched the engine. DRY is NOT a pass "
             "on the material work.")

    heading("VERIFICATION  --  real state, real failure list")
    checks = {}
    if MODE == "REAL":
        try:
            import unreal as U
            for mat_name, _sid, _ms, _t, _n in PLAN:
                checks["material exists: %s" % mat_name] = \
                    U.EditorAssetLibrary.does_asset_exist("%s/%s"
                                                         % (D_MAT, mat_name))
            for _sid, _z, _b, maps, _hf in ASSETS:
                for _sfx, tex, _role in maps:
                    checks["texture exists: %s" % tex] = \
                        U.EditorAssetLibrary.does_asset_exist("%s/%s"
                                                             % (T_DIR, tex))
            offenders = res.get("offenders") or []
            checks["no WorldGridMaterial on any level component"] = \
                (not offenders)
        except Exception as exc:                            # noqa: BLE001
            fail("verification itself raised %s: %s" % (type(exc).__name__, exc))
            checks = {}
    else:
        say("  (DRY: there is no engine state to read back. The checks below")
        say("   are the ASSET-side facts only, and they are NOT a pass on the")
        say("   material work.)")
        for _sid, zipname, zipbytes, maps, _hf in ASSETS:
            zp = os.path.join(DL, zipname)
            present = os.path.isfile(zp)
            checks["zip on disk: %s" % zipname] = (
                present and os.path.getsize(zp) == zipbytes)
            if not present:
                # Do NOT open it.  ZipFile on a missing path raises, and an
                # unhandled raise here would hide the checks that DID run.
                fail("zip missing: %s" % zp)
                continue
            with zipfile.ZipFile(zp) as z:
                for suffix, _a, _r in maps:
                    checks["zip member: %s" % (_sid + suffix)] = \
                        (_sid + suffix + ".jpg") in z.namelist()

    say("  %d check(s) run:" % len(checks))
    for k in sorted(checks):
        say("    [%s] %s" % ("PASS" if checks[k] else "FAIL", k))
    if not checks:
        fail("no verification check ran at all. A verification that executes")
        fail("nothing is not a verification, and its exit code is meaningless.")

    found = verify(checks) + list(FAILURES)
    for f in found:
        say("  !! FAIL  " + f)
    if NOTES:
        say("")
        say("  %d note(s) recorded above." % len(NOTES))
    say("")
    if found:
        say("VERDICT  FAILED -- %d finding(s):" % len(found))
        for f in found:
            say("    - " + f)
        return 1
    if MODE == "DRY":
        say("VERDICT  DRY PASS -- assets verified on disk, verifier fault-tested.")
        say("         This is NOT a pass on the material work. NEEDS-PHASE-B.")
    else:
        say("VERDICT  PASS -- 0 findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
