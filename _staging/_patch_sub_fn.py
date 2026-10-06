import sys

P = r'E:\GNight\_staging\capture_subtitles.py'
lines = open(P, encoding='utf-8').read().split('\n')

start = next(i for i, l in enumerate(lines) if l.startswith('def current_subtitle'))
# find the first line after start that starts a new top-level def
end = next(i for i, l in enumerate(lines) if i > start and l.startswith('def '))
print('  replacing file lines %d..%d' % (start + 1, end))
print('  --- BEFORE ---')
for l in lines[start:end]:
    print('    ' + l)

BODY = [
    "def current_subtitle(world):",
    '    """UGNUIStatics.h:194. NOT gated on IsPlaying(); see that header at :172-182.',
    "",
    "    UE 5.8 exposes no string method on FText to Python. Calling one raised an",
    "    AttributeError which the surrounding except turned into a bare 'no subtitle', so",
    "    three runs reported a timeout while the engine was playing voice lines in every",
    "    one of them. str() is the correct conversion on this build.",
    '    """',
    "    try:",
    "        raw = unreal.GNUIStatics.get_current_subtitle_text(world)",
    "    except Exception as exc:",
    '        _s["note"] = "get_current_subtitle_text raised: %s" % exc',
    "        return None",
    "    try:",
    "        return str(raw)",
    "    except Exception as exc:",
    '        _s["note"] = "FText conversion failed: %s" % exc',
    "        return None",
    "",
    "",
]
lines[start:end] = BODY
open(P, 'w', encoding='utf-8').write('\n'.join(lines))
print('  --- AFTER ---')
for l in BODY:
    print('    ' + l)