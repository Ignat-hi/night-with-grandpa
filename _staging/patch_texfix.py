import io
p = r"E:\GNight\_staging\fix_tex_size.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace('''        task.set_editor_property("replace_existing_settings", False)
        task.set_editor_property("save", True)
        task.set_editor_property("automated", True)
        # The point of the exercise: pin the maximum so the import cannot silently
        # cap itself at a thumbnail size again.
        task.set_editor_property("max_texture_size", MAX_SIZE)''',
'''        # replace_existing_settings=True is the fix, not a convenience: the 32 px
        # cap lives in the asset's STORED IMPORT DATA, so re-importing while
        # preserving that data faithfully reproduces the bug. Discarding it and
        # re-importing at factory defaults is what actually resets the size.
        task.set_editor_property("replace_existing_settings", True)
        task.set_editor_property("save", True)
        task.set_editor_property("automated", True)
        # AssetImportTask has NO max_texture_size property in 5.8.3 - probed, 37
        # members, and the only size-adjacent one is `options`. So a TextureFactory
        # is attached explicitly rather than guessing a property name.
        try:
            task.set_editor_property("options", unreal.TextureFactory())
        except Exception as exc:
            say("  (no TextureFactory options for %s: %s)" % (name, exc))''')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched: max_texture_size -> replace_existing_settings=True + TextureFactory options")