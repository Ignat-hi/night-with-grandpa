import io

src = open('_staging/w112_capture.py', encoding='utf-8').read()
src = src.replace('w112_capture', 'w117_capture').replace('W112', 'W117').replace('w112_', 'w117_')

old_plan = src[src.index('PLAN = ['):src.index('def on_tick')]
new_plan = '''PLAN = [
    ("front270_400", 270.0, 400.0, 80.0),
    ("side000_400", 0.0, 400.0, 80.0),
    ("back090_400", 90.0, 400.0, 80.0),
    ("quarter225_400", 225.0, 400.0, 80.0),
    ("head270_200", 270.0, 200.0, 59.0),
    ("front270_250", 270.0, 250.0, 65.0),
]


'''
src = src.replace(old_plan, new_plan)
open('_staging/w117_capture.py', 'w', encoding='utf-8').write(src)
print('wrote', len(src), 'bytes; plan replaced:', 'front270_400' in src)
