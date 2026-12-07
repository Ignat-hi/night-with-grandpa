import re
t = open('Source/GrandpaNight/Tests/GNClothAssetTests.cpp', encoding='utf-8').read()
start = t.find('// ---- Test 9')
seg = t[start:]
seg = re.sub(r'"(?:[^"\\]|\\.)*"', "''", seg)
seg = re.sub(r"'(?:[^'\\]|\\.)*'", '', seg)
lines = [l for l in seg.splitlines() if not l.strip().startswith('//')]
code = '\n'.join(lines)
print('opens:', code.count('{'), 'closes:', code.count('}'))
depth = 0
for i, l in enumerate(code.splitlines(), 1):
    for ch in l:
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
    if depth < 0:
        print('NEGATIVE at rel-line', i, l[:100])
        break
print('final depth:', depth)
