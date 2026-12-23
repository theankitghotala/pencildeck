# PencilDeck: the setup guide for new users.
#
# The first time PencilDeck is turned on, it opens the 3D Viewport's sidebar on the PencilDeck tab,
# and the panel shows a welcome card until you tap "Got it". The "?" button in the panel's header
# opens the quick guide at any time. The same guide is in Preferences > Add-ons > PencilDeck.
# SPDX-License-Identifier: GPL-3.0-or-later

import os

import bpy

from . import core

PACKAGE = __package__
TAB = "PencilDeck"
REPO = "https://github.com/theankitghotala/pencildeck"
_DONE_FILE = "welcome_done"
_done_here = [False]  # used when PencilDeck isn't installed as an extension (tests)


# ---------------------------------------------------------------- "Got it" is remembered

def _done_path(create=False):
    try:
        folder = bpy.utils.extension_path_user(PACKAGE, path="", create=create)
    except ValueError:  # not installed as an extension
        return ""
    return os.path.join(folder, _DONE_FILE)


def welcome_done():
    return _done_here[0]  # read from the file once at start: the panel asks on every redraw


def _load_welcome_done():
    path = _done_path()
    _done_here[0] = os.path.exists(path) if path else False


def _set_welcome_done(done):
    _done_here[0] = done
    path = _done_path(create=done)
    if not path:
        return
    try:
        if done:
            with open(path, "w", encoding="utf-8") as f:
                f.write("The PencilDeck welcome card was closed with Got it.\n")
        elif os.path.exists(path):
            os.remove(path)
    except OSError:
        pass  # can't write there: the card simply shows again next time


def _redraw():
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        for area in win.screen.areas:
            if area.type in {'VIEW_3D', 'PREFERENCES'}:
                area.tag_redraw()


# ---------------------------------------------------------------- the guide's text

_STEPS = (  # the welcome card: three things to know first (short: the sidebar can be narrow)
    "1. Tap Set up for drawing",
    "2. Brush, Colour, Layers: tap to open",
    "3. Double-tap to finish a shape",
)

_GUIDE = (  # (heading, icon, lines) for the quick guide
    ("Start", 'GREASEPENCIL', (
        "Set up for drawing: one tap gives you a",
        "full canvas, Draw mode and the camera view",
    )),
    ("Draw", 'BRUSH_DATA', (
        "Brush, Colour, Layers: tap to open, tap",
        "outside to close. Size and Opacity: Brush",
    )),
    ("Shapes", 'IPO_LINEAR', (
        "Polyline, Line, Box...: double-tap the",
        "canvas to finish. Right-click cancels",
    )),
    ("Animate", 'KEYTYPE_KEYFRAME_VEC', (
        "New and Copy add a drawing 1, 2 or 3 frames",
        "on (Animate on). Hold adds or removes a frame",
    )),
    ("Canvas", 'VIEW_CAMERA', (
        "Fit, Flip, Turn, Pan, Zoom. Clean screen",
        "hides every bar but this panel",
    )),
)


def _draw_steps(layout):
    col = layout.column(align=True)
    for line in _STEPS:
        col.label(text=line)


def draw_guide(layout):
    for heading, icon, lines in _GUIDE:
        col = layout.column(align=True)
        col.label(text=heading, icon=icon)
        for line in lines:
            row = col.row()
            row.separator(factor=2.0)
            row.label(text=line)
    layout.separator()
    col = layout.column(align=True)
    col.scale_y = 1.4
    col.operator("wm.url_open", text="Full guide and PencilDeck Float (Windows)", icon='URL').url = REPO + "#readme"
    col.operator("wm.url_open", text="Report a problem", icon='ERROR').url = REPO + "/issues"
    col.operator("pencildeck.welcome", text="Show the welcome card again", icon='INFO').show = True


def draw_welcome(layout):
    """The welcome card at the top of the panel, until "Got it"."""
    box = layout.box()
    box.label(text="Welcome to PencilDeck", icon='HEART')
    _draw_steps(box)
    row = box.row(align=True)
    row.scale_y = 1.6
    row.popover(panel="PENCILDECK_PT_guide", text="Guide", icon='QUESTION')
    row.operator("pencildeck.welcome", text="Got it", icon='CHECKMARK').show = False


# ---------------------------------------------------------------- operator, guide pop-up, preferences

class PENCILDECK_OT_welcome(bpy.types.Operator):
    """Close the welcome card, or show it again"""
    bl_idname = "pencildeck.welcome"
    bl_label = "PencilDeck: Welcome Card"
    bl_options = {'INTERNAL'}

    show: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE'})

    def execute(self, context):
        _set_welcome_done(not self.show)
        if self.show:
            _open_panel()
        _redraw()
        return {'FINISHED'}


class PENCILDECK_PT_guide(bpy.types.Panel):
    """Quick guide to PencilDeck"""
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'HEADER'
    bl_label = "PencilDeck quick guide"
    bl_ui_units_x = 16

    def draw(self, context):
        self.layout.label(text="PencilDeck quick guide", icon='QUESTION')
        draw_guide(self.layout)


class PENCILDECK_AP_prefs(bpy.types.AddonPreferences):
    bl_idname = PACKAGE

    def draw(self, context):
        layout = self.layout
        layout.label(text="Where to find it: 3D Viewport > press N (or View > Sidebar) > PencilDeck tab",
                     icon='INFO')
        row = layout.row()
        row.scale_y = 1.4
        row.operator("pencildeck.welcome", text="Open the PencilDeck tab now", icon='WINDOW').show = True
        layout.separator()
        draw_guide(layout)


# ---------------------------------------------------------------- first start: open the tab once

def _open_panel():
    """Open the sidebar of the main 3D Viewport on the PencilDeck tab. False if there is none."""
    win = core._main_window()
    area = core._biggest_view3d(win)
    if area is None:
        return False
    with bpy.context.temp_override(window=win, screen=win.screen):  # no area: shows at once, no slide
        area.spaces.active.show_region_ui = True
    bpy.app.timers.register(lambda: _show_tab(area) or None, first_interval=0.2)  # once the sidebar is drawn
    return True


def _show_tab(area):
    try:
        ui = next((r for r in area.regions if r.type == 'UI'), None)
        if ui is not None:
            ui.active_panel_category = TAB
            area.tag_redraw()
    except (ReferenceError, TypeError, ValueError):
        pass  # the area is gone, or the tab isn't there


def _first_start():
    if not welcome_done():
        _open_panel()
    return None


classes = (PENCILDECK_OT_welcome, PENCILDECK_PT_guide, PENCILDECK_AP_prefs)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    _load_welcome_done()
    if not bpy.app.background:
        bpy.app.timers.register(_first_start, first_interval=1.0)  # after Blender's windows are up


def unregister():
    if bpy.app.timers.is_registered(_first_start):
        bpy.app.timers.unregister(_first_start)
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
