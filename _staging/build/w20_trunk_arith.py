# Derive the mesh's own local bounds from the two identity-readable actors, and
# prove the live scale IS 520/local_Z (the axis="z" bug), not 1.000.
s = 4.933586
a02 = [1999.83, 521.29, 519.86]   # AAA_Dead_02, rot (0,0,0)
a08 = [519.86, 521.29, 1999.83]   # AAA_Dead_08, rot (0,-90,0)
loc_a02 = [v/s for v in a02]
loc_a08 = {  # pitch -90: world X<-local Z, world Y<-local Y, world Z<-local X
    "x": loc_a02[2], "y": loc_a02[1], "z": loc_a02[0]}
print("local bounds from AAA_Dead_02 (rot 0)      : %s" % [round(v,3) for v in loc_a02])
print("local bounds implied by AAA_Dead_08 (rot-90): %s" % [round(loc_a08[k],3) for k in "xyz"])
resid = max(abs(loc_a02[i]-loc_a08[k]) for i,k in enumerate("xyz"))
print("agreement of the two independent actors    : %.4f cm" % resid)
print()
print("axis='z' prediction  scale = 520 / local_Z = 520 / %.3f = %.6f   (live %.6f)"
      % (loc_a02[2], 520.0/loc_a02[2], s))
print("axis='x' fix         scale = 520 / local_X = 520 / %.3f = %.6f" % (loc_a02[0], 520.0/loc_a02[0]))
print("brief's 'scale 0.260' would give X = %.1f cm  <-- NOT 5.2 m" % (0.260*loc_a02[0]))
print("ratio form: current_scale x 520/live_AABB_X = %.6f x %.6f = %.6f"
      % (s, 520.0/1999.83, s*(520.0/1999.83)))
print()
print("AXIS DECISIVE CHECK -- what scale does the FIXED mesh need so its X reads 366?")
print("   %.6f x %.3f = %.2f cm" % (520.0/loc_a02[0], loc_a02[0], (520.0/loc_a02[0])*loc_a02[0]))
