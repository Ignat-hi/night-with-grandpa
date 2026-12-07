"""W94 fix3: zero GN_Endo's animated -90deg rotation too (fix2 only patched the static Model rotation)."""
import json

SRC = r'E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.json'
DST = r'E:\GNight\_staging\w35globals\gn_v43_fix3.json'

j = json.load(open(SRC, encoding='utf-8'))
report = {'model_lcl_rot': 0, 'anim_rot_curves': 0, 'curve_default': 0, 'node_default': 0}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def is_neg90(v):
    return isinstance(v, float) and abs(v + 90.0) < 1e-3


objs = [n for n in j if n[0] == 'Objects'][0]
conns = [n for n in j if n[0] == 'Connections'][0]
id2name = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'Model'}
id2chan = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'AnimationCurveNode'}
endo_id = next(i for i, n in id2name.items() if n.startswith('GN_Endo'))
print('GN_Endo id:', endo_id)
op = []
for o in kids(conns):
    if o[0] == 'C':
        c = o[1]
        if c[0] == 'OP':
            op.append((c[1], c[2], c[3]))
node2model = {src: (dst, prop) for src, dst, prop in op if dst in id2name}
curve_nodes = {src for src, (dst, prop) in node2model.items() if dst == endo_id}
print('GN_Endo curve nodes:', sorted(curve_nodes))
rot_nodes = {n for n in curve_nodes if id2chan.get(n, '').startswith('R::')}
print('GN_Endo rotation curve nodes:', sorted(rot_nodes))
curve2node = {src: dst for src, dst, prop in op if dst in rot_nodes}
print('GN_Endo rotation curves:', sorted(curve2node.keys()))

# fix the static Model rotation too
for o in kids(objs):
    if o[0] == 'Model':
        lbl = o[1][1] if len(o[1]) > 1 else ''
        if lbl == 'GN_Endo::Model':
            for q in kids(o):
                if q[0] == 'Properties70':
                    for p in kids(q):
                        if p[0] == 'P' and isinstance(p[1], list) and p[1][0] == 'Lcl Rotation':
                            for i in range(4, len(p[1])):
                                if is_neg90(p[1][i]):
                                    p[1][i] = 0.0
                                    report['model_lcl_rot'] += 1

for o in kids(objs):
    if o[0] == 'AnimationCurve':
        if o[1][0] in curve2node:
            for q in kids(o):
                if q[0] == 'KeyValueFloat':
                    arr = q[1][0] if isinstance(q[1], list) else q[1]
                    for i in range(len(arr)):
                        if is_neg90(arr[i]):
                            arr[i] = 0.0
                            report['anim_rot_curves'] += 1
                if q[0] == 'Default':
                    v = q[1][0] if isinstance(q[1], list) else q[1]
                    if is_neg90(v):
                        q[1] = [0.0]
                        report['curve_default'] += 1

for o in kids(objs):
    if o[0] == 'AnimationCurveNode' and o[1][0] in rot_nodes:
        for q in kids(o):
            if q[0] == 'Properties70':
                for p in kids(q):
                    if p[0] == 'P' and isinstance(p[1], list) and p[1][0] in ('d|X', 'd|Y', 'd|Z'):
                        for i in range(4, len(p[1])):
                            if is_neg90(p[1][i]):
                                p[1][i] = 0.0
                                report['node_default'] += 1

with open(DST, 'w', encoding='utf-8') as fh:
    json.dump(j, fh)
print('wrote', DST)
print('report', report)
