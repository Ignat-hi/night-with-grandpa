import sys
import unreal


def out(m):
    unreal.log("[W34F] " + str(m))
    print("[W34F] " + str(m), flush=True)


cdo = unreal.InterchangeFbxTranslatorSettings.get_default_object()
allprops = sorted([x for x in dir(cdo) if not x.startswith("_")])
out("nattrs=%d" % len(allprops))
for a in allprops:
    out("  " + a)
out("DONE")
