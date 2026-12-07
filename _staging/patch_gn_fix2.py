"""W94 fix2: zero GN_Endo's static + animated -90deg rotation on the cmanim3 base.

Rationale: the interactive 3-way compare showed
    cm36  (GN_Endo Lcl Rotation ~= 0)     -> UE import reads sphere=105.63, scales all 1
    cmanim (GN_Endo Lcl Rotation = -90)   -> UE import reads sphere=182.28 (bad bounds)
Original file is unusable (factor 1 m, GN_Endo scale 100), so we take the cm cmanim3 base
and null the container rotation instead of shipping cm36 (no animation data).
"""
import json
import sys

SRC = r'E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.json'
DST = r'E:\GNight\_staging\w35globals\gn_v43_fix2.json'

j = json.load(open(SRC, encoding='utf-8'))

report = {'model_lcl_rot': 0, 'anim_rot': 0, 'endo_scale': 0}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def is_neg90(v):
    return isinstance(v, float) and abs(v + 90.0) < 1e-3


endo_id = None
for root_ in j:
    if root_[0] != 'Objects':
        continue
    for o in kids(root_):
        if o[0] == 'Model' and o[1][0] != 0:
            lbl = o[1][1]
            if lbl == 'GN_Endo::Model':
                endo_id = o[1][0]

print('GN_Endo id:', endo_id)
assert endo_id is not None

for root_ in j:
    if root_[0] != 'Objects':
        continue
    for o in kids(root_):
        if not isinstance(o, list):
            continue
        # static model rotation
        if o[0] == 'Model':
            lbl = o[1][1]
            if lbl == 'GN_Endo::Model':
                for q in kids(o):
                    if q[0] == 'Properties70':
                        for p in kids(q):
                            if p[0] == 'P' and isinstance(p[1], list) and p[1][0] == 'Lcl Rotation':
                                for i in range(4, len(p[1])):
                                    if is_neg90(p[1][i]):
                                        p[1][i] = 0.0
                                        report['model_lcl_rot'] += 1
        # animation curve nodes wired to GN_Endo's rotation channel
        if o[0] == 'AnimationCurveGroup':
            print('AnimationCurveGroup found:', json.dumps(o)[:200])

# animation curve file scan: find curves connected to GN_Endo's Lcl Rotation nodes
objs = [n for n in j if n[0] == 'Objects'][0]
conns = [n for n in j if n[0] == 'Connections'][0]
op = []
for o in kids(conns):
    if o[0] == 'C':
        c = o[1]
        if c[0] == 'OP':
            op.append((c[1], c[2], c[3]))

# map curve -> curve node, curve node -> model
node2model = {}
for src, dst, prop in op:
    props = None
    for o in kids(objs):
        if o[0] == 'Model' and o[1][0] == dst:
            props = dst
            break
    if props is not None:
        node2model[src] = dst

endo_nodes = {src for src, dst in node2model.items() if dst == endo_id}
endo_curve_nodes = {dst for src, dst in node2model.items() if dst == endo_id}
print('GN_Endo animation curve nodes:', sorted(endo_curve_nodes))

curve2node = {}
for src, dst, prop in op:
    if src in endo_curve_nodes:
        continue
    curve2node[src] = dst

for o in kids(objs):
    if o[0] == 'AnimationCurveNode':
        if o[1][0] in endo_curve_nodes:
            lbl = o[1][1]
            ch = lbl.split('::')[0]
            if ch == 'R':
                print('GN_Endo rotation node %s chan=%s' % (o[1][0], ch))

# patch the R-channel curves targeting GN_Endo
anim_records = [o for o in kids(objs) if o[0] == 'AnimationCurve']
curve_to_node = {}
for src, dst, prop in op:
    curve_to_node[src] = dst
endo_rot_nodes = set()
for o in kids(objs):
    if o[0] == 'AnimationCurveNode' and o[1][0] in endo_curve_nodes:
        lbl = o[1][1]
        if lbl.split('::')[0] == 'R':
            endo_rot_nodes.add(o[1][0])
print('GN_Endo rotation curve nodes:', sorted(endo_rot_nodes))

for o in anim_records:
    dst = curve_to_node.get(o[1][0])
    if dst in endo_rot_nodes:
        for q in kids(o):
            if q[0] == 'KeyValueFloat':
                arr = q[1][0] if isinstance(q[1], list) else q[1]
                for i in range(len(arr)):
                    if is_neg90(arr[i]):
                        arr[i] = 0.0
                        report['anim_rot'] += 1
            if q[0] == 'Default' and is_neg90(q[1][0] if isinstance(q[1], list) else q[1]):
                q[1] = [0.0]
                report['anim_rot'] += 1

# and the AnimationCurveNode defaults for those rotation curves (d|X/d|Y/d|Z)
for o in kids(objs):
    if o[0] == 'AnimationCurveNode' and o[1][0] in endo_rot_nodes:
        for q in kids(o):
            if q[0] == 'Properties70':
                for p in kids(q):
                    if p[0] == 'P' and isinstance(p[1], list) and p[1][0] in ('d|X', 'd|Y', 'd|Z'):
                        for i in range(4, len(p[1])):
                            if is_neg90(p[1][i]):
                                p[1][i] = 0.0
                                report['anim_rot'] += 1

with open(DST, 'w', encoding='utf-8') as fh:
    json.dump(j, fh)
print('wrote', DST)
print('report', report)
