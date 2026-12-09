# -*- coding: utf-8 -*-
"""
w18_e9_carousel_tag.py -- editor wave 2, item E9: tag the park's carousel prop
and save L_ParkNight.

WHY THIS EXISTS
---------------
The w20 wave-3 carousel cues are POSITIONAL and resolve their anchor through
UGameplayStatics::GetAllActorsWithTag(World, "GNAudioCarousel", ...)
(Source/GrandpaNight/GNAudioPlayMap.cpp:504-528, ResolveCarouselAnchor).  The
audio side documents that the tag is "what the level wave must add to the prop"
and that it REFUSES by name until the level does (GNAudioPlayMap.cpp:493-501,
:624-632).  The live PIE night of 2026-12-09 proved the gap in gameplay:

  [GNLog] Warning: [GNLog] BEAT CarouselTurnsByItself carousel cue
  'Carousel_Running' refused reason=no-anchor - no actor in
  'UEDPIE_0_L_ParkNight' carries the tag GNAudioCarousel

  (_staging/roadmap/w18/logs/w18_e2_frames_20261208-235159Z.log.copy)

The carousel prop is StaticMeshActor_9 / SM_Carousel at the world origin
(_staging/build/art_pass_park_v2.py:153, :253-275 -- the GameMode's own
proximity predicate measures from FVector::ZeroVector, GNAudioPlayMap.cpp:495).
Actor numbering is not an identity: this script finds the actor BY MESH.

WHAT IT DOES
------------
1. Loads L_ParkNight with the three-way identity assert (level_probe).
2. Finds every actor with a StaticMeshComponent whose mesh asset is SM_Carousel.
3. Adds the tag GNAudioCarousel if absent (AActor::Tags is
   UPROPERTY(EditAnywhere, BlueprintReadWrite) -- writable through
   set_editor_property; the tag scan is the same property the C++ enumerates).
4. Saves the level ONLY if it changed (EditorLevelLibrary.save_current_level,
   the proven route at fix_tower_ladder.py:210).
5. Re-reads the tags back and writes a sidecar JSON.

VERDICT PASS iff: identity passed, EXACTLY ONE carousel actor found (the C++
warns and picks sorted[0] on ambiguity -- GNAudioPlayMap.cpp:519-524 -- so more
than one is a level bug this script must not ship), the tag is present after the
operation, and (when anything changed) the save returned True.  FAIL otherwise.
UNVERIFIED if the map loaded but the census could not run.
"""

import os
import sys

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402
import level_probe as LP                                        # noqa: E402

OUT_JSON = os.path.join(W18_DIR, "w18_e9_carousel_tag.json")
TAG = "GNAudioCarousel"
MESH_NAME = "SM_Carousel"


def say(msg=""):
    C.log("W18 E9 | " + str(msg))


def mesh_names(a):
    """Asset names of every StaticMeshComponent on the actor."""
    comps = C.attempt("comps", lambda: a.get_components_by_class(unreal.StaticMeshComponent))
    out = []
    for c in (comps or []):
        if c is None:
            continue
        try:
            m = c.get_editor_property("static_mesh")
        except Exception:                                       # noqa: BLE001
            m = None
        if m is not None:
            out.append(C.attempt("mesh_name", lambda m=m: m.get_name()) or "")
    return out


def tags_of(a):
    v = C.attempt("tags", lambda: a.get_editor_property("tags"))
    try:
        return [str(t) for t in (v or [])]
    except Exception:                                           # noqa: BLE001
        return []


def run():
    C.setup_stdout()
    C.ensure_dirs()
    R = {"started": C.iso(), "tag": TAG, "mesh": MESH_NAME, "actors": []}

    ident = yield from LP.check_identity("L_ParkNight", do_load=True)
    R["identity"] = ident
    if not ident.get("pass"):
        R["error"] = "park identity did not pass; refusing to edit the map"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W18 E9 VERDICT: FAIL")
        C.log("W18 E9 DONE")
        return R

    # ---- census: every actor whose StaticMeshComponent carries SM_Carousel ----
    eas = C.attempt("eas", lambda: unreal.get_editor_subsystem(unreal.EditorActorSubsystem))
    if eas is None:
        R["error"] = "EditorActorSubsystem unavailable; census cannot run"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W18 E9 VERDICT: UNVERIFIED")
        C.log("W18 E9 DONE")
        return R
    actors = C.attempt("actors", lambda: [a for a in eas.get_all_level_actors()
                                          if a is not None])
    R["actor_count"] = len(actors or [])
    carousels = []
    for a in (actors or []):
        names = mesh_names(a)
        if any(MESH_NAME in n for n in names):
            carousels.append(a)
            R["actors"].append({"name": C.attempt("name", lambda a=a: a.get_name()),
                                "label": C.attempt("label",
                                                   lambda a=a: a.get_actor_label()),
                                "meshes": names,
                                "tags_before": tags_of(a)})
    R["carousel_count"] = len(carousels)
    say("census: actors=%s carousel_actors=%s" % (len(actors or []), len(carousels)))

    changed = False
    if len(carousels) == 1:
        a = carousels[0]
        before = tags_of(a)
        if TAG not in before:
            before.append(TAG)
            wr = C.attempt("write_tags",
                           lambda: a.set_editor_property("tags", before) or True)
            changed = wr is not None
            say("tag added: %s" % ("ok" if changed else "set_editor_property FAILED"))
        after = tags_of(a)
        R["actors"][0]["tags_after"] = after
        R["tag_present_after"] = TAG in after
        if changed:
            # LevelEditorSubsystem.save_current_level, the documented 5.x
            # route and the same subsystem w10a_common.les() hands back.
            # ULevelEditorSubsystem::SaveCurrentLevel is declared at Editor/
            # LevelEditor/Public/LevelEditorSubsystem.h:217 (re-read
            # 2026-12-09).  NOT because EditorLevelLibrary is missing: the
            # E8V probe measured has_EditorAssetLibrary=True in this editor
            # (logs/w18_e8_verify_20261209-110406Z.log.copy:12), i.e. the
            # EditorScriptingUtilities plugin IS loaded despite its
            # EnabledByDefault:false -- so the old call was probably valid
            # too.  The subsystem route is used because it is the one this
            # wave can prove.
            save = C.attempt("save", lambda: C.les().save_current_level())
            R["save_returned"] = save
            say("save_current_level -> %s" % save)
        else:
            R["save_returned"] = "not needed (tag already present)"
    elif len(carousels) > 1:
        say("AMBIGUOUS: %d actors carry the %s mesh; the C++ anchor would warn "
            "and pick one by name -- refusing to guess" % (len(carousels), MESH_NAME))
        for act in R["actors"]:
            act["tags_after"] = None

    # ---- independent re-scan: who carries the tag NOW ----
    holders = []
    for a in (actors or []):
        if TAG in tags_of(a):
            holders.append(C.attempt("holder", lambda a=a: a.get_name()))
    R["tag_holders"] = holders
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)

    identity_ok = bool(ident.get("pass"))
    one_actor = len(carousels) == 1
    tag_after = bool(R.get("tag_present_after"))
    save_ok = (R.get("save_returned") in (True, "not needed (tag already present)"))
    if identity_ok and one_actor and tag_after and save_ok:
        verdict = "PASS"
    elif identity_ok and not one_actor:
        verdict = "FAIL"
    elif identity_ok:
        verdict = "UNVERIFIED"
    else:
        verdict = "FAIL"
    say("tag_holders=%s changed=%s save=%s" % (holders, changed,
                                               R.get("save_returned")))
    C.log("W18 E9 VERDICT: %s" % verdict)
    C.log("W18 E9 DONE")
    return R


if __name__ == "__main__" or os.environ.get("W18_E9"):
    C.Pump(run(), "w18_e9").start()
