import io
import re
import sys
import types

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ADDON = r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core\io_scene_fbx"
sys.path.insert(0, ADDON)


def load_addon_module(name):
    if name in sys.modules:
        return sys.modules[name]
    path = ADDON + r"\%s.py" % name
    src = open(path, encoding="utf-8").read()
    src = re.sub(r"from \.(\w+) import", r"from \1 import", src)
    src = re.sub(r"from \. import (\w+)", r"import \1", src)
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, name + ".py", "exec"), mod.__dict__)
    return mod


for _dep in ("encode_bin", "data_types"):
    load_addon_module(_dep)
json2fbx = load_addon_module("json2fbx").json2fbx

jsonpath = sys.argv[1]
json2fbx(jsonpath)
print("wrote", jsonpath.rsplit(".", 1)[0] + ".fbx")
