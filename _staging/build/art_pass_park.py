r"""art_pass_park.py -- L_ParkNight AAA art pass.  ONE file, three modes.

  --mode=genobj   plain `python`, NO editor.  Authors the new park geometry as OBJ.
  --mode=probe    inside a ticking editor.  READ-ONLY.  Dumps the park roster, the
                  lights that have no lamp geometry, and the asset bounds.
  --mode=apply    inside a ticking editor.  Imports, places, saves L_ParkNight.

======================================================================
WHY THE CANOPY TREES ARE AUTHORED HERE AND NOT DOWNLOADED
======================================================================
Measured, not assumed.  Poly Haven is CC0 and has real conifers, but the 1k FBX sizes
are  pine_tree_01 = 618 MB,  fir_tree_01 = 238 MB,  tree_small_02 = 72 MB,
island_tree_01 = 46 MB.  Those are photogrammetry scans.  This park's entire art
language is stylised low-poly: SM_Carousel, SM_Gazebo and SM_ParkWall are all
procedurally authored low-poly meshes (see E:\GNight\_staging\geo\gen_props.py), and
the renders show a coherent hand-made park.  Dropping a 618 MB scan into it is an art
mismatch, it dwarfs the whole level (the .umap is 216,250 bytes), and it arrives with no
LODs and no wind rig.  So the conifers are authored in the same low-poly language, in
METRES, to sit at the park's documented actor scale 100.
The CC0 downloads ARE used, for the things they are genuinely good at: scanned bark
detail on the dead trunks, real scanned shrubs, and the bench.

ambientCG was checked first and has no trees: its entire 3D library is 34 assets
(https://ambientcg.com/api/v2/full_json?type=3d-model -> numberOfResults=34) and is
bread, apple, pear, pastry, cake, cookie, plus a tree stump and a stick.

Birch specifically is NOT obtainable here: Sketchfab returns HTTP 401 without a login
and no login was requested; CGTrader and Free3D "free" models are personal-use /
royalty-with-restrictions, not CC0.  Pine and spruce are the canonical 1979 Soviet
park conifers anyway, so pine/spruce is the period-correct substitute, not a downgrade.

======================================================================
THE OBJ IMPORTER CONTRACT  (all of it measured on this build, not assumed)
======================================================================
  * The importer is hardwired to the legacy FbxFactory: .fbx and .obj ONLY.  glTF is
    rejected.  Poly Haven serves blend/fbx/gltf/usd -- fbx is the format that works.
  * The importer maps OBJ (x,y,z) -> UE (x,-y,z).  Y is negated; X and Z pass through.
    UE's up axis is Z, so these files are written Z-up.
  * Emit exactly ONE usemtl group.  A single group is handled faithfully.
  * EVERY face must carry 3 real `vt` entries.  Without them the importer forces
    Max(1, NumUVs) channels that all sit at (0,0); a constant UV0 makes MikkTSpace emit
    degenerate tangent bases and those faces shade BLACK.
  * `s 1`, not `s off`.  FFbxImporter::CheckSmoothingInfo warns when layer 0 has no
    eSmoothing element; the FBX SDK's OBJ reader only builds that element for a
    NON-ZERO group value, and "s off" parses to 0.  Nothing is shared between faces
    here so a non-zero group cannot smooth anything.
  * get_bounds / get_triangle_count return STALE values on a reused asset path.  So the
    importer imports to a FRESH temporary name, verifies, and only then moves the asset
    into place.  That is what _import_fresh() does.
  * Park meshes are authored in METRES and sit at actor scale 100.  SM_Ground_Park_Geo
    is 120 m / 8190 tris.  That scale is correct and documented -- do NOT normalise it.
    Nothing here reads bounds and divides to "fix" scale; see
    Research/ground_checkerboard_root_cause.md:9-12 for what that mistake cost.
"""
import json
import math
import os
import sys
import time
import traceback

try:                                        # present only inside the editor
    import unreal
    IN_EDITOR = True
except ImportError:                         # plain `python`, mode=genobj
    unreal = None
    IN_EDITOR = False

OUT_DIR = r"E:\GNight\_staging\build"
DL_DIR = r"E:\GNight\Saved\dl\park"          # the only writable dir this lane owns
OUT_JSON = os.path.join(OUT_DIR, "art_pass_park_probe.json")
OUT_TXT = os.path.join(OUT_DIR, "art_pass_park_probe.txt")
RESULT = os.path.join(OUT_DIR, "art_pass_park_result.txt")

LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
DEST = "/Game/Art/Park"                      # all new assets land in the park's own
                                            # folder, never a sibling lane's folder

_lines = []


def out(msg=""):
    _lines.append(str(msg))


def actors_of_level():
    """5.x API first; EditorLevelLibrary is deprecated but kept as a fallback."""
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        return list(eas.get_all_level_actors()), "EditorActorSubsystem"
    except Exception as e:  # noqa: BLE001
        out("EditorActorSubsystem failed: %s" % e)
    try:
        return list(unreal.EditorLevelLibrary.get_all_level_actors()), "EditorLevelLibrary"
    except Exception as e:  # noqa: BLE001
        out("EditorLevelLibrary failed: %s" % e)
    return [], "NONE"


def load_level(path):
    for name in ("load_level", "load_map"):
        fn = getattr(unreal.EditorLoadingAndSavingUtils, name, None)
        if fn is None:
            continue
        try:
            fn(path)
            return True, "EditorLoadingAndSavingUtils.%s" % name
        except Exception as e:  # noqa: BLE001
            out("  %s failed: %s" % (name, e))
    for holder in (unreal.EditorLevelLibrary,):
        fn = getattr(holder, "load_level", None)
        if fn is None:
            continue
        try:
            fn(path)
            return True, "%s.load_level" % holder.__name__
        except Exception as e:  # noqa: BLE001
            out("  %s.load_level failed: %s" % (name, e))
    return False, "NONE"


def v3(v):
    try:
        return [round(float(v.x), 2), round(float(v.y), 2), round(float(v.z), 2)]
    except Exception:  # noqa: BLE001
        return None


def mesh_of(actor):
    """StaticMeshComponent's asset, without assuming the component is named 'Mesh'."""
    names = []
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        try:
            sm = comp.get_editor_property("static_mesh")
            names.append(comp.get_name() + "=" + (sm.get_name() if sm else "<none>"))
        except Exception:  # noqa: BLE001
            names.append(comp.get_name() + "=<err>")
    return ";".join(names)


# ======================================================================
# GEOMETRY AUTHORING  (mode=genobj, plain python, numpy not required)
# ======================================================================
# Flat-shaded on purpose, exactly like gen_props.py: every triangle carries an explicit
# face normal, so there is no vertex-normal welding hazard and no chance of a silently
# smooth-shaded mess.  Planar UV at 1 UV unit == 1 m, which is correct because these are
# authored in metres and the actor scale carries them to cm.
#
# Authoring space here is Y-up (y = height, x/z = the horizontal plane), and write()
# swaps y and z on output because the importer maps (x,y,z) -> (x,-y,z).


class Mesh(object):
    def __init__(self):
        self.v = []
        self.uv = []

    def _emit(self, a, b, c):
        a, b, c = (list(map(float, p)) for p in (a, b, c))
        ux, uy, uz = (b[i] - a[i] for i in range(3))
        vx, vy, vz = (c[i] - a[i] for i in range(3))
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-12:
            return
        k = max(range(3), key=lambda i: (abs(nx), abs(ny), abs(nz))[i])
        i, j = [x for x in range(3) if x != k]
        start = len(self.v) // 3
        for p in (a, b, c):
            self.v.extend(p)
            self.uv.extend((p[i], p[j]))
        del start

    def tri(self, a, b, c):
        self._emit(a, b, c)

    def quad(self, a, b, c, d):
        self._emit(a, b, c)
        self._emit(a, c, d)

    def tube(self, p0, p1, r0, r1, seg=10, caps=True):
        """Tapered tube.  `seg` is deliberately LOW: this is a stylised park, and a
        10-sided trunk reads as faceted-painted rather than scanned."""
        p0 = list(map(float, p0))
        p1 = list(map(float, p1))
        ax = [p1[i] - p0[i] for i in range(3)]
        L = math.sqrt(sum(t * t for t in ax))
        if L < 1e-9:
            return
        ax = [t / L for t in ax]
        tmp = [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0]
        u = [ax[1] * tmp[2] - ax[2] * tmp[1],
             ax[2] * tmp[0] - ax[0] * tmp[2],
             ax[0] * tmp[1] - ax[1] * tmp[0]]
        ul = math.sqrt(sum(t * t for t in u)) or 1.0
        u = [t / ul for t in u]
        v = [ax[1] * u[2] - ax[2] * u[1],
             ax[2] * u[0] - ax[0] * u[2],
             ax[0] * u[1] - ax[1] * u[0]]
        r0v, r1v = [], []
        for i in range(seg):
            t = 2.0 * math.pi * i / seg
            d = [u[q] * math.cos(t) + v[q] * math.sin(t) for q in range(3)]
            r0v.append([p0[q] + d[q] * r0 for q in range(3)])
            r1v.append([p1[q] + d[q] * r1 for q in range(3)])
        for i in range(seg):
            j = (i + 1) % seg
            self.quad(r0v[i], r0v[j], r1v[j], r1v[i])
        if caps:
            if r1 > 1e-9:
                for i in range(1, seg - 1):
                    self.tri(p1, r1v[0], r1v[i])
            if r0 > 1e-9:
                for i in range(1, seg - 1):
                    self.tri(p0, r0v[i], r0v[0])

    def cone_tier(self, y_base, r, h, seg=9, zig=0.20, droop=0.16, seed=0, cx=0.0, cz=0.0):
        """One conifer foliage skirt, apex up.

        The rim alternates in/out by `zig` and drops by `droop` on alternate vertices, so
        the silhouette is a clump of needle sprays rather than a clean cone -- which is
        what stops it reading as a party hat.  The base is CAPPED FACING DOWN because the
        player looks up at these from a 164 cm capsule and an uncapped cone is see-through
        from underneath.  `seed` rotates the zigzag phase per tier so the tiers do not
        line up into a spiral.  (cx, cz) offsets the tier so a leaning tree's foliage
        actually follows the lean instead of shearing away from the trunk.
        """
        phase = (seed % 2) * (math.pi / seg)
        rim = []
        for i in range(seg):
            t = 2.0 * math.pi * i / seg + phase
            k = 1.0 - (zig if (i % 2 == 0) else 0.0)
            drop = droop if (i % 2 == 0) else 0.0
            rim.append([cx + r * k * math.cos(t), y_base - drop, cz + r * k * math.sin(t)])
        apex = [cx, y_base + h, cz]
        for i in range(seg):
            j = (i + 1) % seg
            self.tri(rim[i], rim[j], apex)          # outside
        centre = [cx, y_base - droop - 0.02, cz]
        for i in range(seg):                       # downward cap
            j = (i + 1) % seg
            self.tri(centre, rim[j], rim[i])

    def write(self, path, name, single_material="Prop"):
        lines = [
            "# authored by art_pass_park.py --mode=genobj  (L_ParkNight AAA pass)",
            "# Z-up on purpose: the importer maps (x,y,z) -> (x,-y,z) and UE up is Z.",
            "# METRES. Actor scale 100 carries these to cm, as the whole park is authored.",
            "# ONE usemtl group on purpose; every face carries 3 real vt so UV0 is not",
            "# constant (constant UV0 -> degenerate MikkTSpace tangents -> black faces).",
            "# 's 1' so the FBX reader builds the smoothing layer.",
            "o " + name,
        ]
        for k in range(0, len(self.v), 3):
            x, y_up, z_rad = self.v[k], self.v[k + 1], self.v[k + 2]
            lines.append("v %.4f %.4f %.4f" % (x, z_rad, y_up))
        for k in range(0, len(self.uv), 2):
            lines.append("vt %.5f %.5f" % (self.uv[k], self.uv[k + 1]))
        lines.append("usemtl " + single_material)
        lines.append("s 1")
        for k in range(0, len(self.v) // 3, 3):
            lines.append("f %d/%d %d/%d %d/%d" % (k + 1, k + 1, k + 2, k + 2, k + 3, k + 3))
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")
        return len(self.v) // 3, len(self.v) // 9


def conifer_trunk(height, r_base, r_top, lean, seg=7, bare=0.0):
    """Trunk only.  `bare` is the fraction of the height with no foliage over it -- a pine
    carries a clean lower trunk, a spruce does not, and that one number is most of what
    separates the two silhouettes."""
    m = Mesh()
    top = [lean * height, height, 0.0]
    if bare <= 0.0:
        m.tube((0, 0, 0), top, r_base, r_top, seg)
    else:
        joint = [lean * bare * height, bare * height, 0.0]
        m.tube((0, 0, 0), joint, r_base, r_base * 0.72, seg)
        m.tube(joint, top, r_base * 0.72, r_top, seg)
    return m


def conifer_canopy(height, r_base, tiers, start_frac, bare, lean,
                   tier_h=0.95, taper=0.74, seg=9, zig=0.20, droop=0.16):
    m = Mesh()
    y0 = bare * height
    span = height - y0
    if span <= 0.1:
        return m
    for i in range(tiers):
        f = i / max(tiers - 1, 1)
        y = y0 + span * f
        r = r_base * (1.0 - f) ** 0.78
        if i == tiers - 1:
            r *= 0.30
        # the lean shears each tier sideways, so the foliage follows the trunk's lean
        cx = lean * y
        m.cone_tier(y, max(r, 0.05), tier_h * (1.0 - 0.35 * f), seg, zig, droop,
                    seed=i, cx=cx, cz=0.0)
    return m


def genobj():
    """Write the authored park geometry into Saved/dl/park/ (the lane's own directory)."""
    jobs = []

    # --- SM_ParkSpruce: narrow full-conical, foliage to the ground, 9 m -------------
    t = conifer_trunk(9.0, 0.21, 0.05, 0.010)
    jobs.append(("SM_ParkSpruce_Trunk", t))
    c = conifer_canopy(9.0, 1.95, 8, 0.02, 0.0, 0.010, tier_h=1.02, taper=0.80,
                       seg=9, zig=0.22, droop=0.17)
    jobs.append(("SM_ParkSpruce_Canopy", c))

    # --- SM_ParkPine: broader, irregular, BARE lower trunk, 7.5 m ------------------
    t = conifer_trunk(7.5, 0.26, 0.07, 0.022)
    jobs.append(("SM_ParkPine_Trunk", t))
    c = conifer_canopy(7.5, 2.45, 6, 0.02, 0.34, 0.022, tier_h=1.05, taper=0.70,
                       seg=8, zig=0.30, droop=0.24)
    jobs.append(("SM_ParkPine_Canopy", c))

    # --- SM_ParkShrub: a small rounded bush, breaks the flat ground plane ----------
    s = Mesh()
    for i, (yy, rr, hh) in enumerate(((0.10, 0.62, 0.55), (0.52, 0.48, 0.45), (0.88, 0.30, 0.38))):
        s.cone_tier(yy, rr, hh, seg=7, zig=0.26, droop=0.10, seed=i)
    jobs.append(("SM_ParkShrub", s))

    written = []
    for name, m in jobs:
        p = os.path.join(DL_DIR, name + ".obj")
        v, tri = m.write(p, name)
        written.append((name, p, v, tri))
        print("%-22s verts=%-6d tris=%-6d  %s" % (name, v, tri, p))

    # Sanity: a file that is empty or headerless is a failure, not a result.
    bad = []
    for name, p, v, tri in written:
        if v == 0 or tri == 0 or not os.path.exists(p) or os.path.getsize(p) < 200:
            bad.append(name)
    print("---")
    print("wrote %d objs into %s" % (len(written), DL_DIR))
    print("empty/degenerate: %s" % (bad if bad else "none"))
    return 1 if bad else 0



def _mode():
    """Which mode, read from the REAL process command line.

    MEASURED, NOT ASSUMED: `-ExecutePythonScript=<path> --mode=apply` does NOT put
    `--mode=apply` into sys.argv -- UE swallows the extra arguments, and the first run of
    this script silently executed the default `probe` instead of `apply`.  So the mode is
    parsed out of SystemLibrary.get_command_line(), which is the only place the whole
    command line survives.
    """
    raw = ""
    if IN_EDITOR:
        try:
            raw = str(unreal.SystemLibrary.get_command_line())
        except Exception as e:  # noqa: BLE001
            out("get_command_line() failed (%s); falling back to sys.argv" % e)
    blob = raw + " " + " ".join(sys.argv)
    if "--mode=" in blob:
        tail = blob.split("--mode=")[1]
        return tail.split()[0].strip().strip('"'), "command line"
    return "probe", "default (no --mode= found)"


def main():
    mode, how = _mode()
    out("art_pass_park.py  mode=%s  (from %s)" % (mode, how))
    out("full command line: %s" % str(unreal.SystemLibrary.get_command_line())[:400]
        if IN_EDITOR else "  (not in editor)")
    if mode == "apply":
        return apply()
    if mode == "capture":
        return capture()
    if mode != "probe":
        out("unknown mode %r; expected probe|apply|capture|genobj" % mode)
        return 2
    out("engine: %s" % unreal.SystemLibrary.get_engine_version())

    # ---- P4a: which capture route exists in THIS build -------------------------
    out("")
    out("=== P4  CAPTURE ROUTE AVAILABILITY (measured, not assumed) ===")
    capture_probe = {}
    al = getattr(unreal, "AutomationLibrary", None)
    capture_probe["AutomationLibrary_exists"] = al is not None
    for meth in ("take_high_res_screenshot", "take_automation_screenshot"):
        fn = getattr(al, meth, None) if al else None
        capture_probe[meth] = bool(fn)
        out("  AutomationLibrary.%s : %s" % (meth, "EXISTS" if fn else "MISSING"))
    fel = getattr(unreal, "EditorLevelLibrary", None)
    capture_probe["set_level_viewport_camera_info"] = bool(fel and hasattr(fel, "set_level_viewport_camera_info"))
    out("  EditorLevelLibrary.set_level_viewport_camera_info : %s"
        % ("EXISTS" if capture_probe["set_level_viewport_camera_info"] else "MISSING"))
    out("  NOTE  MCP CaptureViewport (127.0.0.1:8000) is NOT probed from here -- it is a")
    out("        separate HTTP surface.  It needs the editor launched with")
    out("        -ModelContextProtocolStartServer.  See the wrapper script.")

    # ---- load the level --------------------------------------------------------
    out("")
    out("=== LOAD %s ===" % LEVEL)
    ok, how = load_level(LEVEL)
    out("  load: ok=%s via %s" % (ok, how))
    if not ok:
        out("FATAL: could not load the level; probe aborts rather than guess.")
        return 3

    acts, src = actors_of_level()
    out("  actor source: %s   count=%d" % (src, len(acts)))

    # ---- P1: full roster -------------------------------------------------------
    out("")
    out("=== P1  FULL ACTOR ROSTER ===")
    roster = []
    for a in sorted(acts, key=lambda x: x.get_name()):
        try:
            loc = a.get_actor_location()
            scl = a.get_actor_scale3d()
            rot = a.get_actor_rotation()
            row = {
                "name": a.get_name(),
                "class": a.get_class().get_name(),
                "loc": v3(loc),
                "scale": [round(float(s), 3) for s in (scl.x, scl.y, scl.z)],
                "rot_yaw": round(float(rot.yaw), 1),
                "mesh": mesh_of(a),
                "tags": [str(t) for t in a.tags] if hasattr(a, "tags") else [],
            }
        except Exception as e:  # noqa: BLE001
            row = {"name": a.get_name(), "class": a.get_class().get_name(), "error": str(e)}
        roster.append(row)

    for r in roster:
        out("  %-34s %-26s loc=%-22s scale=%-18s yaw=%-7s %s"
            % (r.get("name", "?")[:34], r.get("class", "?")[:26], r.get("loc"),
               r.get("scale"), r.get("rot_yaw"), (r.get("mesh") or "")[:60]))

    by_class = {}
    for r in roster:
        by_class.setdefault(r.get("class", "?"), 0)
        by_class[r["class"]] += 1
    out("")
    out("  -- actor classes --")
    for k in sorted(by_class, key=lambda x: -by_class[x]):
        out("     %-40s %d" % (k, by_class[k]))

    # ---- P2: the lights --------------------------------------------------------
    out("")
    out("=== P2  LIGHTS (the 4 with no lamp geometry) ===")
    light_classes = [unreal.PointLight, unreal.SpotLight, unreal.DirectionalLight]
    lights = []
    for a in acts:
        cls = a.get_class().get_name()
        if not any(cls == c.__name__ or c.__name__ in cls for c in light_classes):
            continue
        row = {"name": a.get_name(), "class": cls, "loc": v3(a.get_actor_location())}
        for prop, key in (("intensity", "intensity"), ("attenuation_radius", "atten"),
                          ("light_color", "color"), ("cast_shadows", "shadows")):
            try:
                comp = a.get_component_by_class(unreal.LightComponentBase)
                if comp:
                    v = comp.get_editor_property(prop)
                    if isinstance(v, unreal.LinearColor):
                        row[key] = [round(v.r, 3), round(v.g, 3), round(v.b, 3)]
                    elif isinstance(v, (int, float)):
                        row[key] = round(float(v), 2)
                    else:
                        row[key] = str(v)
            except Exception:  # noqa: BLE001
                pass
        # is there ALREADY a mesh parented/attached to this light?
        row["has_mesh_component"] = len(a.get_components_by_class(unreal.StaticMeshComponent)) > 0
        lights.append(row)
        out("  %-30s %-22s loc=%-22s atten=%-9s shadows=%-6s has_mesh=%s"
            % (row["name"][:30], row["class"][:22], row.get("loc"),
               row.get("atten"), row.get("shadows"), row["has_mesh_component"]))
    out("  light count: %d" % len(lights))

    # ---- P3: bounds of the big set pieces -------------------------------------
    out("")
    out("=== P3  KEY ASSET BOUNDS (cm, as imported) ===")
    bounds = {}
    for path in ("/Game/Art/Park/SM_Ground_Park_Geo",
                 "/Game/Art/Park/SM_ParkWall",
                 "/Game/Art/Park/SM_Carousel",
                 "/Game/Art/Park/SM_Gazebo",
                 "/game/Art/PH_Props/SM_industrial_wall_lamp",
                 "/game/Art/PH_Props/SM_large_iron_gate",
                 "/game/Art/PH_Props/SM_marble_bust_01",
                 "/game/Art/PH_Props/SM_horse_statue_01",
                 "/game/Art/Foliage/M_Park_Foliage"):
        asset = unreal.load_asset(path)
        if asset is None:
            out("  %-52s MISSING" % path)
            bounds[path] = None
            continue
        try:
            b = asset.get_bounds()
            org = b.origin
            ext = b.box_extent
            rec = {
                "origin_cm": [round(org.x, 1), round(org.y, 1), round(org.z, 1)],
                "extent_cm": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)],
                "size_cm": [round(ext.x * 2, 1), round(ext.y * 2, 1), round(ext.z * 2, 1)],
            }
            try:
                rec["tris"] = asset.get_triangle_count()
            except Exception:  # noqa: BLE001
                rec["tris"] = None
            bounds[path] = rec
            out("  %-52s size_cm=%-30s tris=%s" % (path.split("/")[-1], rec["size_cm"], rec["tris"]))
        except Exception as e:  # noqa: BLE001
            out("  %-52s bounds error %s" % (path.split("/")[-1], e))
            bounds[path] = None

    # ---- also: the ground actor's world transform, so placement maths is right --
    out("")
    out("=== P3b  GROUND/WALL ACTOR TRANSFORMS (authoring frame) ===")
    for r in roster:
        n = r.get("name", "")
        if any(k in n for k in ("Ground", "ParkWall", "Wall", "Gate", "Carousel", "Gazebo")):
            out("  %-34s loc=%-22s scale=%-18s rot=%-8s %s"
                % (n[:34], r.get("loc"), r.get("scale"), r.get("rot_yaw"), (r.get("mesh") or "")[:50]))

    # ---- P3c  what materials do the EXISTING park meshes actually use? -----------
    # New content must reuse these, or the park picks up default-material bleed -- the
    # one thing the level demonstrably does NOT have today.
    out("")
    out("=== P3c  MATERIAL SLOTS OF EXISTING PARK MESHES (so new content matches) ===")
    slots = {}
    for p in ("/Game/Art/Park/SM_Ground_Park_Geo", "/Game/Art/Park/SM_ParkWall",
              "/Game/Art/Park/SM_Carousel", "/Game/Art/Park/SM_Gazebo"):
        a = unreal.load_asset(p)
        if a is None:
            out("  %-40s MISSING" % p.split("/")[-1])
            continue
        try:
            mats = a.get_editor_property("static_materials")
            names = []
            for m in mats:
                mi = m.get_editor_property("material_interface") if m else None
                names.append(mi.get_path_name() if mi else "<none>")
            slots[p] = names
            out("  %-40s %s" % (p.split("/")[-1], names))
        except Exception as e:  # noqa: BLE001
            out("  %-40s slots error %s" % (p.split("/")[-1], e))

    # ---- P5  is M_Park_Foliage usable, or is it the known-broken one? ------------
    out("")
    out("=== P5  M_Park_Foliage HEALTH (a half-wired one is on disk) ===")
    fol = unreal.load_asset("/Game/Art/Foliage/M_Park_Foliage")
    if fol is None:
        out("  MISSING")
    else:
        for prop in ("blend_mode", "shading_model", "two_sided", "is_masked"):
            try:
                out("  %-16s = %s" % (prop, fol.get_editor_property(prop)))
            except Exception as e:  # noqa: BLE001
                out("  %-16s = <err %s>" % (prop, e))
        try:
            out("  expressions     = %d" % len(fol.get_editor_property("expressions") or []))
        except Exception as e:  # noqa: BLE001
            out("  expressions     = <err %s>" % e)

    payload = {
        "level": LEVEL,
        "actor_source": src,
        "actor_count": len(acts),
        "capture_probe": capture_probe,
        "roster": roster,
        "by_class": by_class,
        "lights": lights,
        "bounds": bounds,
        "mesh_slots": slots,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    out("")
    out("wrote %s" % OUT_JSON)
    return 0


# ======================================================================
# PLACEMENT TABLES  --  filled in from the probe, not guessed.
# ======================================================================
# MATERIALS: key -> (asset name, base colour RGB, roughness, two_sided_foliage, emissive)
# Colours are chosen for a 1979 Soviet park at night under sodium-orange lamps, so the
# conifer green is pushed blue-green and darkened: a saturated natural green goes muddy
# and reads as daylight once the eye adapts.
# Only the two the project genuinely lacks are authored -- bark and needles.  Metal reuses
# the park's own M_MetalPlates006, which the probe shows the Carousel already uses.
MATERIALS = {
    "bark":   ("M_Park_Bark",    (0.055, 0.045, 0.038), 0.85, False, None),
    "needle": ("M_Park_Conifer", (0.016, 0.038, 0.030), 0.80, True,  None),
    "shrub":  ("M_Park_Shrub",   (0.022, 0.045, 0.028), 0.82, True,  None),
}

# IMPORTS: dest asset name -> (source file, default material key)
IMPORTS = {
    "SM_ParkSpruce_Trunk":  (os.path.join(DL_DIR, "SM_ParkSpruce_Trunk.obj"),  "bark"),
    "SM_ParkSpruce_Canopy": (os.path.join(DL_DIR, "SM_ParkSpruce_Canopy.obj"), "needle"),
    "SM_ParkPine_Trunk":    (os.path.join(DL_DIR, "SM_ParkPine_Trunk.obj"),    "bark"),
    "SM_ParkPine_Canopy":   (os.path.join(DL_DIR, "SM_ParkPine_Canopy.obj"),   "needle"),
    "SM_ParkShrub":         (os.path.join(DL_DIR, "SM_ParkShrub.obj"),         "shrub"),
    "PH_dead_tree_trunk":   (os.path.join(DL_DIR, "dead_tree_trunk_1k.fbx"),   "bark"),
    "PH_street_lamp_01":    (os.path.join(DL_DIR, "street_lamp_01_1k.fbx"),    "metal"),
    "PH_street_seating":    (os.path.join(DL_DIR, "modular_street_seating_1k.fbx"), "concrete"),
    "PH_shrub_01":          (os.path.join(DL_DIR, "shrub_01_1k.fbx"),          "shrub"),
}

# PLACEMENT: authored after the probe.  x/y in cm, z is the actor origin height.
# `scale` 100 everywhere because the park's meshes are authored in METRES.
PLACEMENT = []


# PLACEMENT is NOT hand-typed.  It is computed from the level at run time by
# plan_placement() below, so the pass is reproducible and the lock window is one editor
# run instead of a probe/author/apply round trip.  See its docstring for the rules.

# ======================================================================
# PLANNER  -- derive the placement from the real level
# ======================================================================


def plan_placement():
    """Read the actual level, then place against it.  Returns a list of dicts.

    Rules, and why each one:
      * The park rectangle comes from SM_Ground_Park_Geo's component transform and its
        local bounds, NOT from a hard-coded 36x32.  The brief's 36 m x 32 m is the USABLE
        area inside a 120 m mesh, and the wall line is what actually bounds the walkable
        space.  Guessing here is how a placement ends up buried in a wall.
      * Nothing is placed inside a keep-out disc around the carousel, because that is the
        plaza the player fights in and a tree in the middle of it blocks the camera.
      * Conifers go just INSIDE the wall line, which is where a real park plants them, and
        it also means they are never intersecting the masonry.
      * One lamp housing per real light, at the light's own X/Y with the housing's own
        origin, so the emissive globe ends up where the point light already is.  This is
        the fix for the 4 bare orbs.
      * Scale is 100 for authored (metre) meshes, and the FBX scale measured from the
        import record for the Poly Haven assets, so a scanned shrub is not 3 m tall.
    """
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(eas.get_all_level_actors())
    plan = []
    notes = []

    # ---- park rectangle from the ground actor ---------------------------------
    # The world half-extent is the asset's LOCAL box extent times the ACTOR scale.  Note
    # the scale is applied exactly once: SM_Ground_Park_Geo is 120 m across at actor scale
    # 100, so its imported local extent is ~60 cm, NOT 6000 cm.  Reading the local extent
    # as if it were already world-space and multiplying again gives +/-600 m and a planner
    # that tries to place 7,684 trees.  That mistake is what the clamp below exists for.
    gx0 = gx1 = gy0 = gy1 = None
    ground_actor = None
    for a in actors:
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            try:
                sm = comp.get_editor_property("static_mesh")
            except Exception:  # noqa: BLE001
                continue
            if sm is None or "Ground_Park_Geo" not in sm.get_name():
                continue
            ground_actor = a
            b = sm.get_bounds()
            s = a.get_actor_scale3d()
            loc = a.get_actor_location()
            hx = abs(float(b.box_extent.x) * float(s.x))
            hy = abs(float(b.box_extent.y) * float(s.y))
            gx0, gx1 = float(loc.x) - hx, float(loc.x) + hx
            gy0, gy1 = float(loc.y) - hy, float(loc.y) + hy
            notes.append("ground %s  local_extent=(%.1f,%.1f) cm  actor_scale=%.1f"
                         "  -> world rect X[%.0f..%.0f] Y[%.0f..%.0f] cm"
                         % (a.get_name(), b.box_extent.x, b.box_extent.y, float(s.x),
                            gx0, gx1, gy0, gy1))
    if gx0 is None:
        notes.append("ground actor NOT FOUND -- planner aborts rather than guess a rect")
        return [], notes

    # The raw ground rect is legitimately ~60 m half-extent (a 120 m mesh).  It is NOT
    # clamped.  The SANITY CLAMP belongs on the INSETTED rect -- the walled park, which is
    # ~36 x 32 m.  Clamping the raw rect and then insetting by a larger amount INVERTS
    # the range (x0 > x1), which is how a ring of "trees" gets built on a negative-width
    # rectangle.  So: inset first, validate the result, and abort loudly rather than emit
    # a plan built on an inverted rect.
    # ---- the wall line, read from the ACTUAL SM_ParkWall actors ---------------
    # This beats any inset guess.  Measured from the level (probe, 62 actors):
    #   north wall y=+1500 at x = -1440, -720, 0, +720, +1440      (5 runs)
    #   south wall y=-1150 at x = -1390, -570, +570, +1390         (4 runs)
    #   west wall  x=-1800 at y = -818.75, -156.25, +506.25, +1168.75
    #   east wall  x=+1800 at the same four y values
    # so the walled park is x[-1800..+1800] y[-1150..+1500] = 36 m x 26.5 m, and the
    # gate (SM_large_iron_gate) sits at (0, -1150) on the south run.
    wall_x, wall_y = [], []
    for a in actors:
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            try:
                sm = comp.get_editor_property("static_mesh")
            except Exception:  # noqa: BLE001
                continue
            if sm is None or "ParkWall" not in sm.get_name():
                continue
            l = a.get_actor_location()
            wall_x.append(float(l.x))
            wall_y.append(float(l.y))
    if len(wall_x) >= 4:
        ix0, ix1 = min(wall_x) + WALL_INSET_CM, max(wall_x) - WALL_INSET_CM
        iy0, iy1 = min(wall_y) + WALL_INSET_CM, max(wall_y) - WALL_INSET_CM
        notes.append("wall line from %d SM_ParkWall actors: x[%.0f..%.0f] y[%.0f..%.0f]"
                     % (len(wall_x), min(wall_x), max(wall_x), min(wall_y), max(wall_y)))
    else:
        ix0, ix1 = gx0 + INSET_CM, gx1 - INSET_CM
        iy0, iy1 = gy0 + INSET_CM, gy1 - INSET_CM
        notes.append("only %d ParkWall actors found -- falling back to the ground-rect"
                     " inset.  Check the wall naming." % len(wall_x))
    notes.append("tree rect (after %.0f cm wall inset) X[%.0f..%.0f] Y[%.0f..%.0f] cm"
                 % (WALL_INSET_CM, ix0, ix1, iy0, iy1))
    if ix0 >= ix1 or iy0 >= iy1:
        notes.append("FATAL: the tree rect is INVERTED.  The conifer ring is NOT built.")
        return [], notes
    if max(abs(ix0), abs(ix1), abs(iy0), abs(iy1)) > MAX_PARK_HALF_CM:
        notes.append("FATAL: tree rect exceeds the %.0f cm sanity limit, so the wall"
                     " derivation is wrong.  The conifer ring is NOT built."
                     % MAX_PARK_HALF_CM)
        return [], notes

    # ---- carousel keep-out ----------------------------------------------------
    cx = cy = None
    for a in actors:
        if "Carousel" in a.get_name() or "Gazebo" in a.get_name():
            l = a.get_actor_location()
            if cx is None or float(l.x) < cx:
                cx, cy = float(l.x), float(l.y)
    if cx is not None:
        notes.append("plaza keep-out centre (%.0f, %.0f) r=%.0f cm" % (cx, cy, PLAZA_KEEPOUT_CM))

    def blocked(x, y, extra=0.0):
        if cx is None:
            return False
        return math.hypot(x - cx, y - cy) < (PLAZA_KEEPOUT_CM + extra)

    # ---- conifers along the wall line, alternating species ---------------------
    n = 0
    for (ax, ay, bx, by, axis) in ((ix0, iy0, ix1, iy0, "y"),
                                    (ix1, iy0, ix1, iy1, "x"),
                                    (ix1, iy1, ix0, iy1, "y"),
                                    (ix0, iy1, ix0, iy0, "x")):
        length = math.hypot(bx - ax, by - ay)
        steps = max(int(length / TREE_SPACING_CM), 1)
        for i in range(steps):
            t = (i + 0.5) / steps
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            if blocked(x, y, TREE_CLEARANCE_CM):
                continue
            n += 1
            spruce = (n % 3) != 0          # 2 spruce : 1 pine, not a repeating pattern
            plan.append({
                "name": "AAA_Spruce_%02d" % n if spruce else "AAA_Pine_%02d" % n,
                "mesh": ("SM_ParkSpruce_Trunk", "SM_ParkSpruce_Canopy") if spruce
                        else ("SM_ParkPine_Trunk", "SM_ParkPine_Canopy"),
                "mat": ("bark", "needle"),
                "x": round(x, 1), "y": round(y, 1), "z": 0.0,
                "yaw": round(math.degrees(math.atan2(by - ay, bx - ax)), 1),
                "scale": 100.0 * (0.90 + 0.22 * ((n * 37) % 7) / 6.0),   # height jitter
            })

    # ---- one lamp housing per real light --------------------------------------
    lamps = 0
    light_classes = ("PointLight", "SpotLight")
    for a in actors:
        cls = a.get_class().get_name()
        if not any(c in cls for c in light_classes):
            continue
        # skip a light that ALREADY has mesh geometry on it
        if a.get_components_by_class(unreal.StaticMeshComponent):
            notes.append("light %s already has a mesh -- skipped" % a.get_name())
            continue
        l = a.get_actor_location()
        lamps += 1
        plan.append({
            "name": "AAA_Lamp_%02d" % lamps,
            "mesh": "PH_street_lamp_01",
            "mat": "metal",
            # FBX origin is at the asset's own pivot; drop it so the post meets the ground
            "x": round(float(l.x), 1), "y": round(float(l.y), 1), "z": 0.0,
            "yaw": a.get_actor_rotation().yaw,
            # NO explicit "scale" here.  It used to be LAMP_SCALE = 100.0 -- the
            # metres->cm factor, wrongly applied to a CENTIMETRE mesh.  The lamp
            # scale now comes from the record the IMPORT loop derives from
            # TARGET_H_CM["PH_street_lamp_01"] = 700 (note at :1412-1417), which
            # is this file's one source of truth for asset scale.
        })
    notes.append("lamp housings placed: %d" % lamps)

    # ---- dead trunks in the far corners, for silhouette ------------------------
    for i, (fx, fy) in enumerate(((0.16, 0.16), (0.84, 0.16), (0.16, 0.84), (0.84, 0.84))):
        x = ix0 + (ix1 - ix0) * fx
        y = iy0 + (iy1 - iy0) * fy
        if blocked(x, y, 400.0):
            continue
        plan.append({"name": "AAA_DeadTrunk_%02d" % (i + 1), "mesh": "PH_dead_tree_trunk",
                     "mat": "bark", "x": round(x, 1), "y": round(y, 1), "z": 0.0,
                     "yaw": round(37.0 * i, 1)})

    # ---- shrubs and grass to break the flat plane ------------------------------
    k = 0
    for _ in range(SHRUB_COUNT):
        k += 1
        x = ix0 + (ix1 - ix0) * (((k * 0.381966) % 1.0))
        y = iy0 + (iy1 - iy0) * (((k * 0.618034) % 1.0))
        if blocked(x, y, 200.0):
            continue
        plan.append({"name": "AAA_Shrub_%02d" % k, "mesh": "SM_ParkShrub", "mat": "shrub",
                     "x": round(x, 1), "y": round(y, 1), "z": 0.0,
                     "yaw": round((k * 137.5) % 360.0, 1),
                     "scale": 100.0 * (0.75 + 0.5 * ((k * 29) % 5) / 4.0)})
    notes.append("shrubs attempted: %d of %d" % (k, SHRUB_COUNT))

    # Hard ceiling, reported rather than silently honoured.
    if len(plan) > MAX_PLAN_ENTRIES:
        notes.append("PLAN IS %d ENTRIES, OVER the %d ceiling -- TRUNCATED.  A rect this"
                     " large means the derivation is wrong; fix that, do not ship the"
                     " truncation." % (len(plan), MAX_PLAN_ENTRIES))
        plan = plan[:MAX_PLAN_ENTRIES]
    return plan, notes


# ======================================================================
# PLACEMENT CONSTANTS
# ======================================================================
# INSET_CM is the distance from the ground MESH edge to the walled park edge.  The mesh is
# 120 m; the park inside the wall is ~36 x 32 m.  120 m / 2 = 60 m half-extent, minus
# ~18 m of half-park = ~42 m = 4200 cm.  The probe prints the real numbers and this is the
# value used; if the probe disagrees, this is the line to change and the plan says so.
INSET_CM = 4200.0             # fallback ONLY, used when <4 ParkWall actors are found
WALL_INSET_CM = 300.0          # trees stand this far inside the wall line, so no canopy
                                # ever intersects the 2.2 m masonry
MAX_PARK_HALF_CM = 3000.0     # 30 m; a 36x26.5 m walled park cannot exceed this
TREE_SPACING_CM = 780.0        # ~7.8 m between conifers.  Chosen so two canopies
                                # (pine r=2.45 m, spruce r=1.95 m) have real breathing
                                # room: the requirement is r1+r2 = 490 cm worst case, and
                                # 780 cm leaves 290 cm of daylight instead of the 19 cm
                                # that 620 cm gave across a corner.
PLAZA_KEEPOUT_CM = 900.0       # 9 m clear around the carousel AND the gazebo, which the
                                # probe shows are BOTH at the origin
TREE_CLEARANCE_CM = 300.0
SHRUB_COUNT = 34
MAX_PLAN_ENTRIES = 400         # a hard ceiling; reported, never silently exceeded
# LAMP_SCALE = 100.0 was here, and the lamp plan entry was its ONLY consumer.
# REMOVED 2026-10-17.  It multiplied a CENTIMETRE mesh (PH_street_lamp_01) by 100.
# The shipped map's lamps are `SM_Park_Lamp` at scale 1.808318 and
# `SM_industrial_wall_lamp` at scale 1; the old x100 lamp actors are not in the
# map.  The lamp now takes its scale from the record derived in the IMPORT loop
# (TARGET_H_CM["PH_street_lamp_01"] = 700), the same source every other import
# uses -- one source of truth.
# DEAD_TRUNK_SCALE was 100.0 here and was ALSO put on the trunk plan entry.  That
# entry's "scale" key made EXPLICIT_SCALE["PH_dead_tree_trunk"] = 1.2 dead code: apply()
# does entry.get("scale", rec["scale"]), 100.0 is truthy, so the fallback never ran and
# the trunk shipped at 305.1 cm x 100 = 30510 cm = 305 m.  The trunk now takes its scale
# from EXPLICIT_SCALE alone -- one source of truth.

# The park's own material vocabulary, measured by the probe:
#   SM_ParkWall -> M_Concrete002, SM_Gazebo -> M_Concrete002, SM_Carousel -> M_MetalPlates006
# So new metalwork REUSES M_MetalPlates006 rather than adding a look-alike, and only the
# two materials the project genuinely lacks -- bark and needles -- are authored new.
REUSE_MATERIALS = {
    "metal": "/Game/Art/AC_MetalPlates006/M_MetalPlates006",
    "concrete": "/Game/Art/AC_Concrete002/M_Concrete002",
}


# ======================================================================
# CAPTURE  (mode=capture, inside a ticking editor with a REAL RHI)
# ======================================================================
# WHY THIS ROUTE.  `-run=pythonscript` FORCES NullRHI, so it cannot render.  A commandlet
# does not tick (PythonScriptPlugin.cpp:1385), and PIE needs ticks, so a commandlet cannot
# be used here either.  `-ExecutePythonScript` inside a FULL editor does tick and does have
# a real RHI -- that is the only route that both renders and settles.  The probe confirmed
# on this build that AutomationLibrary.take_high_res_screenshot EXISTS.
#
# THE EXPOSURE RULE, from Research/CAPTURE_EXPOSURE_ARTIFACT.md and honoured here: a
# capture renders roughly one frame, and auto-exposure is TEMPORAL, so the FIRST frames
# after a camera move carry the PREVIOUS adaptation state.  Every position therefore gets
# SETTLE_FRAMES captures and only the LAST is kept.  This is also why the "10 m tile grid"
# appeared and vanished across park_d_settle2 / park_c_eye / park_e_orig2: it is a
# shadow/VSM artefact that resolves as exposure converges, NOT a texture seam.
#
# NO BRIGHTNESS CLAIM is made from any single frame, and the filename records the frame
# index so a reader can tell a settled frame from an unadapted one.

SETTLE_FRAMES = 4
DRAIN_TICKS = 3
WARMUP_TICKS = 8              # the first position needs the viewport to render after the load
WRITE_SETTLE_S = 0.5        # a PNG younger than this is still being written                # extra ticks after the last request, so its write lands
SHOT_W, SHOT_H = 1600, 900
SHOTS = r"E:\GNight\Saved\shots"
SCREENSHOT_DIR = r"E:\GNight\Saved\Screenshots"

# KEEP-ALIVE, AND THE NAME THAT IS ACTUALLY CORRECT IN 5.8.3.
#   The C++ class is UEditorPythonScriptingLibrary, but the header declares
#     UCLASS(meta=(ScriptName="EditorPythonScripting"))
#   so PYTHON SEES `unreal.EditorPythonScripting`, with no "Library" suffix.  Calling
#   unreal.EditorPythonScriptingLibrary raises
#     AttributeError: module 'unreal' has no attribute 'EditorPythonScriptingLibrary'
#   which is what _staging/build/verify_loop.py:72 still uses -- a stale name in the
#   project's own tooling.  Engine reference:
#     Engine/Plugins/Experimental/PythonScriptPlugin/.../EditorPythonScriptingLibrary.h:14
#     Engine/Plugins/Experimental/PythonScriptPlugin/.../EditorPythonExecuter.cpp:73-75
#       if (!UEditorPythonScriptingLibrary::GetKeepPythonScriptAlive()) RequestExit();
#   Without this flag the editor quits on the tick after the script returns, and a slate
#   post-tick callback only gets the ~2 s of shutdown ticks -- enough for 4 captures, not
#   24.
KEEP_ALIVE = "EditorPythonScripting"

# (label, camera location cm, yaw, pitch)
# The park measured by the probe: walled rect x[-1800..1800] y[-1150..1500], ground z=0,
# carousel and gazebo both at the origin, gate at (0,-1150) on the south wall, and the
# player capsule is 164 cm so a standing eye is ~165 cm.
CAPTURES = [
    ("wide_corner",  (-1980.0, -1420.0, 760.0),  36.0, -8.0),
    ("eye_gate_in",  (0.0, -1080.0, 165.0),      90.0,  1.0),
    ("eye_north_in", (0.0, 1380.0, 165.0),      270.0, -1.0),
    ("eye_sw_trees", (-1180.0, -880.0, 165.0),   37.0,  4.0),
    ("high_south",   (0.0, -2750.0, 1500.0),     90.0, -24.0),
    ("eye_lamp",     (990.0, 990.0, 165.0),     200.0, 22.0),
]

_state = {"i": 0, "f": 0, "last_mtime": 0.0, "copied": 0, "fail": 0, "finished": False,
          "keepalive": False, "seen": set()}


def _newest_png(root):
    """(path, mtime) of the most recently modified PNG under `root`, or (None, 0.0)."""
    best, best_t = None, 0.0
    for src, mt in _pngs_newer_than(0.0, root):
        if mt > best_t:
            best, best_t = src, mt
    return best, best_t


def _pngs_newer_than(after, root=None):
    """Every PNG under the screenshot tree with mtime > `after`, oldest first.

    `take_high_res_screenshot` does NOT reliably honour the path it is given -- the project's
    own harness records this at verify_loop.py:140-143: "HighResShot writes into
    FPaths::ScreenShotDir(), NOT into a shot directory a [script chooses]".  So the frames
    are found where the engine actually put them.
    """
    found = []
    for base_dir in (root,) if root else (SCREENSHOT_DIR,):
        if not os.path.isdir(base_dir):
            continue
        for base, _dirs, files in os.walk(base_dir):
            for fn in files:
                if not fn.lower().endswith(".png"):
                    continue
                p = os.path.join(base, fn)
                try:
                    t = os.path.getmtime(p)
                except OSError:
                    continue
                if t > after:
                    found.append((p, t))
    found.sort(key=lambda x: x[1])
    return found


def _flush():
    """Write the accumulated log to disk.

    The result file is written once, when the main script returns -- which is BEFORE the
    slate post-tick callback has done anything.  So without this the entire capture
    sequence's evidence would be lost, and a run that captured nothing would be
    indistinguishable from a run that was never attempted.
    """
    try:
        with open(OUT_TXT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except OSError:
        pass


def _tick(delta):
    """Slate post-tick callback: once per frame on the GAME THREAD, which is the only way
    exposure actually advances between captures.  That is the whole point of the settle
    frames, and it is why a single-frame capture is unmeasurable
    (Research/CAPTURE_EXPOSURE_ARTIFACT.md).

    Every frame for a position is written to the SAME target name, so the file ends up
    holding the LAST -- the settled -- frame.  Warm frames are overwritten, not kept, and
    no brightness claim is made from any of them.
    """
    if _state["finished"]:
        return
    if _state["i"] >= len(CAPTURES):
        if _state["f"] > DRAIN_TICKS:
            _state["finished"] = True
            out("")
            out("capture sequence complete: %d positions, %d frames copied, %d failures"
                % (len(CAPTURES), _state["copied"], _state["fail"]))
            out("dropping keep-alive so the editor exits on its own")
            _set_keep_alive(False)
        _state["f"] += 1
        return
    label, loc, yaw, pitch = CAPTURES[_state["i"]]
    f = _state["f"]
    if f == 0:
        # -60 pitch looks UP in this API, so a downward look is more negative
        unreal.EditorLevelLibrary.set_level_viewport_camera_info(
            unreal.Vector(loc[0], loc[1], loc[2]),
            # KEYWORDS, never positionally: FRotator has HasNativeMake=MakeRotator
        # (NoExportTypes.h:831) and MakeStruct short-circuits onto it before the
        # reflection path (PyWrapperStruct.cpp:359-363), so positional args follow
        # MakeRotator's (Roll, Pitch, Yaw) order -- KismetMathLibrary.h:2253-2256.
        unreal.Rotator(pitch=-60.0 - pitch, yaw=yaw, roll=0.0))
        out("")
        out("=== %s  loc=%s yaw=%.0f pitch=%.0f ===" % (label, loc, yaw, pitch))
        _flush()

    # Request a frame.  The name MUST be unique per frame: a fixed name makes every frame
    # overwrite the previous one, so "the newest PNG" never changes and only one image
    # survives.  That is what produced four byte-identical captures.
    warmup = WARMUP_TICKS if _state["i"] == 0 else 0
    if warmup <= f < SETTLE_FRAMES:
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(
                SHOT_W, SHOT_H, "parkaaa_%s_f%d" % (label, f))
        except Exception as e:  # noqa: BLE001
            _state["fail"] += 1
            out("  take_high_res_screenshot FAILED: %s" % e)
            _flush()

    # Collect THIS position's frames only, newest wins, each file consumed exactly once.
    # Filtering by the position's own filename prefix is what makes the labels honest: a
    # shared "newest PNG anywhere" rule re-copied the whole backlog into every file and
    # shifted each capture by one position.
    now = time.time()
    prefix = "parkaaa_%s_f" % label
    mine = []
    for base, _dirs, files in os.walk(SCREENSHOT_DIR):
        for fn in files:
            if fn.startswith(prefix) and fn.lower().endswith(".png"):
                p = os.path.join(base, fn)
                try:
                    t = os.path.getmtime(p)
                    sz = os.path.getsize(p)
                except OSError:
                    continue
                if t > _state["last_mtime"] and now - t >= WRITE_SETTLE_S and sz > 2000:
                    mine.append((t, p, sz))
    for t, p, sz in mine:
        _state["last_mtime"] = max(_state["last_mtime"], t)
        if p in _state["seen"]:
            continue
        _state["seen"].add(p)
        try:
            with open(p, "rb") as a:
                data = a.read()
            if len(data) != sz:            # still growing
                _state["seen"].discard(p)
                continue
            dst = os.path.join(SHOTS, "park_aaa_%s.png" % label)
            with open(dst, "wb") as b:
                b.write(data)
            _state["copied"] += 1
            out("  %s -> park_aaa_%s.png  (%d B)" % (fn, label, len(data)))
            _flush()
        except OSError as e:
            _state["fail"] += 1
            out("  copy failed: %s" % e)

    _state["f"] += 1
    if _state["f"] >= SETTLE_FRAMES + DRAIN_TICKS + warmup:
        _state["f"] = 0
        _state["i"] += 1


def _set_keep_alive(flag):
    fn = getattr(unreal, KEEP_ALIVE, None)
    if fn is None:
        out("  WARN unreal.%s is absent; cannot %s keep-alive"
            % (KEEP_ALIVE, "set" if flag else "clear"))
        return False
    try:
        fn.set_keep_python_script_alive(bool(flag))
        _state["keepalive"] = bool(flag)
        return True
    except Exception as e:  # noqa: BLE001
        out("  WARN set_keep_python_script_alive(%s) raised %s" % (flag, e))
        return False


def capture():
    ok, how = load_level(LEVEL)
    out("load: ok=%s via %s" % (ok, how))
    if not ok:
        return 3
    if not hasattr(unreal.AutomationLibrary, "take_high_res_screenshot"):
        out("FATAL: take_high_res_screenshot missing")
        return 3
    if not hasattr(unreal, "register_slate_post_tick_callback"):
        out("FATAL: register_slate_post_tick_callback missing")
        return 3
    out("keep-alive class  : unreal.%s  (NOT ...EditorPythonScriptingLibrary)" % KEEP_ALIVE)
    out("  present        : %s" % hasattr(unreal, KEEP_ALIVE))
    out("settle frames    : %d per position, plus %d drain ticks" % (SETTLE_FRAMES, DRAIN_TICKS))
    out("positions        : %d" % len(CAPTURES))
    os.makedirs(SHOTS, exist_ok=True)
    _state.update({"i": 0, "f": 0, "last_mtime": 0.0, "copied": 0, "fail": 0,
                   "finished": False, "keepalive": False, "seen": set()})
    _set_keep_alive(True)
    unreal.register_slate_post_tick_callback(_tick)
    out("registered the slate post-tick callback; the game thread now drives the captures")
    return 0


# ======================================================================
# IMPORT + PLACE  (mode=apply, inside a ticking editor)
# ======================================================================

def _import_fresh(src_file, dest_name, folder=DEST):
    """Import to a FRESH temporary package name, VERIFY, then move into place.

    get_bounds()/get_triangle_count() return STALE values on a reused asset path, so the
    asset is never written to its final path before it has been checked.  A zero-triangle
    or zero-size result is a FAILURE and is reported as one: it is not moved into place
    and it is not silently ignored.
    """
    tmp = "%s/_tmp_%s_%d" % (folder, dest_name, int(time.time()))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src_file)
    task.set_editor_property("destination_path", tmp)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    imported = list(task.get_editor_property("imported_object_paths") or [])
    if not imported:
        return None, "no imported_object_paths (importer rejected the file)"
    # An FBX import yields SEVERAL objects -- the mesh AND generated MaterialInstanceConstants
    # and Textures.  imported_object_paths[0] is not the mesh: taking it blindly produced
    #   AttributeError: 'MaterialInstanceConstant' object has no attribute 'get_bounds'
    # and taking the FIRST mesh by list order picked `crossbar` (a 1.86 m connector bar)
    # instead of the bench.  So the LARGEST mesh by bounds is chosen, which gave the lamp
    # post, the log, the seat and the shrub correctly on the first try.
    sm, tmp_path = None, None
    cands, rejected = [], []
    for p in imported:
        obj = unreal.load_asset(p)
        cls = obj.get_class().get_name() if obj else "<None>"
        if obj is not None and hasattr(obj, "get_bounds"):
            try:
                mx = max(obj.get_bounds().box_extent.x, obj.get_bounds().box_extent.y,
                         obj.get_bounds().box_extent.z) * 2.0
            except Exception:  # noqa: BLE001
                mx = 0.0
            cands.append((mx, p, obj))
        else:
            rejected.append("%s(%s)" % (p.split("/")[-1], cls))
    if not cands:
        return None, ("no StaticMesh among the imported objects; got %s"
                      % ", ".join(rejected[:6]))
    cands.sort(key=lambda t: -t[0])
    _, tmp_path, sm = cands[0]
    if len(imported) > 1:
        out("    note: %d imported objects; largest mesh = %s (%.1f cm); others: %s"
            % (len(imported), tmp_path.split("/")[-1], cands[0][0],
               ", ".join(rejected[:3] + [c[1].split("/")[-1] for c in cands[1:3]])))
    # get_triangle_count() is NOT reliable in this build: the probe read tris=None for all
    # nine pre-existing park assets, so it is reported as unavailable and is NEVER the
    # pass/fail gate.  Bounds are the gate.  A "verified" triangle count here would be a
    # fabricated number.
    tris = None
    try:
        t = sm.get_triangle_count()
        tris = int(t) if t is not None else None
    except Exception:  # noqa: BLE001
        tris = None
    b = sm.get_bounds()
    org, ext = b.origin, b.box_extent
    size = (ext.x * 2.0, ext.y * 2.0, ext.z * 2.0)
    if max(size) < 0.1:
        return None, "degenerate: size_cm=%s (tris=%s)" % ([round(s, 2) for s in size], tris)

    final = "%s/%s" % (folder, dest_name)
    # A previous run may have left the asset at the final path, in which case rename AND
    # duplicate both fail.  That is the "reused asset path" trap in its other guise: the
    # old one is deleted and the fresh, just-verified one takes its place.
    if unreal.EditorAssetLibrary.does_asset_exist(final):
        if not unreal.EditorAssetLibrary.delete_asset(final):
            return None, "final path %s exists and could not be deleted" % final
        out("    note: deleted a stale asset at %s before moving into place" % final)
    if not unreal.EditorAssetLibrary.rename_asset(tmp_path, final):
        return None, "rename %s -> %s failed" % (tmp_path, final)
    final_asset = unreal.load_asset(final)
    if final_asset is None:
        return None, "post-move load_asset(%s) returned None" % final
    return {"path": final, "tris": tris,
            "size_cm": [round(s, 1) for s in size],
            "origin_cm": [round(org.x, 1), round(org.y, 1), round(org.z, 1)]}, None


_PIN_PROBE = {}


def probe_output_pins():
    """One-shot, INFORMATIONAL probe.  It deliberately does NOT choose the pin name.

    `connect_material_property` returns a bare `False` on a pin-name miss and never says
    which names it looked for, so the rule is to probe and print.  But the authoritative
    answer is in the engine source, not in a Python enumeration, so this function only
    REPORTS what it can see and `_wire_material` uses the source-derived name.

    AUTHORITATIVE, from the engine on this machine:
      Engine/Source/Editor/MaterialEditor/Private/MaterialEditingLibrary.cpp:81-96
        static int32 GetExpressionOutputIndexByName(UMaterialExpression* Expression,
                                                   const FName OutputName)
        ...
        // Return first output if no name specified
        else if (OutputName.IsNone()) { Result = 0; }
      and :915  int32 FromIndex = GetExpressionOutputIndexByName(FromExpression,
                                                                *FromOutputName);
      ConnectMaterialProperty returns false iff FromIndex == INDEX_NONE.
    So an EMPTY output name is not a guess -- it is the documented way to say "the first
    output", which is RGB on MaterialExpressionConstant3Vector and the value on
    MaterialExpressionConstant.
    """
    if _PIN_PROBE.get("done"):
        return _PIN_PROBE
    _PIN_PROBE["done"] = True
    out("  --- OUTPUT PIN NOTE (one-shot) ---")
    out("    engine: MaterialEditingLibrary.cpp:91-96 'Return first output if no name"
        " specified'")
    out("    -> an EMPTY output name is the documented way to take output 0, and")
    out("       ConnectMaterialProperty returns false iff the name resolves to INDEX_NONE.")
    out("    -> so '' is used, with a candidate fallback list in case a class needs more.")
    for label, cls, prop, colour in (
            ("Constant3Vector", unreal.MaterialExpressionConstant3Vector, "constant", True),
            ("Constant", unreal.MaterialExpressionConstant, "r", False)):
        seen = "n/a"
        try:
            tools = unreal.AssetToolsHelpers.get_asset_tools()
            scratch = tools.create_asset("_GN_ArtPass_PinProbe", DEST, None,
                                        unreal.MaterialFactoryNew())
            if scratch is not None:
                n = unreal.MaterialEditingLibrary.create_material_expression(
                    scratch, cls, -400, 0)
                if n is not None:
                    for meth in ("get_outputs", "outputs"):
                        fn = getattr(n, meth, None)
                        if fn is not None:
                            try:
                                seen = str(fn())
                            except Exception as e:  # noqa: BLE001
                                seen = "<%s: %s>" % (meth, e)
                            break
                    else:
                        seen = "<this class exposes no get_outputs in Python>"
                else:
                    seen = "<create_material_expression returned None>"
                unreal.EditorAssetLibrary.delete_asset(scratch.get_path_name())
        except Exception as e:  # noqa: BLE001
            seen = "<probe raised %s>" % e
        _PIN_PROBE[label] = seen
        out("    PROBE %-14s outputs: %s" % (label, seen))
    return _PIN_PROBE


def _connect_first(ec, node, prop, candidates):
    """Try each candidate output name until one connects.  Reports which one worked.

    candidates[0] is '' -- the engine-documented 'first output' (see probe_output_pins).
    The rest are fallbacks for a class that exposes named outputs instead.
    """
    for c in candidates:
        try:
            if ec.connect_material_property(node, c, prop):
                return c
        except Exception:  # noqa: BLE001
            continue
    return None


def _wire_material(m, name, base_color, roughness, two_sided_foliage, emissive):
    """Wire (or RE-wire) a material's constant inputs.  Idempotent.

    The contract that was got wrong first time, measured here:
    `MaterialEditingLibrary.connect_material_property(node, output, X)` takes a
    `MaterialProperty` ENUM as X, NOT a read of the property off the material.  Passing
    `m.get_editor_property("base_color")` raises
        Material: Failed to find property 'base_color' for attribute 'base_color' on 'Material'
    and `m.get_editor_property("roughness")` raises
        Property 'Roughness' for attribute 'roughness' on 'Material' is protected and cannot be read
    -- and because the exception is swallowed, the material is SAVED with its inputs
    unwired, which is the same half-wired state that shipped the broken M_Park_Foliage.
    """
    ec = unreal.MaterialEditingLibrary
    try:
        m.set_editor_property("two_sided", bool(two_sided_foliage))
    except Exception as e:  # noqa: BLE001
        out("  WARN %s two_sided: %s" % (name, e))
    try:
        m.set_editor_property("shading_model",
                              unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE
                              if two_sided_foliage
                              else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    except Exception as e:  # noqa: BLE001
        out("  WARN %s shading_model: %s" % (name, e))

    MP = unreal.MaterialProperty
    wired, failed = [], []

    def constant3v(colour):
        n = ec.create_material_expression(m, unreal.MaterialExpressionConstant3Vector,
                                          -600, 0)
        n.set_editor_property("constant", unreal.LinearColor(colour[0], colour[1],
                                                              colour[2], 1.0))
        return n

    def constant1(v):
        n = ec.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 240)
        n.set_editor_property("r", float(v))
        return n

    # base colour -- REQUIRED.  Without it the material renders black.
    try:
        node = constant3v(base_color)
        pin = _connect_first(ec, node, MP.MP_BASE_COLOR, ["", "RGB", "Color", "Value"])
        if pin is not None:
            wired.append("base_color(pin=%r)" % pin)
        else:
            failed.append("base_color: no candidate pin name connected")
    except Exception as e:  # noqa: BLE001
        failed.append("base_color(%s)" % e)

    try:
        node = constant1(roughness)
        pin = _connect_first(ec, node, MP.MP_ROUGHNESS, ["", "Value", "R", "Result"])
        if pin is not None:
            wired.append("roughness(pin=%r)" % pin)
        else:
            failed.append("roughness: no candidate pin name connected")
    except Exception as e:  # noqa: BLE001
        failed.append("roughness(%s)" % e)

    if emissive is not None:
        try:
            node = constant3v((emissive[0], emissive[1], emissive[2]))
            pin = _connect_first(ec, node, MP.MP_EMISSIVE_COLOR, ["", "RGB", "Color"])
            if pin is not None:
                wired.append("emissive_color(pin=%r)" % pin)
            else:
                failed.append("emissive_color: no candidate pin name connected")
        except Exception as e:  # noqa: BLE001
            failed.append("emissive_color(%s)" % e)

    for f in failed:
        out("  WIRE-FAIL %s: %s" % (name, f))
    return wired, failed


def _make_simple_material(name, base_color, roughness, two_sided_foliage=False,
                          emissive=None, folder=DEST):
    """A MINIMAL material, on purpose.

    The prior lane's author_foliage_material.py ended FAIL with 2 graph errors and 3
    unwired inputs (base_color, roughness, subsurface_color) on a 25-node noise graph,
    and it correctly refused to save a half-wired material.  This is the root-cause fix
    rather than another attempt at the same graph: a constant base colour, a constant
    roughness, and an optional constant emissive.  Nothing in it can fail to wire.

    Reused, not skipped: an existing asset at the path is RE-WIRED rather than trusted.
    Trusting it is how a broken material survives three sessions.
    """
    path = "%s/%s" % (folder, name)
    m = unreal.load_asset(path)
    if m is None:
        # Creation route, measured on THIS build.  `unreal.MaterialFactoryNew()` has NO
        # `create_material()` method in 5.8.3 -- it raises AttributeError.  The working
        # route is the one the project's own ingest script uses
        # (_staging/build/ingest_level_materials.py:1776-1778, :2482-2485):
        #   AssetToolsHelpers.get_asset_tools().create_asset(name, package, None, factory)
        # and the factory must be an INSTANCE -- handing it the CLASS raises
        # "Cannot nativize 'MaterialFactoryNew' as 'Factory' (ObjectProperty)".
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        m = tools.create_asset(name, folder, None, unreal.MaterialFactoryNew())
        if m is None:
            return None, ("AssetTools.create_asset(%s, %s, None, MaterialFactoryNew())"
                          " returned None" % (name, folder))
        m = unreal.load_asset(path) or m
    wired, failed = _wire_material(m, name, base_color, roughness,
                                  two_sided_foliage, emissive)
    try:
        unreal.EditorAssetLibrary.save_asset(path)
    except Exception as e:  # noqa: BLE001
        out("  WARN %s save: %s" % (name, e))
    if failed:
        return m, "unwired: %s" % failed
    return m, None


def _auto_scale(rec, target_h_cm):
    """Scale so the imported asset's Z size equals a real-world target height.

    The Poly Haven FBX units are not trustworthy a priori, and a wrong guess is exactly
    how a park ends up with a 3 m shrub.  So the scale is DERIVED from the size the import
    actually reported.  Returns (scale, note).
    """
    h = float(rec["size_cm"][2])
    if h <= 0.01:
        return 1.0, "size_cm Z was %.3f -- refusing to auto-scale, using 1.0" % h
    s = target_h_cm / h
    return s, "size_cm=%s -> scale %.4f for a %.0f cm target" % (rec["size_cm"], s, target_h_cm)


# target heights in cm, chosen from the level's own numbers where possible
TARGET_H_CM = {
    # The probe measured ALL ELEVEN park point lights at z = 700 cm.  So the housing is
    # scaled so its top lands at 7 m, which puts the emissive head exactly where the light
    # already is.  A 7 m post is tall for a park lamp, but the alternative -- a 4 m post
    # with the light floating 3 m above it -- is the bare-orb defect this pass exists to
    # fix, just relocated.
    "PH_street_lamp_01": 700.0,
    "PH_street_seating": 85.0,       # a bench seat is ~0.85 m
    "PH_shrub_01": 95.0,             # a park shrub ~0.95 m
    # PH_dead_tree_trunk is DELIBERATELY ABSENT.  Its measured import size is
    # [305.1, 27.8, 29.0] cm -- long in X, flat in Y and Z -- so the trunk is LYING DOWN,
    # not standing.  Auto-scaling on Z would have produced a 65 m fallen log.  It is placed
    # as a fallen log at scale ~1.2 (a ~3.7 m log) instead, which is what the asset is.
}

# Explicit per-asset scale, for assets whose measured orientation makes an auto-scale
# from the Z extent wrong.  Applied after TARGET_H_CM.
EXPLICIT_SCALE = {
    "PH_dead_tree_trunk": 1.2,
}


def apply():
    ok, how = load_level(LEVEL)
    out("load: ok=%s via %s" % (ok, how))
    if not ok:
        return 3
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    out("")
    out("=== MATERIALS ===")
    probe_output_pins()
    mats = {}
    for key, (mname, col, rough, two, em) in MATERIALS.items():
        a, err = _make_simple_material(mname, col, rough, two, em)
        if a is None or err:
            out("  %-20s PROBLEM: %s" % (mname, err or "None returned"))
        if a is not None:
            mats[key] = a
        out("  %-20s %s two_sided=%-5s" % (mname, "REUSED+REWIRED" if err is None else "",
                                           two))
    # reuse the park's own materials rather than adding look-alikes
    for key, path in REUSE_MATERIALS.items():
        a = unreal.load_asset(path)
        if a is None:
            out("  %-20s REUSE MISSING %s" % (key, path))
        else:
            mats[key] = a
            out("  %-20s reused existing %s" % (key, path))

    out("")
    out("=== IMPORT (fresh name -> verify -> move into place) ===")
    imported = {}
    for dest_name, (src_file, matkey) in IMPORTS.items():
        if not os.path.exists(src_file):
            out("  %-24s SOURCE MISSING %s" % (dest_name, src_file))
            continue
        rec, err = _import_fresh(src_file, dest_name)
        if rec is None:
            out("  %-24s IMPORT FAILED: %s" % (dest_name, err))
            continue
        imported[dest_name] = rec
        scale_note = ""
        if dest_name in EXPLICIT_SCALE:
            rec["scale"] = EXPLICIT_SCALE[dest_name]
            scale_note = ("EXPLICIT scale %.2f -- measured size %s is a FALLEN log"
                          " (long in X, flat in Z), so a Z-extent auto-scale is wrong"
                          % (rec["scale"], rec["size_cm"]))
        elif dest_name in TARGET_H_CM:
            s, scale_note = _auto_scale(rec, TARGET_H_CM[dest_name])
            rec["scale"] = s
        else:
            rec["scale"] = 100.0        # authored in metres
        out("  %-24s tris=%-8s size_cm=%-26s scale=%.4f  %s"
            % (dest_name, "n/a" if rec["tris"] is None else rec["tris"],
               rec["size_cm"], rec["scale"], scale_note))

    out("")
    out("=== PLAN (derived from the level, not hand-typed) ===")
    plan, notes = plan_placement()
    for nline in notes:
        out("  " + nline)
    out("  planned entries: %d" % len(plan))

    out("")
    out("=== PLACE ===")
    killed = 0
    for actor in list(eas.get_all_level_actors()):
        if "AAA_park" in [str(t) for t in actor.tags]:
            try:
                if eas.destroy_actor(actor):
                    killed += 1
            except Exception:  # noqa: BLE001
                pass
    out("  removed %d actors from a previous run of this pass (idempotent)" % killed)

    placed, failed = 0, 0
    for entry in plan:
        meshes = entry["mesh"] if isinstance(entry["mesh"], (tuple, list)) else [entry["mesh"]]
        matkeys = entry["mat"] if isinstance(entry["mat"], (tuple, list)) else [entry["mat"]]
        if len(matkeys) < len(meshes):
            matkeys = list(matkeys) + [matkeys[-1]] * (len(meshes) - len(matkeys))
        loc = unreal.Vector(entry["x"], entry["y"], entry["z"])
        rot = unreal.Rotator(pitch=entry.get("pitch", 0.0), yaw=entry.get("yaw", 0.0),
                             roll=entry.get("roll", 0.0))
        for i, mesh_name in enumerate(meshes):
            rec = imported.get(mesh_name)
            if rec is None:
                out("  SKIP %-30s mesh %s not imported" % (entry["name"], mesh_name))
                failed += 1
                continue
            sm = unreal.load_asset(rec["path"])
            if sm is None:
                out("  FAIL %-30s load_asset(%s) None" % (entry["name"], rec["path"]))
                failed += 1
                continue
            try:
                a = eas.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
            except Exception as e:  # noqa: BLE001
                out("  FAIL spawn %-24s %s" % (entry["name"], e))
                failed += 1
                continue
            if a is None:
                out("  FAIL spawn returned None %s" % entry["name"])
                failed += 1
                continue
            label = entry["name"] if len(meshes) == 1 else "%s_%s" % (
                entry["name"], ("Trunk", "Canopy")[i] if len(meshes) == 2 else str(i))
            a.set_actor_label(label)
            a.tags = list(a.tags) + [unreal.Name("AAA_park")]
            comps = a.get_components_by_class(unreal.StaticMeshComponent)
            if not comps:
                out("  FAIL %s has no StaticMeshComponent" % label)
                failed += 1
                continue
            comps[0].set_editor_property("static_mesh", sm)
            # COMPLETE transform, every field, set explicitly. (The old comment here
            # claimed set_actor_transform treats omitted fields as IDENTITY and blamed
            # it for a 27-actor zeroing; both claims were refuted 2026-10-07 — the
            # parameter is xform-complete with scale default (1,1,1), and the zeroing
            # cause is unknown. Explicit-everything stays as hygiene, not as a fix.)
            # SCALE, one source of truth (see :848-852).  The old fallback here was
            # rec.get("scale", 100.0) -- the metres->cm factor as a silent default,
            # which would shrink a CENTIMETRE mesh to a dot.  A metre mesh and a cm
            # mesh are both legal, so neither 100.0 nor 1.0 is a safe guess.  Prefer
            # the plan entry's own scale, else the scale the IMPORT loop derived
            # from TARGET_H_CM / EXPLICIT_SCALE, and if the asset's scale is unknown,
            # REFUSE loudly rather than assume.
            if entry.get("scale") is not None:
                s = float(entry["scale"])
            elif rec.get("scale") is not None:
                s = float(rec["scale"])
            else:
                out("  SKIP %-30s no known scale for mesh %s -- refusing the metres "
                    "default of 100 (it would shrink a cm mesh).  Add the asset to "
                    "TARGET_H_CM or EXPLICIT_SCALE." % (entry["name"], mesh_name))
                eas.destroy_actor(a)
                failed += 1
                continue
            a.set_actor_scale3d(unreal.Vector(s, s, s))
            a.set_actor_rotation(rot, False)   # 2nd arg teleport_physics is REQUIRED here
            a.set_actor_location(loc, False, True)
            mat = mats.get(matkeys[i])
            if mat is not None:
                try:
                    comps[0].set_material(0, mat)
                except Exception as e:  # noqa: BLE001
                    out("  WARN %s material: %s" % (label, e))
            else:
                out("  WARN %-30s NO MATERIAL -- that is default-material bleed" % label)
            placed += 1
    out("  placed=%d failed=%d of %d planned entries" % (placed, failed, len(plan)))

    out("")
    out("=== SAVE ===")
    saved = False
    for name in ("save_level", "save_map"):
        fn = getattr(unreal.EditorLoadingAndSavingUtils, name, None)
        if fn is None:
            continue
        try:
            fn(LEVEL)
            saved = True
            out("  saved via EditorLoadingAndSavingUtils.%s" % name)
            break
        except Exception as e:  # noqa: BLE001
            out("  %s failed: %s" % (name, e))
    if not saved:
        try:
            unreal.EditorLevelLibrary.save_current_level()
            saved = True
            out("  saved via EditorLevelLibrary.save_current_level")
        except Exception as e:  # noqa: BLE001
            out("  save_current_level failed: %s" % e)
    out("  SAVE %s" % ("OK" if saved else "FAILED"))
    return 0 if (saved and placed and not failed) else 1


if __name__ == "__main__":
    code = 99
    try:
        if not IN_EDITOR:
            # plain python, no editor: stdout is the evidence
            sys.exit(genobj())
        code = main()
    except Exception:  # noqa: BLE001
        out("EXCEPTION")
        out(traceback.format_exc())
        code = 1
    try:
        with open(OUT_TXT, "w", encoding="utf-8") as f:
            f.write("\n".join(_lines) + "\n")
        with open(RESULT, "w", encoding="utf-8") as f:
            f.write("=== BEGIN ART-PASS-PARK ===\nexit=%d\n" % code)
            f.write("\n".join(_lines) + "\n")
            f.write("=== END ART-PASS-PARK ===\n")
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    unreal.log("ART_PASS_PARK exit=%d" % code)
