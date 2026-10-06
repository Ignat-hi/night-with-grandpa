import unreal
R=[]
def p(*a):
    s=" ".join(str(x) for x in a); R.append(s); unreal.log("[W11F] "+s)
p("START")
try:
    unreal.EditorLevelLibrary.load_level("/Game/GrandpaNight/Maps/L_HomeDawn")
    W = unreal.EditorLevelLibrary.get_editor_world()
    p("editor world = %s" % W.get_name())
except Exception as e:
    p("load ERR %s" % str(e)[:120])
aa = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
try:
    cam = aa.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(0,0,500))
    comp = cam.get_component_by_class(unreal.CineCameraComponent)
    fov = float(comp.get_editor_property("field_of_view"))
    p("BARE CineCameraActor default field_of_view = %.4f  -> frame %.1f deg wide" % (fov, 2.0*fov))
    p("CERTIFIED SHOT_HALF_FOV_H              = 17.7000  -> frame 35.4 deg wide")
    p("ratio bare/certified = %.3f" % (fov/17.7))
    cam.destroy_actor()
except Exception as e:
    p("spawn ERR %s" % str(e)[:150])

# does ANY CineCameraActor exist in the editor world (spawnable template side)?
try:
    cams = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.CineCameraActor)
    p("CineCameraActor in EDITOR world = %d  names=%s" % (len(cams), [c.get_name() for c in cams]))
except Exception as e:
    p("census ERR %s" % str(e)[:150])

# read the CS_03_Dawn sequence's spawnable bindings, if any exist on the asset
for ap in ("/Game/GrandpaNight/Cutscenes/CS_03_Dawn", "/Game/GrandpaNight/Cutscenes/CS_02_Factory"):
    try:
        a = unreal.EditorAssetLibrary.load_asset(ap)
        if not a:
            p("%s -> NOT LOADED" % ap); continue
        p("%s -> %s" % (ap, a.get_class().get_name()))
        try:
            mb = a.get_editor_property("movie_scene")
            p("   movie_scene = %s" % (mb.get_name() if mb else None))
        except Exception as e:
            p("   movie_scene ERR %s" % str(e)[:90])
        for pr in ("spawnables","possessables"):
            try:
                v = a.get_editor_property(pr)
                p("   %s = %d" % (pr, len(v) if hasattr(v,'__len__') else -1))
            except Exception as e:
                p("   %s ERR %s" % (pr, str(e)[:70]))
    except Exception as e:
        p("%s ERR %s" % (ap, str(e)[:120]))
p("DONE")
try:
    open(r"E:\GNight\_staging\w11_fov.txt","w",encoding="utf-8").write("\n".join(R))
except Exception as e:
    unreal.log("WRITE FAIL %s"%e)