"""Read-only probe of the split .blend: how is GN_Cloak_Sim actually set up?
Decides whether the decimated sheet needs the armature to match the original FBX.
NEVER saves the .blend."""
import bpy

p = print


def main():
    bpy.ops.wm.open_mainfile(
        filepath=r"E:\GNight\_staging\blender\out\GN_Endo_v47_ClothSplit.blend")
    p("")
    p("blender %s" % bpy.app.version_string)
    p("=" * 74)
    p("OBJECTS")
    p("=" * 74)
    for o in bpy.data.objects:
        p("  %-22s type=%-10s verts=%s parent=%s"
          % (o.name, o.type,
             len(o.data.vertices) if o.type == "MESH" else "-",
             o.parent.name if o.parent else None))
        if o.type == "MESH":
            p("      modifiers: %s"
              % ([(m.name, m.type) for m in o.modifiers] or "none"))
            p("      vgroups: %s"
              % ([g.name for g in o.vertex_groups] or "none"))
            p("      color_attributes: %s"
              % ([(c.name, c.domain, c.data_type) for c in o.data.color_attributes]
                 or "none"))
    p("")
    p("ARMATURES")
    p("=" * 74)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            p("  %s : %d bones" % (o.name, len(o.data.bones)))
            p("      bones: %s" % [b.name for b in o.data.bones][:30])
    p("")
    p("SCENE units: scale_length=%s  length_unit=%s"
      % (bpy.context.scene.unit_settings.scale_length,
         bpy.context.scene.unit_settings.length_unit))
    p("fps=%s  frame=%d" % (bpy.context.scene.render.fps,
                            bpy.context.scene.frame_current))
    return 0


main()
