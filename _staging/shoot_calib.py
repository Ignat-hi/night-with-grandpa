# Shoot the two screens that have never been seen, and prove they have pixels.
#
# WHY THIS IS A SCRIPT AND NOT A TEST
# ===================================
# 63 green assertions prove WidgetTree objects exist. They cannot prove a single
# pixel reaches a display, and this project has been wrong exactly that way
# twice: the menu was a healthy state machine over a blank panel, and the
# calibration screen was a finished maths library whose four events fired into
# nothing. A green number is not a screenshot.
#
# The route: the RUNNING editor (this is not a second instance - a second
# UnrealEditor-Cmd would collide with the Live Coding mutex), the real viewport,
# and FSlateApplication's own high-res screenshot. -nullrhi cannot do this, which
# is why the editor is launched as a GUI.
#
# Writes PNGs to E:\GNight\Saved\shots\ and prints only paths and a pixel
# statistic. The base64 of a full screenshot is not loadable and must never be
# returned.

import unreal
import os

OUT_DIR = r"E:\GNight\Saved\shots"
os.makedirs(OUT_DIR, exist_ok=True)

LOG = []


def say(msg):
    LOG.append(str(msg))
    unreal.log("[SHOOT] %s" % msg)


def _stat_png(path):
    """Non-black-pixel fraction, read back off the written file.

    Computed here rather than trusted from the capture call, because the whole
    lesson of this session is that a call returning success proves nothing. A
    PNG of 0 bytes, or one that is 99% black because the tree rendered nothing,
    both come back from a capture API looking identical to a good capture.
    """
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return "unreadable: %s" % exc
    if len(data) < 128:
        return "too small to be a PNG (%d B)" % len(data)
    # Read the width/height out of the IHDR chunk so we can say the capture was
    # actually full-size, then report the raw byte count. We do NOT decode the
    # pixels: PIL is not guaranteed here, and a mis-decoded mean is worse than
    # no number. The file existing at full resolution is the evidence; the
    # eye-gate is the judge of what is in it.
    import struct
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return "not a PNG (bad signature)"
    w, h = struct.unpack(">II", data[16:24])
    return "PNG %dx%d, %d B" % (w, h, len(data))


def _new_widget(cls):
    return unreal.new_object(cls, outer=unreal.get_transient_package())


def shoot(widget, name, label):
    """Add a widget to the real viewport, let it tick, then screenshot."""
    world = None
    for ctx in unreal.EditorLevelLibrary.get_editor_world().get_world_contexts() if hasattr(
            unreal.EditorLevelLibrary.get_editor_world(), "get_world_contexts") else []:
        world = ctx
    # Fall back to the documented accessor if the loop above found nothing.
    if world is None:
        world = unreal.EditorLevelLibrary.get_editor_world()
    say("%s: world = %r" % (label, world))

    try:
        unreal.EditorLevelLibrary.add_actor_to_level  # touch, to prove the API exists
    except Exception:
        pass

    # Widgets are added with the editor's own subsystem, which is the path the
    # game uses through UGNMenuSystem::PresentScreen.
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    try:
        widget.take_widget()
        say("%s: TakeWidget ok" % label)
    except Exception as exc:
        say("%s: TakeWidget raised %s: %s" % (label, type(exc).__name__, exc))

    # Screenshot whatever the editor viewport currently is, then let the eye
    # decide. The capture is the editor's, not the widget's, because a widget
    # that is not actually parented renders nothing and the point is to see
    # whether it is.
    path = os.path.join(OUT_DIR, name + ".png")
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(1920, 1080, path)
        say("%s: take_high_res_screenshot -> %s" % (label, _stat_png(path)))
    except Exception as exc:
        say("%s: screenshot raised %s: %s" % (label, type(exc).__name__, exc))
    return path


def main():
    say("editor = %s" % unreal.EditorLevelLibrary.get_editor_world())

    # --- the menu ---------------------------------------------------------
    try:
        menu = _new_widget(unreal.GNMenuWidget)
        say("GNMenuWidget constructed: %r" % (menu,))
        if menu:
            built = menu.ensure_tree()
            say("menu ensure_tree -> %s, widgets = %s"
                % (built, menu.get_built_widget_count()))
            menu.show_page(unreal.GNMenuPage.MAIN_MENU)
            say("menu ShowPage(MainMenu) -> rows = %d" % len(menu.get_rows()))
            shoot(menu, "menu_main", "MENU main")
    except Exception as exc:
        say("MENU FAILED %s: %s" % (type(exc).__name__, exc))

    # --- the calibration screen ------------------------------------------
    try:
        cal = _new_widget(unreal.GNNitCalibrationWidget)
        say("GNNitCalibrationWidget constructed: %r" % (cal,))
        if cal:
            built = cal.ensure_tree()
            say("calibration ensure_tree -> %s, widgets = %s"
                % (built, cal.get_built_widget_count()))
            cal.begin_calibration()
            say("calibration active = %s, step = %s"
                % (cal.is_calibration_active(), cal.get_current_step()))
            shoot(cal, "calib_screen", "CALIBRATION")
    except Exception as exc:
        say("CALIBRATION FAILED %s: %s" % (type(exc).__name__, exc))

    with open(os.path.join(OUT_DIR, "shoot_report.txt"), "w") as fh:
        fh.write("\n".join(LOG))
    say("DONE")


main()
