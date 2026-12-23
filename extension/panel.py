# PencilDeck panel inside Blender: a touch-sized "PencilDeck" tab in the 3D Viewport's sidebar (N).
# The buttons call the same actions as PencilDeck Float, so both panels can be used side by side.
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import core

TOUCH = 1.6  # button height, sized for fingers and pens

_TOOLS = (  # (tool kind, label, icons to try in order)
    ('DRAW', "Draw", ('GREASEPENCIL', 'BRUSH_DATA')),
    ('ERASE', "Erase", ('GPBRUSH_ERASE_SOFT', 'X')),
    ('FILL', "Fill", ('GP_DRAW_FILL', 'GPBRUSH_FILL', 'SNAP_FACE')),
    ('POLYLINE', "Polyline", ('IPO_LINEAR', 'CURVE_PATH')),
    ('TRIM', "Trim", ('GPBRUSH_CUTTER', 'MOD_BOOLEAN')),
    ('EYEDROPPER', "Pick colour", ('EYEDROPPER',)),
    ('INTERPOLATE', "Interpolate", ('IPO_EASE_IN_OUT', 'ANIM')),
)

_MODE_NAMES = {
    'PAINT_GREASE_PENCIL': "Draw", 'EDIT_GREASE_PENCIL': "Edit", 'OBJECT': "Object",
    'SCULPT_GREASE_PENCIL': "Sculpt", 'WEIGHT_GREASE_PENCIL': "Weight", 'VERTEX_GREASE_PENCIL': "Vertex",
}

_CMD_TIPS = {
    "flip": "Flip the canvas left to right. Only the view changes, not the drawing or the render",
    "rot-": "Turn the canvas 15 degrees to the left. Only the view changes",
    "rot+": "Turn the canvas 15 degrees to the right. Only the view changes",
    "rot0": "Straighten the canvas",
    "onion-": "Show fewer onion-skin frames",
    "onion+": "Show more onion-skin frames",
    "gaps": "Let the Fill tool close small gaps in your lines",
    "clean": "Hide Blender's bars for a clean canvas. Tap again to bring them back",
}

_icons = None


def _icon(*names):
    """The first icon of names that this Blender has (icon names change between versions)."""
    global _icons
    if _icons is None:
        _icons = set(bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items.keys())
    for n in names:
        if n in _icons:
            return n
    return 'NONE'


_SHAPE_TOOLS = {"builtin.arc", "builtin.curve", "builtin.line", "builtin.box", "builtin.circle", "builtin.polyline"}


def _active_tool(context):
    try:
        return context.workspace.tools.from_space_view3d_mode(context.mode, create=False)
    except Exception:
        return None


def _active_kind(context):
    tool = _active_tool(context)
    return core._kind_from_idname(tool.idname if tool else "")


def _gp(context):
    ob = context.active_object
    return ob if ob is not None and ob.type == 'GREASEPENCIL' else None


def _big(layout, align=True):
    col = layout.column(align=align)
    col.scale_y = TOUCH
    return col


def _even(layout, columns):
    """A row of equal-width cells that fills the panel (icon-only buttons stay small in a plain row)."""
    return layout.grid_flow(row_major=True, columns=columns, even_columns=True, even_rows=True, align=True)


# ---------------------------------------------------------------- operators

def _clean_toggle():
    core._studio_toggle(keep=("show_region_ui",))
    return None  # run once


class PENCILDECK_OT_cmd(bpy.types.Operator):
    """PencilDeck action"""
    bl_idname = "pencildeck.cmd"
    bl_label = "PencilDeck"
    bl_options = {'INTERNAL'}

    name: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, props):
        return _CMD_TIPS.get(props.name, "")

    def execute(self, context):
        if self.name == "clean":
            # From a timer, so no area is in the context (see core._studio_toggle).
            # The sidebar stays: this panel lives there.
            bpy.app.timers.register(_clean_toggle, first_interval=0.0)
        else:
            fn = core._COMMANDS.get(self.name)
            if fn is None:
                return {'CANCELLED'}
            fn()
        core._redraw_3d(context)
        return {'FINISHED'}


class PENCILDECK_OT_nav(bpy.types.Operator):
    """Drag on the canvas to move or zoom it instead of drawing. Tap again to draw again"""
    bl_idname = "pencildeck.nav"
    bl_label = "PencilDeck: Pan or Zoom"
    bl_options = {'INTERNAL'}

    mode: bpy.props.EnumProperty(items=(('PAN', "Pan", ""), ('ZOOM', "Zoom", "")))

    def invoke(self, context, event):
        current = core._state.get("mode")
        if current == self.mode:
            core._state["stop"] = True  # ends at the next pen or mouse move
        elif current:
            core._state["mode"] = self.mode
        else:
            bpy.ops.pencildeck.navigate('INVOKE_DEFAULT', mode=self.mode)
        core._redraw_3d(context)
        return {'FINISHED'}


# ---------------------------------------------------------------- settings saved with the file

class PENCILDECK_PG_scene(bpy.types.PropertyGroup):
    step: bpy.props.EnumProperty(
        name="Step", description="How many frames ahead New and Copy put the next drawing",
        items=(('1', "1s", "Animate on ones: New and Copy go 1 frame ahead"),
               ('2', "2s", "Animate on twos: New and Copy go 2 frames ahead"),
               ('3', "3s", "Animate on threes: New and Copy go 3 frames ahead")),
        default='1')


# ---------------------------------------------------------------- the panel

class _Tab:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "PencilDeck"


class PENCILDECK_PT_main(_Tab, bpy.types.Panel):
    bl_label = "PencilDeck"
    bl_order = 0

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        space = context.space_data

        row = _big(layout).row(align=True)
        row.operator("ed.undo", text="Undo", icon=_icon('LOOP_BACK'))
        row.operator("ed.redo", text="Redo", icon=_icon('LOOP_FORWARDS'))

        col = _big(layout)
        row = _even(col, 5)  # five equal buttons across the whole width
        row.operator("screen.keyframe_jump", text="", icon=_icon('PREV_KEYFRAME')).next = False
        row.operator("screen.frame_offset", text="", icon=_icon('FRAME_PREV')).delta = -1
        playing = context.screen.is_animation_playing
        row.operator("screen.animation_play", text="", icon=_icon('PAUSE' if playing else 'PLAY'))
        row.operator("screen.frame_offset", text="", icon=_icon('FRAME_NEXT')).delta = 1
        row.operator("screen.keyframe_jump", text="", icon=_icon('NEXT_KEYFRAME')).next = True
        col.prop(scene, "frame_current", text="Frame")

        step = int(scene.pencildeck.step)
        row = _big(layout).row(align=True)
        op = row.operator("pencildeck.new_frame", text="New", icon=_icon('ADD'))
        op.step, op.copy = step, False
        op = row.operator("pencildeck.new_frame", text="Copy", icon=_icon('DUPLICATE'))
        op.step, op.copy = step, True

        if context.mode == 'PAINT_GREASE_PENCIL':
            kind = _active_kind(context)
            grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, even_rows=True, align=True)
            grid.scale_y = TOUCH
            for k, label, icons in _TOOLS:
                grid.operator("pencildeck.tool", text=label, icon=_icon(*icons), depress=(kind == k.lower())).kind = k
            grid.operator("pencildeck.toolbar", text="Hide tools" if space.show_region_toolbar else "All tools",
                          icon=_icon('TOOL_SETTINGS')).auto_hide = True
            tool = _active_tool(context)
            if tool is not None and tool.idname in _SHAPE_TOOLS:
                layout.label(text="Double-tap to finish the shape", icon=_icon('INFO'))
        else:
            layout.label(text="Switch to Draw mode for the tools", icon=_icon('INFO'))

        row = _big(layout).row(align=True)
        row.prop(space.overlay, "use_gpencil_onion_skin", text="Onion", icon=_icon('ONIONSKIN_ON'), toggle=True)
        row.operator("pencildeck.mode_menu", text="Mode: " + _MODE_NAMES.get(context.mode, "Other"),
                     icon=_icon('EDITMODE_HLT'))


class PENCILDECK_PT_brush(_Tab, bpy.types.Panel):
    bl_label = "Brush"
    bl_order = 1

    @classmethod
    def poll(cls, context):
        return context.mode == 'PAINT_GREASE_PENCIL'

    def draw(self, context):
        # Same rules as Blender's own tool settings bar for Grease Pencil, so both always agree.
        layout = self.layout
        paint = context.tool_settings.gpencil_paint
        brush = paint.brush if paint is not None else None
        tool = _active_tool(context)
        tid = tool.idname if tool else ""
        shape = tid in _SHAPE_TOOLS
        if brush is None or not (shape or tid == "builtin.brush" or tid.startswith("builtin_brush.")):
            layout.label(text="This tool has no brush settings")
            return
        kind = brush.gpencil_brush_type
        if kind == 'FILL' and not shape:
            layout.label(text="Tap inside closed lines to fill", icon=_icon('INFO'))
            _big(layout).operator("pencildeck.cmd", text="Close small gaps", depress=core._gaps_on()).name = "gaps"
            return
        lines = kind == 'DRAW' or shape
        col = _big(layout)
        # Size: metres for brushes whose Size Unit is Scene, otherwise pixels
        size = "unprojected_size" if brush.use_locked_size == 'SCENE' and lines else "size"
        col.prop(brush, size, text="Size", slider=True)
        col.prop(brush, "strength", text="Opacity" if lines else "Strength", slider=True)
        row = _big(layout).row(align=True)
        if kind == 'DRAW' and not shape:  # Steady smooths freehand lines; shapes are straight already
            row.prop(brush, "use_smooth_stroke", text="Steady", toggle=True)
        row.prop(brush, "use_pressure_size", text="Pressure", toggle=True)


class PENCILDECK_PT_timing(_Tab, bpy.types.Panel):
    bl_label = "Timing"
    bl_order = 2

    def draw(self, context):
        layout = self.layout
        col = _big(layout)
        row = col.row(align=True)
        row.operator("pencildeck.hold", text="Hold -1", icon=_icon('REMOVE')).delta = -1
        row.operator("pencildeck.hold", text="Hold +1", icon=_icon('ADD')).delta = 1
        gp = _gp(context)
        row = _even(col, 3)
        row.operator("pencildeck.cmd", text="", icon=_icon('REMOVE')).name = "onion-"
        mid = row.row(align=True)
        mid.alignment = 'CENTER'
        mid.label(text="Onion %d" % (gp.data.ghost_before_range if gp else 0), icon=_icon('ONIONSKIN_ON'))
        row.operator("pencildeck.cmd", text="", icon=_icon('ADD')).name = "onion+"
        layout.label(text="Animate on")
        _big(layout).row(align=True).prop(context.scene.pencildeck, "step", expand=True)


class PENCILDECK_PT_canvas(_Tab, bpy.types.Panel):
    bl_label = "Canvas"
    bl_order = 3

    def draw(self, context):
        layout = self.layout
        view = core._view_get(context.scene.camera)
        turn = -view["rot"] if view["flip"] else view["rot"]
        col = _big(layout)
        row = col.row(align=True)
        row.operator("pencildeck.camera", text="Fit", icon=_icon('VIEW_CAMERA', 'CAMERA_DATA'))
        row.operator("pencildeck.cmd", text="Flip", icon=_icon('MOD_MIRROR'), depress=bool(view["flip"])).name = "flip"
        row = col.row(align=True)
        row.operator("pencildeck.cmd", text="", icon=_icon('TRIA_LEFT')).name = "rot-"
        row.operator("pencildeck.cmd", text="Turn %d\u00b0" % turn, depress=bool(turn)).name = "rot0"
        row.operator("pencildeck.cmd", text="", icon=_icon('TRIA_RIGHT')).name = "rot+"
        nav = core._state.get("mode")
        row = col.row(align=True)
        row.operator("pencildeck.nav", text="Pan", icon=_icon('VIEW_PAN'), depress=(nav == 'PAN')).mode = 'PAN'
        row.operator("pencildeck.nav", text="Zoom", icon=_icon('VIEW_ZOOM'), depress=(nav == 'ZOOM')).mode = 'ZOOM'
        clean = core._studio_on()
        col.operator("pencildeck.cmd", text="Clean screen", depress=clean,
                     icon=_icon('FULLSCREEN_EXIT' if clean else 'FULLSCREEN_ENTER')).name = "clean"


class PENCILDECK_PT_options(_Tab, bpy.types.Panel):
    bl_label = "Drawing options"
    bl_order = 4
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        ts = context.tool_settings
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, even_rows=True, align=True)
        grid.scale_y = TOUCH
        grid.prop(ts, "use_keyframe_insert_auto", text="Auto key", toggle=True)
        grid.prop(ts, "use_gpencil_draw_onback", text="Draw behind", toggle=True)
        grid.prop(ts, "use_gpencil_automerge_strokes", text="Join strokes", toggle=True)
        grid.prop(ts, "use_grease_pencil_multi_frame_editing", text="Multi-frame", toggle=True)
        grid.operator("pencildeck.cmd", text="Close gaps", depress=core._gaps_on()).name = "gaps"
        _big(layout).operator("pencildeck.export", text="Export MP4", icon=_icon('RENDER_ANIMATION'))


classes = (
    PENCILDECK_OT_cmd,
    PENCILDECK_OT_nav,
    PENCILDECK_PG_scene,
    PENCILDECK_PT_main,
    PENCILDECK_PT_brush,
    PENCILDECK_PT_timing,
    PENCILDECK_PT_canvas,
    PENCILDECK_PT_options,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.pencildeck = bpy.props.PointerProperty(type=PENCILDECK_PG_scene)


def unregister():
    del bpy.types.Scene.pencildeck
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
