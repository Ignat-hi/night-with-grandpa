import json

SRC = r'E:\GNight\_staging\w35globals\orig.json'
DST = r'E:\GNight\_staging\w35globals\gn_v43_fixed_b.json'

j = json.load(open(SRC, encoding='utf-8'))

report = {'global_settings': 0, 'model_lcl_scaling': 0, 'pose_linear': 0, 'pose_trans': 0,
          'tl_linear': 0, 'tl_trans': 0, 'am_linear': 0, 'am_trans': 0,
          'curve_default': 0, 'curve_keys': 0, 'curve_node_defaults': 0}


def kids(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def is100(v):
    return isinstance(v, float) and abs(v - 100.0) < 1e-6


def scale_matrix(mat, linear_scale, trans_scale):
    for i in range(12):
        mat[i] = mat[i] * linear_scale
    for i in (12, 13, 14):
        mat[i] = mat[i] * trans_scale


for root_ in j:
    if root_[0] != 'GlobalSettings':
        continue
    for c in kids(root_):
        if c[0] == 'Properties70':
            for p in kids(c):
                if p[0] == 'P' and isinstance(p[1], list) and p[1][0] in ('UnitScaleFactor', 'OriginalUnitScaleFactor'):
                    p[1][4] = 100.0
                    report['global_settings'] += 1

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
                        scale_matrix(mat, 0.01, 0.01)
                        report['pose_linear'] += 1
                        report['pose_trans'] += 1

        if obj[0] == 'Deformer':
            for c in kids(obj):
                if c[0] in ('TransformLink', 'TransformAssociateModel'):
                    vals = c[1][0] if isinstance(c[1], list) else c[1]
                    if len(vals) != 16:
                        raise SystemExit('%s is not 16 floats: %r' % (c[0], vals))
                    scale_matrix(vals, 0.01, 0.01)
                    if c[0] == 'TransformLink':
                        report['tl_linear'] += 1
                        report['tl_trans'] += 1
                    else:
                        report['am_linear'] += 1
                        report['am_trans'] += 1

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
