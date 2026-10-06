import unreal
say = lambda m: unreal.log("[PROBE] " + str(m))
t = unreal.AssetImportTask()
props = [p for p in dir(t) if not p.startswith("_")]
say("AssetImportTask exposes %d members:" % len(props))
for i in range(0, len(props), 6):
    say("   " + ", ".join(props[i:i+6]))
# Anything that smells like size / texture settings:
hits = [p for p in props if any(k in p.lower() for k in ("size", "tex", "lod", "option", "setting", "autom"))]
say("size/texture/option-related: %s" % ", ".join(hits))
say("DONE")