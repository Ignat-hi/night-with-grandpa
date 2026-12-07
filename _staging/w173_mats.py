"""w173_mats.py -- what the three materials actually are, and whether UVs matter.

The answer decides the repair strategy: if the cloth and face are flat-coloured, a band can be
stretched freely; if they carry a 4K base colour + normal + ORM, a stretched band smears a visible
weave and the repair must not change UV density anywhere it can be seen.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w173_mats.py
"""

import bpy
import json
import os

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w173_mats.json"
R = {"materials": []}


def log(m):
    print("[w173] " + str(m))


def walk(node, depth, out):
    pad = "  " * depth
    kind = node.bl_idname
    extra = ""
    if kind == "ShaderNodeTexImage" and node.image:
        try:
            extra = " image=%s size=%s file=%s packed=%s" % (
                node.image.name, tuple(node.image.size), node.image.filepath,
                bool(node.image.packed_file))
        except Exception as exc:  # noqa: BLE001 - report, never swallow silently
            extra = " image=%s <error %s>" % (node.image.name, exc)
    if kind == "ShaderNodeBsdfPrincipled":
        try:
            extra = " base=%s rough=%.3f metal=%.3f" % (
                tuple(round(c, 3) for c in node.inputs["Base Color"].default_value),
                node.inputs["Roughness"].default_value,
                node.inputs["Metallic"].default_value)
        except Exception as exc:  # noqa: BLE001
            extra = " <error %s>" % exc
    if kind == "ShaderNodeUVMap":
        extra = " uv=%s" % node.uv_map
    out.append("%s%s%s" % (pad, kind, extra))
    for i in node.inputs:
        for l in i.links:
            walk(l.from_node, depth + 1, out)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = o.data
    for m in me.materials:
        if m is None:
            continue
        entry = {"name": m.name, "use_nodes": m.use_nodes,
                 "use_backface_culling": m.use_backface_culling,
                 "blend_method": getattr(m, "blend_method", None),
                 "nodes": []}
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.bl_idname in ("ShaderNodeOutputMaterial",):
                    for i in n.inputs:
                        for l in i.links:
                            walk(l.from_node, 0, entry["nodes"])
        R["materials"].append(entry)
        log("material %-10s nodes=%d backface_cull=%s blend=%s" % (
            m.name, len(entry["nodes"]), m.use_backface_culling, entry["blend_method"]))
        for line in entry["nodes"]:
            log("   " + line)

    log("images in file: %d" % len(bpy.data.images))
    for im in bpy.data.images:
        try:
            log("   image %s size=%s filepath=%s" % (im.name, tuple(im.size), im.filepath))
        except Exception as exc:  # noqa: BLE001
            log("   image %s <error %s>" % (im.name, exc))

    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
