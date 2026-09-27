# blend-ai server autostart — launched via blender.exe -P so the TCP bridge (9876)
# is up without clicking the N-panel. Safe to call twice; the addon guards re-entry.
import sys

def _autostart():
    try:
        # Extensions live under the bl_ext namespace since Blender 4.2.
        try:
            from bl_ext.user_default.blend_ai import server as _srv
        except ImportError:
            # Make sure the extension is enabled, then retry the import.
            import addon_utils
            addon_utils.enable("bl_ext.user_default.blend_ai", default_set=True, persistent=True)
            from bl_ext.user_default.blend_ai import server as _srv

        _srv.start_server(host="127.0.0.1", port=9876)
        print("[blend-ai autostart] server started on 127.0.0.1:9876")
    except Exception as e:
        # Never block file loading on autostart failure — report loudly instead.
        print(f"[blend-ai autostart] FAILED: {e}")
        import traceback
        traceback.print_exc()

_autostart()
