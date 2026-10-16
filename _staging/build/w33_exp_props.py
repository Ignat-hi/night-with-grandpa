import bpy
rna = bpy.ops.export_scene.fbx.get_rna_type()
names = sorted([p.identifier for p in rna.properties if not p.identifier.startswith("_")])
print("W33-EXPORTER-PROPS " + ",".join(names), flush=True)
for key in ("scale", "unit", "axis", "bake", "orient", "scale_options"):
    print("W33-EXPORTER-GROUP " + key + ": " +
          ",".join(n for n in names if key in n), flush=True)
