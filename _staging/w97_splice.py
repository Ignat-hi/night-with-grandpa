import io

p = 'Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp'
raw = io.open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
lines = raw.split('\n')

# Cut from the `#if WITH_EDITOR` guard (or the banner, whichever comes first) that
# precedes the O-section, through EOF, and replace with the new block.
idx = next(i for i, l in enumerate(lines) if 'O. Do the four sequences carry a bone SCALE' in l)
start = idx - 1
assert lines[start].startswith('// ====='), repr(lines[start])
if start > 0 and lines[start - 1].startswith('#if WITH_EDITOR'):
    start -= 1
# skip the editor-only rationale block that sat between the guard and the banner
while start > 0 and lines[start - 1].startswith('//'):
    start -= 1

block = io.open('_staging/w97_animscale_block.txt', encoding='utf-8', newline='').read().replace('\r\n', '\n')
head = '\n'.join(lines[:start]).rstrip('\n') + '\n\n'
out = head + block
io.open(p, 'w', encoding='utf-8', newline='').write(out)
print('replaced from line %d; new total %d' % (start, len(out.split('\n'))))
