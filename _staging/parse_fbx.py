import struct, sys, json

path = sys.argv[1]
data = open(path, 'rb').read()
assert data[:20] == b'Kaydara FBX Binary  ', data[:20]
version = struct.unpack('<I', data[23:27])[0]
# FBX binary: 23-byte header + uint32 version + optionally 00 00 00 00... Actually header is:
# b"Kaydara FBX Binary  \x00\x1a\x00" (21 bytes) + 4 bytes version = 25 bytes; then a 4-byte zero? We scan for first plausible node offset = 27.
start = 27
print('version', version)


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
    if t in ('f', 'd', 'l', 'i'):
        array_len, encoding, comp_len = struct.unpack('<III', data[off+1:off+13])
        el = {'f': 4, 'd': 8, 'l': 8, 'i': 4}[t]
        raw_len = array_len * el
        if encoding:
            # compressed: skip for now, but remember raw size
            return ('array_compressed', t, array_len, comp_len), off + 13 + comp_len
        return ('array', t, array_len), off + 13 + raw_len
    if t in ('S', 'R'):
        n = struct.unpack('<I', data[off+1:off+5])[0]
        raw = data[off+5:off+5+n]
        return raw, off + 5 + n
    raise ValueError('unknown prop type %r at %d' % (t, off))


def read_node(off):
    end = struct.unpack('<Q', data[off:off+8])[0]
    nprops = struct.unpack('<Q', data[off+8:off+16])[0]
    p_len = struct.unpack('<Q', data[off+16:off+24])[0]
    name_len = data[off+24]
    name = data[off+25:off+25+name_len].decode('utf-8', 'replace')
    props = []
    pos = off + 25 + name_len
    for _ in range(nprops):
        p, pos = read_prop(pos)
        props.append(p)
    return name, props, pos, end


def walk(off, end, depth, out, path_prefix=None):
    cur = off
    while cur < end:
        if depth == 0 and cur + 26 > end:
            break
        name, props, p_end, node_end = read_node(cur)
        if name == '':
            # footer sentinel
            cur = p_end
            continue
        path_prefix = path_prefix + '/' + name if path_prefix else name
        if (name == 'Model' and props and props[1] and b'::' in props[1]):
            label = props[1].split(b'::', 1)[0].decode('utf-8', 'replace')
            out.append(('model', label, cur, node_end))
        if name == 'P':
            # Properties70 entries for Model nodes
            if len(props) >= 5 and props[0] == b'Lcl Scaling':
                vals = props[4:7]
                if any(isinstance(v, float) and abs(v - 1.0) > 1e-6 for v in vals):
                    out.append(('lclscaling', tuple(round(v, 6) if isinstance(v, float) else v for v in vals), cur, node_end))
        if name == 'KeyValueFloat':
            out.append(('kfv', None, cur, node_end, props[0] if props else None))
        if name == 'Pose':
            out.append(('pose', list(props), cur, node_end))
        # recurse into children, but a node with no children ends its own record
        child_start = pos = p_end
        if node_end > child_start:
            walk(child_start, node_end, depth + 1, out, path_prefix=path_prefix)
        cur = node_end


out = []
end = len(data)
ROOT_NAME_BYTES = None
probe = data[27:27+1]
# We don't know where file ends sections; footer sentinel: 13 or 25 zero bytes at very end.
walk(start, end, 0, out)
print('nodes found:', len(out))
for o in out:
    print(o)
