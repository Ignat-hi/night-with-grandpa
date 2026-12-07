import json
import sys

PATH = sys.argv[1]
j = json.load(open(PATH, encoding='utf-8'))


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


objs = [n for n in j if n[0] == 'Objects'][0]
conns = [n for n in j if n[0] == 'Connections'][0]
id2name = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'Model'}
id2chan = {o[1][0]: o[1][1] for o in kids(objs) if o[0] == 'AnimationCurveNode'}
endo_id = next(i for i, n in id2name.items() if n.startswith('GN_Endo'))
endo_t_id = endo_id
op = []
for o in kids(conns):
    if o[0] == 'C':
        c = o[1]
        if c[0] == 'OP':
            op.append((c[1], c[2], c[3]))
node2model = {src: (dst, prop) for src, dst, prop in op if dst in id2name}
curve2node = {src: dst for src, dst, prop in op if id2chan.get(src) is None}
id2curve = {o[1][0]: o for o in kids(objs) if o[0] == 'AnimationCurve'}


def show(title, filter_):
    print('===', title)
    for cn, (model, prop) in node2model.items():
        if model != endo_t_id:
            continue
        if not filter_(prop):
            continue
        ch = id2chan.get(cn, '?')
        for src, dst in curve2node.items():
            if dst == cn and src in id2curve:
                c = id2curve[src]
                kfv = [q for q in kids(c) if q[0] == 'KeyValueFloat']
                arr = kfv[0][1][0] if kfv else []
                print('   node %s prop=%s chan=%s keys=%d vals=%s' % (
                    id2name.get(model, '?'), prop, ch, len(arr), [round(v, 4) for v in arr[:6]]))


show('GN_Endo Lcl Translation / Rotation / Scaling curves', lambda p: True)
