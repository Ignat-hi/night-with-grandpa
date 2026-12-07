import io

p = 'Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp'
raw = io.open(p, encoding='utf-8', newline='').read()
lines = raw.split('\n')
idx = next(i for i, l in enumerate(lines) if 'O. Do the four sequences' in l)
start = idx - 1
assert lines[start].startswith('// ====='), repr(lines[start])
block = io.open('_staging/w96_animscaletest_block.txt', encoding='utf-8', newline='').read().replace('\r\n', '\n')
head = '\n'.join(lines[:start]).rstrip('\n') + '\n\n'
out = head + block
io.open(p, 'w', encoding='utf-8', newline='').write(out)
print('kept %d lines; new total %d' % (start, len(out.split('\n'))))
