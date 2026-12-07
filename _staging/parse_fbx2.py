import struct, sys

path = sys.argv[1]
data = open(path, 'rb').read()
assert data[:20] == b'Kaydara FBX Binary  ', data[:20]
version = struct.unpack('<I', data[23:27])[0]
print('version', version)
start = 27
W64 = version >= 7500


def read_node(off):
    if W64:
        end = struct.unpack('<Q', data[off:off+8])[0]
        nprops = struct.unpack('<Q', data[off+8:off+16])[0]
        p_len = struct.unpack('<Q', data[off+16:off+24])[0]
        hdr = 25
    else:
        end = struct.unpack('<I', data[off:off+4])[0]
        nprops = struct.unpack('<I', data[off+4:off+8])[0]
        p_len = struct.unpack('<I', data[off+8:off+12])[0]
        hdr = 13
    name_len = data[off+hdr-1]
    name = data[off+hdr:off+hdr+name_len].decode('utf-8', 'replace')
    return name, end, nprops, p_len, off + hdr + name_len


def read_prop(off):
    t = chr(data[off])
    if t == 'Y':
        return struct.unpack('<h', data[off+1:off+3])[0], off + 3
    if t == 'C':
        return data[off+1], off + 2
    if t == 'I':
        return struct.unpack('<i', data[off+1:off+5])[0], off + 5
    if t == 'F':
        return struct.unpack('<f', data[off+1:off+5])[0], off + 5
    if t == 'D':
        return struct.unpack('<d', data[off+1:off+9])[0], off + 9
    if t == 'L':
        return struct.unpack('<q', data[off+1:off+9])[0], off + 9
    if t in ('f', 'd', 'l', 'i', 'b'):
        n, encoding, comp = struct.unpack('<III', data[off+1:off+13])
        el = {'f': 4, 'd': 8, 'l': 8, 'i': 4, 'b': 1}[t]
        raw = n * el
        if encoding:
            return ('compressed', t, n, comp), off + 13 + comp
        return ('array', t, n, raw), off + 13 + raw
    if t in ('S', 'R'):
        n = struct.unpack('<I', data[off+1:off+5])[0]
        raw = data[off+5:off+5+n]
        return raw, off + 5 + n
    raise ValueError('unknown prop type %r at %d' % (t, off))


def is_sentinel(off):
    # footer sentinel: 13 bytes (ver<7500) or 25 bytes (>=7500) of zeros
    if all(b == 0 for b in data[off:off + (25 if W64 else 13)]):
        return True
    return False


def walk(off, end, depth, path_prefix=None):
    cur = off
    while cur < end:
        if is_sentinel(cur):
            cur += (25 if W64 else 13)
            continue
        name, node_end, nprops, p_len, p_off = read_node(cur)
        path = path_prefix + '/' + name if path_prefix else name
        pos = p_off
        props = []
        for _ in range(nprops):
            p, pos = read_prop(pos)
            props.append(p)
        if node_end < cur:
            print('NEGATIVE: node %s end %d < cur %d' % (name, node_end, cur))
            break
        if name in ('Model',) and len(props) >= 2:
            try:
                label = props[1].decode('utf-8', 'replace') if isinstance(props[1], bytes) else str(props[1])
            except Exception:
                label = '?'
            print('MODEL  %-40s @%d..%d props=%d' % (label, cur, node_end, len(props)))
        if name == 'P' and len(props) >= 7 and props[0] == b'Lcl Scaling':
            vals = props[4:7]
            if any(isinstance(v, float) and abs(v - 1.0) > 1e-6 for v in vals):
                print('LCLSCALE', tuple(round(v, 6) if isinstance(v, float) else v for v in vals),
                      'path=%s @%d..%d' % (path, cur, node_end))
        if name == 'KeyValueFloat':
            arr = props[0] if props else None
            note = ''
            if isinstance(arr, tuple) and arr[0] == 'array':
                note = 'n=%d' % arr[2]
            print('KFV', note, 'path=%s @%d..%d' % (path, cur, node_end))
        if name == 'Pose':
            print('POSE', props, 'path=%s @%d..%d' % (path, cur, node_end))
        child_start = pos
        if node_end > child_start:
            walk(child_start, node_end, depth + 1, path_prefix=path)
        cur = node_end


walk(start, len(data), 0)
