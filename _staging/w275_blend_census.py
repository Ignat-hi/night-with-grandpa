import bpy, sys
path = r"E:/GNight/Art/WIP/GN_Endo_v46_ClothPrep.blend"
bpy.ops.wm.open_mainfile(filepath=path)
print("=== OBJECTS ===")
for o in bpy.data.objects:
    if o.type != 'MESH':
        print("%-34s %-9s" % (o.name, o.type))
        continue
    m = o.data
    mods = ",".join("%s(%s)" % (md.type, getattr(md, "object", "") or "") for md in o.modifiers)
    print("%-34s MESH v=%-6d f=%-6d groups=%-3d dims=(%.1f,%.1f,%.1f) mods=%s" % (
        o.name, len(m.vertices), len(m.polygons), len(o.vertex_groups),
        o.dimensions.x, o.dimensions.y, o.dimensions.z, mods))
    if len(o.vertex_groups) and len(m.vertices):
        # weight coverage
        wv = 0
        for v in m.vertices[:20000]:
            if any(g.weight > 0.0 for g in v.groups):
                wv += 1
        print("    weighted verts: %d / %d" % (wv, len(m.vertices)))
        print("    groups: %s" % ", ".join(g.name for g in o.vertex_groups[:12]))
print("=== MATERIALS on meshes ===")
for o in bpy.data.objects:
    if o.type == 'MESH':
        print("%-34s %s" % (o.name, [ms.material.name if ms.material else None for ms in o.material_slots]))
