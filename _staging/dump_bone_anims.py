import json
import sys

PATH = sys.argv[1]
BONE = sys.argv[2]
j = json.load(open(PATH, encoding='utf-8'))


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


objs = [n for n in j if n[0] == 'Objects'][0]
conns = [n for n in j if n[0] == 'Connections'][0]
id2name = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'Model'}
id2chan = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'AnimationCurveNode'}
want_id = next((i for i, n in id2name.items() if n.startswith(BONE + '::')), None)
print('bone', BONE, 'id', want_id)
if want_id is None:
    sys.exit(0)
op = []
for o in kids(conns):
    if o[0] == 'C':
        c = o[1]
        if c[0] == 'OP':
            op.append((c[1], c[2], c[3]))
node2model = {src: (dst, prop) for src, dst, prop in op if dst in id2name}
curve2node = {src: dst for src, dst, prop in op}
id2curve = {o[1][0]: o for o in kids(objs) if o[0] == 'AnimationCurve'}
for cn, (model, prop) in node2model.items():
    if model != want_id:
        continue
    ch = id2chan.get(cn, '?')
    for src, dst in curve2node.items():
        if dst == cn and src in id2curve:
            c = id2curve[src]
            kfv = [q for q in kids(c) if q[0] == 'KeyValueFloat']
            arr = kfv[0][1][0] if kfv else []
            print('   prop=%s chan=%s keys=%d vals=%s' % (prop, ch.split('::')[0], len(arr), [round(v, 5) for v in arr[:8]]))
