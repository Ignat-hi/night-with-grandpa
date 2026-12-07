import io

p = 'AGENTS.md'
raw = io.open(p, encoding='utf-8', newline='').read()
orig = raw
out = []


def sub(old, new, label):
    global raw
    n = raw.count(old)
    out.append('%s: %d' % (label, n))
    if n == 1:
        raw = raw.replace(old, new, 1)


sub('(`_staging\\testrun_w93_full6_nullrhi.log`; **MISSING 0**',
    '(`_staging\\testrun_bindpose_nullrhi.log`; **MISSING 0**',
    'log-pointer')

sub('The **+3** against this row is `Cloth.SimConstraintsAreAuthored`',
    'The **+3** counted in this row is `Cloth.SimConstraintsAreAuthored`',
    'wording')

if raw != orig:
    io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print('\n'.join(out))
print('changed' if raw != orig else 'UNCHANGED')
