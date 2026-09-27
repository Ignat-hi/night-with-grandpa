# Cloth / jaw deformation measurement on v44.
# Protocol (stated explicitly, because the prior lane's is not recorded):
#   A) jaw  -> rotate pose bone 'jaw' 30 deg about its local X (hinge),
#              measure 3D travel of face-slot verts weighted to 'jaw'
#   B) pelvis -> translate 'pelvis' +0.10 m world Z, measure travel of
#              cloth-slot verts in the hem band (lowest 40 mm of the cape)
#   C) pelvis -> rotate 'pelvis' 20 deg about world Y, same measurement
# Travel = |posed - rest| per vertex, in mm. Rest = all pose bones cleared.
import bpy, bmesh, math
from mathutils import Vector

dg = bpy.context.evaluated_depsgraph_get()
arm = bpy.data.objects["GN_Endo"]
ob  = bpy.data.objects["GN_Grandpa"]
me  = ob.data

# ---- classify verts -----------------------------------------------------
face_idx, cloth_idx = set(), set()
for p in me.polygons:
    tgt = face_idx if p.material_index == 0 else (cloth_idx if p.material_index == 2 else None)
    if tgt is None:
        continue
    for li in p.loop_indices:
        tgt.add(me.loops[li].vertex_index)

def wgroup(vi):
    return None

# dominant-bone lookup, materialised into a plain dict BEFORE freeing the bmesh
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table()
dl = bm.verts.layers.deform.active
names = [g.name for g in ob.vertex_groups]
DOM = {}
for v in bm.verts:
    best, bw = None, 0.0
    if dl:
        for gi, w in v[dl].items():
            if w > bw:
                bw = w
                best = names[gi]
    DOM[v.index] = (best, bw)
bm.free()

def dom_bone(vi):
    return DOM[vi]

chin = [vi for vi in face_idx if dom_bone(vi)[0] == "jaw"]
zmin_face = min(me.vertices[vi].co.z for vi in chin) if chin else 0
chin = [vi for vi in chin if me.vertices[vi].co.z < zmin_face + 0.03]
cloth_z = [me.vertices[vi].co.z for vi in cloth_idx]
zmin_c = min(cloth_z)
hem = [vi for vi in cloth_idx if me.vertices[vi].co.z < zmin_c + 0.040]
pelvis_w = [vi for vi in hem if dom_bone(vi)[0] == "pelvis"]

print("chin verts (jaw bone, bottom 30mm):", len(chin))
print("hem verts  (cloth, bottom 40mm):", len(hem), " of which pelvis-dominant:", len(pelvis_w))
print("hem z range: %.4f .. %.4f" % (zmin_c, zmin_c + 0.040))

def clear_pose():
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def snap(idxs):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    out = {vi: Vector((m.vertices[vi].co.x, m.vertices[vi].co.y, m.vertices[vi].co.z)) for vi in idxs}
    ev.to_mesh_clear()
    return out

def travel(rest, now):
    ds = [(now[vi] - rest[vi]).length * 1000.0 for vi in rest]
    ds.sort()
    n = len(ds)
    return dict(mean=sum(ds)/n, mx=ds[-1], mn=ds[0],
                med=ds[n//2], p90=ds[int(n*0.9)])

clear_pose()
rest_chin = snap(chin)
rest_hem = snap(hem)

# ---- A) jaw 30 deg ------------------------------------------------------
arm.pose.bones["jaw"].rotation_euler = (math.radians(30.0), 0.0, 0.0)
bpy.context.view_layer.update()
ta = travel(rest_chin, snap(chin))
print("\nA) jaw +30 deg local X  -> chin travel mm: mean %.2f  median %.2f  p90 %.2f  max %.2f"
      % (ta["mean"], ta["med"], ta["p90"], ta["mx"]))
clear_pose()

# ---- B) pelvis translate +0.10 world Z ---------------------------------
arm.pose.bones["pelvis"].location = (0.0, 0.0, 0.10)
bpy.context.view_layer.update()
tb = travel(rest_hem, snap(hem))
print("B) pelvis +0.10 m Z      -> hem  travel mm: mean %.2f  median %.2f  p90 %.2f  max %.2f"
      % (tb["mean"], tb["med"], tb["p90"], tb["mx"]))
clear_pose()

# ---- C) pelvis rotate 20 deg about world Y -----------------------------
pb_ = arm.pose.bones["pelvis"]
pb_.rotation_mode = 'XYZ'
pb_.rotation_euler = (0.0, math.radians(20.0), 0.0)
bpy.context.view_layer.update()
tc = travel(rest_hem, snap(hem))
print("C) pelvis 20 deg Y       -> hem  travel mm: mean %.2f  median %.2f  p90 %.2f  max %.2f"
      % (tc["mean"], tc["med"], tc["p90"], tc["mx"]))
clear_pose()

# ---- D) does the hem follow the pelvis at all? -------------------------
print("\ncoupling check: hem verts whose dominant bone is pelvis: %d/%d" % (len(pelvis_w), len(hem)))
clear_pose()
print("pose restored; frame", bpy.context.scene.frame_current)
