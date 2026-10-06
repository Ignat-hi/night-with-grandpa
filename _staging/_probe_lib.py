import unreal
lib = unreal.MaterialEditingLibrary
names = [n for n in dir(lib) if not n.startswith('_')]
unreal.log('[GNLog] MaterialEditingLibrary methods (%d):' % len(names))
for n in sorted(names):
    unreal.log('[GNLog]   ' + n)
unreal.log('[GNLog] ==== done ====')
