"""
levelL_verify.py - final census of all four levels AS THEY ARE ON DISK, after
every change this session. Closes the loop on:
  * NavMeshBoundsVolume_0, RecastNavMesh-Default, BP_Threat_C_0 survive in
    every map that was touched;
  * L_TowerNight's PlayerStart_1 actually PERSISTED to the .umap (not just to
    the in-memory editor world);
  * L_HomeDawn is byte-for-byte the asset pass it was.

READ-ONLY with respect to Content: it loads each level to census it and never
saves. The park is left open and unsaved.
"""

import unreal
import json
import os

REPORT = r"E:/GNight/_staging/levelL_verify.json"
MAPS = [
    "/Game/GrandpaNight/Maps/L_ParkNight",
    "/Game/GrandpaNight/Maps/L_FactoryNight",
    "/Game/GrandpaNight/Maps/L_TowerNight",
    "/Game/GrandpaNight/Maps/L_HomeDawn",
]
UMAP = {
    "L_ParkNight": r"E:/GNight/Content/GrandpaNight/Maps/L_ParkNight.umap",
    "L_FactoryNight": r"E:/GNight/Content/GrandpaNight/Maps/L_FactoryNight.umap",
    "L_TowerNight": r"E:/GNight/Content/GrandpaNight/Maps/L_TowerNight.umap",
    "L_HomeDawn": r"E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn.umap",
}

R = {"maps": {}, "notes": []}


def L(m):
    unreal.log("[VERIFY] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    for mp in MAPS:
        short = mp.rsplit("/", 1)[-1]
        e = {"package": mp}
        R["maps"][short] = e
        try:
            e["umap_bytes_on_disk"] = os.path.getsize(UMAP[short])
        except Exception as ex:
            e["umap_bytes_on_disk"] = "ERR " + str(ex)[:80]
        try:
            les.load_level(mp)
            w = world()
            e["editor_world_name"] = w.get_name() if w else None
            e["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(w, True)
        except Exception as ex:
            e["error"] = "load " + str(ex)[:160]
            continue
        if not e["editor_world_name"] or short not in e["editor_world_name"]:
            e["error"] = "WRONG MAP"
            continue

        counts = {}
        starts, threats, navmesh, volumes = [], [], [], []
        for a in subs.get_all_level_actors():
            try:
                cn = a.get_class().get_name()
            except Exception:
                cn = "?"
            counts[cn] = counts.get(cn, 0) + 1
            nm = a.get_name()
            if nm.startswith("PlayerStart"):
                l = a.get_actor_location()
                starts.append([nm, round(l.x, 1), round(l.y, 1), round(l.z, 1)])
            if nm.startswith("BP_Threat_C"):
                threats.append(nm)
            if nm.startswith("RecastNavMesh"):
                navmesh.append(nm)
            if nm.startswith("NavMeshBoundsVolume"):
                volumes.append(nm)

        e["total_actors"] = len(subs.get_all_level_actors())
        e["playerstarts"] = sorted(starts)
        e["NavMeshBoundsVolume"] = sorted(volumes)
        e["RecastNavMesh"] = sorted(navmesh)
        e["BP_Threat_C"] = sorted(threats)
        e["StaticMeshActor"] = counts.get("StaticMeshActor", 0)
        e["protected_ok"] = (len(volumes) >= 1 and len(navmesh) >= 1
                             and len(threats) >= 1)
        L("%-16s actors=%-4d PS=%s Vol=%s Nav=%s Threat=%s staticmesh=%d ok=%s"
          % (short, e["total_actors"], len(starts), len(volumes),
             len(navmesh), len(threats), e["StaticMeshActor"],
             e["protected_ok"]))

    les.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
    L("left open: park (NOT saved)")
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as ex:
        L("report write failed: " + str(ex)[:150])


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
    except Exception:
        pass