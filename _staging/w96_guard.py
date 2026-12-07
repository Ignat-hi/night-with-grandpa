import io

p = 'Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp'
raw = io.open(p, encoding='utf-8', newline='').read()
raw = raw.replace('\r\n', '\n')

marker = '// ===========================================================================\n// O. Do the four sequences carry a bone SCALE?'
assert raw.count(marker) == 1, raw.count(marker)

guard = (
    '#if WITH_EDITOR\n'
    '// ⛔ EDITOR-ONLY, and it is a FACT ABOUT THE ENGINE, not a convenience: the reader this\n'
    '// test needs is UAnimSequenceBase::GetDataModel(), declared under `#if WITH_EDITOR`\n'
    '// (AnimSequenceBase.h:238-241). A cooked build has no IAnimationDataModel at all, so the\n'
    '// gate exists where the authored curves exist. Compiling it away is honest; asserting\n'
    '// nothing and returning true in the Game target would be the "green that measures\n'
    '// nothing" this project keeps rediscovering.\n'
)
raw = raw.replace(marker, guard + marker, 1)

tail = '\n#endif // WITH_DEV_AUTOMATION_TESTS'
assert raw.endswith(tail + '\n') or raw.endswith(tail), repr(raw[-80:])
raw = raw[: len(raw) - len(tail)] + '\n#endif // WITH_EDITOR' + tail + '\n'
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print('ok', len(raw.split('\n')))
