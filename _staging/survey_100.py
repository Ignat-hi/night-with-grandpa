import json, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
j = json.load(open('_staging/w35globals/orig.json', encoding='utf-8'))


def node_name(n):
    return n[0] if isinstance(n, list) and n else None


def node_children(n):
    return n[3] if len(n) > 3 and isinstance(n[3], list) else []


def walk(n, path=None):
    path = (path or []) + [node_name(n)]
    yield n, path
    for c in node_children(n):
        if isinstance(c, list):
            yield from walk(c, path)


counts = {}
for root in j:
    for node, path in walk(root):
        name = node_name(node)
        if name in ('P',):
            # props ['P', [name, type, subType, flags, v...], typecodes, children]
            props = node[1]
            if isinstance(props, list) and len(props) >= 5:
                vals = props[4:]
                for v in vals:
                    if isinstance(v, float) and abs(v - 100.0) < 1e-9:
                        key = (props[0], 'P')
                        counts[key] = counts.get(key, 0) + 1
                        print('P100', props[0], 'path=', '/'.join(path[-6:]))
        elif name in ('KeyValueFloat', 'Matrixd', 'transformLinkd', 'LocalMatrixd', 'ModelMatrixd'):
            arr = node[1]
            vals = []
            if isinstance(arr, list) and arr:
                raw = arr[0] if isinstance(arr[0], list) else arr
                if isinstance(raw, list):
                    vals = raw
            for v in vals:
                if isinstance(v, float) and abs(v - 100.0) < 1e-9:
                    counts[(name, 'array')] = counts.get((name, 'array'), 0) + 1
        elif name in ('double',):
            pass
        else:
            props = node[1]
            if isinstance(props, list):
                for v in props:
                    if isinstance(v, float) and abs(v - 100.0) < 1e-9:
                        counts[(name, 'props')] = counts.get((name, 'props'), 0) + 1
                        print('PROP100', name, 'path=', '/'.join(path[-6:]))
                    elif isinstance(v, list):
                        cnt = sum(1 for x in v if isinstance(x, float) and abs(x - 100.0) < 1e-9)
                        if cnt:
                            counts[(name, 'nested')] = counts.get((name, 'nested'), 0) + cnt
for k, v in sorted(counts.items()):
    print('TOTAL', k, v)
