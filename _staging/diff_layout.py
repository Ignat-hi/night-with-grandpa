import json
import sys

FA = r'E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.json'
FB = r'E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.json'


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def all_nodes(r, path=()):
    for o in kids(r):
        path = path + (o[0],)
        yield o, path
        if len(o) > 3:
            yield from all_nodes(o, path)


def matrix_nodes(j):
    out = {}
    for root_ in j:
        if root_[0] != 'Objects':
            continue
        for o, p in all_nodes(root_):
            if o[0] == 'Pose':
                for pn in kids(o):
                    if pn[0] == 'PoseNode':
                        nid = pn[3][0][1][0]
                        m = [c for c in kids(pn) if c[0] == 'Matrix']
                        tm = [c for c in kids(pn) if c[0] == 'TransformLink']
                        out['PoseNode/%d/Matrix' % nid] = m[0][1][0] if m else None
                        out['PoseNode/%d/TransformLink' % nid] = tm[0][1][0] if tm else None
            if o[0] == 'Deformer':
                tl = [c for c in kids(o) if c[0] == 'TransformLink']
                am = [c for c in kids(o) if c[0] == 'TransformAssociateModel']
                name = o[1][1] if len(o[1]) > 1 else '?'
                for i, c in enumerate(tl):
                    out['Def/%s/TransformLink' % name] = c[1][0]
                for i, c in enumerate(am):
                    out['Def/%s/AssociateModel' % name] = c[1][0]
    return out


for file_, tag in ((FA, 'A cm36'), (FB, 'B cmanim3')):
    try:
        j = json.load(open(file_, encoding='utf-8'))
    except Exception as exc:
        print(tag, 'load failed:', exc)
        continue
    m = matrix_nodes(j)
    print(tag, 'matrix-like nodes:', len(m))
    # dump only the first few for comparison
    for k in sorted(m)[:60]:
        print('   %-40s %s' % (k, ' '.join('%.3f' % v for v in m[k][:6])))
