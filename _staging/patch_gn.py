import json

SRC = r'E:\GNight\_staging\w35globals\orig.json'
DST = r'E:\GNight\_staging\w35globals\gn_v43_fixed.json'

j = json.load(open(SRC, encoding='utf-8'))

report = {'global_settings': 0, 'model_lcl_scaling': 0, 'pose_matrix': 0,
          'transform_link': 0, 'associate_model': 0, 'curve_default': 0,
          'curve_keys': 0, 'curve_node_defaults': 0}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def is100(v):
    return isinstance(v, float) and abs(v - 100.0) < 1e-6


# ---------------------------------------------------------------- globals
for root_ in j:
    if root_[0] != 'GlobalSettings':
        continue
    for c in kids(root_):
        if c[0] == 'Properties70':
            for p in kids(c):
                if p[0] == 'P' and isinstance(p[1], list) and p[1][0] in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
                    args = p[1]
                    old = args[4]
                    args[4] = 100.0
                    report['global_settings'] += 1
                    print('global %s: %s -> %s' % (args[0], old, args[4]))

# ---------------------------------------------------------------- Objects: matrices and models
for root_ in j:
    if root_[0] != 'Objects':
        continue
    for obj in kids(root_):
        if not isinstance(obj, list):
            continue

        if obj[0] == 'Pose':
            for pn in kids(obj):
                if pn[0] != 'PoseNode':
                    continue
                for c in kids(pn):
                    if c[0] == 'Matrix':
                        mat = c[1][0] if isinstance(c[1], list) else c[1]
                        if len(mat) != 16:
                            raise SystemExit('pose matrix is not 16 floats: %r' % (mat,))
                        for i in range(12):
                            mat[i] = mat[i] * 0.01
                        report['pose_matrix'] += 1
        if obj[0] == 'Deformer':
            for c in kids(obj):
                if c[0] in ('TransformLink', 'TransformAssociateModel'):
                    vals = c[1][0] if isinstance(c[1], list) else c[1]
                    if len(vals) != 16:
                        raise SystemExit('%s is not 16 floats: %r' % (c[0], vals))
                    for i in range(12):
                        vals[i] = vals[i] * 0.01
                    if c[0] == 'TransformLink':
                        report['transform_link'] += 1
                    else:
                        report['associate_model'] += 1
        if obj[0] == 'Model':
            label = obj[1][1] if len(obj[1]) > 1 else ''
            if label in ('GN_Endo::Model', 'GN_Grandpa::Model'):
                for q in kids(obj):
                    if q[0] == 'Properties70':
                        for p in kids(q):
                            if p[0] == 'P' and isinstance(p[1], list) and p[1][0] == 'Lcl Scaling':
                                for i in range(4, 7):
                                    if is100(p[1][i]):
                                        p[1][i] = 1.0
                                        report['model_lcl_scaling'] += 1
        if obj[0] == 'AnimationCurve':
            for q in kids(obj):
                if q[0] == 'KeyValueFloat':
                    arr = q[1][0]
                    if isinstance(arr, list) and arr and all(is100(v) for v in arr):
                        for i in range(len(arr)):
                            arr[i] = 1.0
                        report['curve_keys'] += len(arr)
                if q[0] == 'Default':
                    v = q[1][0]
                    if is100(v):
                        q[1] = [1.0]
                        report['curve_default'] += 1
        if obj[0] == 'AnimationCurveNode':
            for q in kids(obj):
                if q[0] == 'Properties70':
                    for p in kids(q):
                        if p[0] == 'P' and isinstance(p[1], list) and p[1][0] in ('d|X', 'd|Y', 'd|Z'):
                            for i in range(4, len(p[1])):
                                if is100(p[1][i]):
                                    p[1][i] = 1.0
                                    report['curve_node_defaults'] += 1

with open(DST, 'w', encoding='utf-8') as fh:
    json.dump(j, fh)
print('wrote', DST)
print('report', report)
