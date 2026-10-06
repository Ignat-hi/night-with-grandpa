import unreal
say = lambda m: unreal.log("[LT] " + str(m))
for n in ("LightColor", "Color", "LinearColor"):
    say("unreal.%s exists: %s" % (n, hasattr(unreal, n)))
for n in ("LightColor", "Color", "LinearColor"):
    if hasattr(unreal, n):
        t = getattr(unreal, n)
        try:
            say("  %s members: %s" % (n, [m for m in dir(t) if not m.startswith('_')][:14]))
        except Exception as e:
            say("  %s dir failed: %s" % (n, e))
say("DONE")