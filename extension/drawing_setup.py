# PencilDeck: one tap to get ready to draw.
#
# "Set up for drawing" opens a PencilDeck workspace (the first time it copies Blender's own
# "2D Full Canvas" workspace from the 2D Animation template: a big canvas with a timeline strip).
# Then it makes sure there is something to draw on, switches to Draw mode, looks through the
# camera, and opens this panel with fewer bars around the canvas. Other workspaces stay as they were.
# SPDX-License-Identifier: GPL-3.0-or-later

import math
import os

import bpy
from mathutils import Vector

from . import core

WORKSPACE = "PencilDeck"
_TEMPLATE_WORKSPACE = "2D Full Canvas"
_TAB = "PencilDeck"


def _template_path():
    """Blender's own 2D Animation template, which ships with every Blender."""
    scripts = bpy.utils.system_resource('SCRIPTS')  # its path= option only finds folders, not files
    path = os.path.join(scripts, "startup", "bl_app_templates_system", "2D_Animation", "startup.blend") if scripts else ""
    return path if path and os.path.isfile(path) else ""


# ---------------------------------------------------------------- something to draw on

def _drawing_object(context):
    """The Grease Pencil object to draw on: the active one, else the first visible one, else a new one."""
    ob = context.active_object
    if ob is not None and ob.type == 'GREASEPENCIL':
        return ob, False
    for ob in context.view_layer.objects:
        if ob.type == 'GREASEPENCIL' and ob.visible_get():
            return ob, False
    return _new_drawing(context), True


def _new_camera(context):
    """A camera looking straight at the scene's middle, like Blender's 2D Animation template."""
    data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", data)
    cam.location = (0.0, -12.0, 0.0)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    context.scene.collection.objects.link(cam)
    context.scene.camera = cam
    return cam


def _new_drawing(context):
    scene = context.scene
    gpd = bpy.data.grease_pencils.new("Drawing")
    layer = gpd.layers.new("Lines")
    layer.frames.new(scene.frame_start)  # Draw mode needs a drawing to draw into
    mat = bpy.data.materials.new("Ink")
    bpy.data.materials.create_gpencil_data(mat)
    mat.grease_pencil.color = (0.0, 0.0, 0.0, 1.0)
    gpd.materials.append(mat)
    ob = bpy.data.objects.new("Drawing", gpd)
    ob.show_in_front = True  # lines stay on top of 3D objects (like the default cube) instead of inside them
    coll = context.view_layer.active_layer_collection.collection
    try:
        coll.objects.link(ob)
    except RuntimeError:  # a linked (library) collection can't take new objects
        scene.collection.objects.link(ob)
    cam = scene.camera or _new_camera(context)
    # Put the drawing where the camera looks: at the scene's middle if that is in front of it.
    m = cam.matrix_world
    eye = m.translation
    ahead = (m.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
    dist = (Vector((0.0, 0.0, 0.0)) - eye).dot(ahead)
    ob.location = eye + ahead * (dist if dist > 0.5 else 10.0)
    return ob


def _enter_draw_mode(context, ob):
    if context.mode != 'OBJECT' and context.active_object is not ob:
        bpy.ops.object.mode_set(mode='OBJECT')  # leave Edit or Sculpt mode of another object first
    for o in context.selected_objects:
        o.select_set(False)
    ob.hide_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob
    if ob.mode != 'PAINT_GREASE_PENCIL':
        bpy.ops.object.mode_set(mode='PAINT_GREASE_PENCIL')


# ---------------------------------------------------------------- the PencilDeck workspace

def _open_workspace(context):
    """Switch to the PencilDeck workspace, adding it the first time. False if it can't be made."""
    ws = bpy.data.workspaces.get(WORKSPACE)
    if ws is not None:
        if context.window.workspace != ws:
            context.window.workspace = ws  # Blender switches on its next update
        return True
    path = _template_path()
    if not path:
        return False
    before = set(bpy.data.workspaces.keys())
    try:
        bpy.ops.workspace.append_activate(idname=_TEMPLATE_WORKSPACE, filepath=path)
    except RuntimeError:
        return False
    added = [w for w in bpy.data.workspaces if w.name not in before]
    if not added:
        return False
    added[0].name = WORKSPACE
    return True


def _arrange(win):
    """Canvas of the window: camera view, this panel open, fewer bars. False if not ready yet."""
    area = core._biggest_view3d(win)
    region = core._window_region(area)
    if region is None:
        return False
    space = area.spaces.active
    scene = win.scene
    if scene.camera is not None:
        region.data.view_perspective = 'CAMERA'
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            bpy.ops.view3d.view_center_camera()
    # Window and screen only (no area): Blender hides bars at once instead of sliding them away,
    # and after a slide the tool settings bar comes back (see core._studio_toggle).
    with bpy.context.temp_override(window=win, screen=win.screen):
        space.show_region_ui = True  # this panel
        space.show_region_toolbar = False  # the tools are in the panel
        space.show_region_tool_header = False  # Size and Opacity are in the panel
        space.show_region_asset_shelf = False  # brushes are in the Brush pop-up
    area.tag_redraw()
    return True


def _show_tab(win):
    area = core._biggest_view3d(win)
    ui = next((r for r in area.regions if r.type == 'UI'), None) if area is not None else None
    if ui is not None:
        try:
            ui.active_panel_category = _TAB
        except (TypeError, ValueError):
            pass
        area.tag_redraw()


def _finish(tries):
    """Runs from a timer once Blender has shown the workspace: arrange its canvas."""
    win = next((w for w in bpy.context.window_manager.windows if w.workspace.name == WORKSPACE), None)
    if win is None or not _arrange(win):
        tries[0] += 1
        return 0.1 if tries[0] < 30 else None  # not switched yet: try again, for up to 3 seconds
    bpy.app.timers.register(lambda: _show_tab(win) or None, first_interval=0.2)  # once the panel is drawn
    return None


# ---------------------------------------------------------------- the button

class PENCILDECK_OT_setup(bpy.types.Operator):
    """Get ready to draw: the PencilDeck workspace with a full canvas, something to draw on,
    Draw mode, the camera view and this panel"""
    bl_idname = "pencildeck.setup"
    bl_label = "Set Up for Drawing"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.window is not None and context.scene is not None

    def execute(self, context):
        ob, made = _drawing_object(context)
        try:
            _enter_draw_mode(context, ob)
        except RuntimeError as e:
            self.report({'ERROR'}, "Can't switch to Draw mode: %s" % str(e).strip())
            return {'CANCELLED'}
        has_workspace = _open_workspace(context)
        win = context.window
        if has_workspace:
            # The switch happens on Blender's next update; arrange the canvas after that.
            tries = [0]
            bpy.app.timers.register(lambda: _finish(tries), first_interval=0.1)
        else:
            _arrange(win)
            bpy.app.timers.register(lambda: _show_tab(win) or None, first_interval=0.2)
        if made:
            self.report({'INFO'}, "Ready to draw: made \"%s\" to draw on" % ob.name)
        else:
            self.report({'INFO'}, "Ready to draw on \"%s\"" % ob.name)
        return {'FINISHED'}


classes = (PENCILDECK_OT_setup,)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
