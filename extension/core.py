# PencilDeck core: the actions behind the buttons, shared by the panel inside Blender (panel.py)
# and by the optional PencilDeck Float panel for Windows (keys F13 to F24 plus a small command file).
# Started from the Touch Keys add-on 2.0.3.
# SPDX-License-Identifier: GPL-3.0-or-later

# Keys sent by PencilDeck Float (AutoHotkey, Windows):
#   F13 pan mode   F14 zoom mode   F15 back to drawing (ends pan/zoom)
#   F16 back to camera view        F17 onion skin on/off
#   Shift+F17 mode: does what Tab does in the 3D Viewport; a menu (like the mode pie)
#             opens in the free middle of the canvas, never behind the panel
#   Shift+F16 tool bar (T) on/off, hides itself after you pick a tool
#   Ctrl+F16  tool bar (T) on/off, stays open
#   F18 brush smaller   F19 brush bigger
#   F20 Draw tool   F21 Erase tool   F22 Fill tool
#   Shift+F20 Polyline   Shift+F21 Trim   Shift+F22 Eyedropper   Ctrl+F20 Interpolate
#   F23 new blank frame   F24 copy drawing to a new frame
#   (plain = 1 frame ahead, Shift = 2 frames, Ctrl = 3 frames)
#
# Since 2.0 the panel also writes commands, one per line, to %TEMP%\BlenderTouchKeys\cmd.txt:
#   studio  flip  rot+  rot-  rot0  hold+  hold-  onion+  onion-  autokey  behind  join  multi
#   steady  gaps  export  size=<pixels>  str=<0..1>
# and the add-on sends Blender's state back to the panel window (WM_COPYDATA), so buttons light up.
# While a shape tool runs, the add-on also lets go of the mouse so panel taps reach the panel.

import math
import os
import sys
import tempfile
import time

import blf
import bpy
import gpu
from bpy.app.handlers import persistent
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

_state = {"mode": None}
_hint = None
addon_keymaps = []


# ---------------------------------------------------------------- helpers

def _redraw_3d(context):
    win = context.window
    if win is None:
        return
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            area.tag_redraw()


def _canvas_under(context, mx, my):
    """3D Viewport drawing region under the pointer, or (None, None).
    Header, toolbar and sidebar are left alone so they still work."""
    win = context.window
    if win is None:
        return None, None
    for area in win.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        if not (area.x <= mx < area.x + area.width and area.y <= my < area.y + area.height):
            continue
        for r in area.regions:
            if r.type != 'WINDOW' and r.width > 2 and r.height > 2 \
                    and r.x <= mx < r.x + r.width and r.y <= my < r.y + r.height:
                return None, None
        for r in area.regions:
            if r.type == 'WINDOW':
                return area, r
    return None, None


def _canvas_for(context, event=None):
    """The 3D Viewport under the pointer, or else the biggest one on screen."""
    if event is not None:
        area, region = _canvas_under(context, event.mouse_x, event.mouse_y)
        if region is not None:
            return area, region
    best = (None, None, -1)
    win = context.window
    if win is None:
        return None, None
    for area in win.screen.areas:
        if area.type == 'VIEW_3D' and area.width * area.height > best[2]:
            for r in area.regions:
                if r.type == 'WINDOW':
                    best = (area, r, area.width * area.height)
    return best[0], best[1]


def _zoom_fac(zoom):
    # Same formula Blender uses for the camera view zoom
    return ((math.sqrt(2.0) + zoom / 50.0) ** 2) / 4.0


def _pan(region, dx, dy):
    rv3d = region.data
    if rv3d.view_perspective == 'CAMERA':
        f = _zoom_fac(rv3d.view_camera_zoom) * 2.0
        ox, oy = rv3d.view_camera_offset
        ox = max(-1.0, min(1.0, ox - dx / (region.width * f)))
        oy = max(-1.0, min(1.0, oy - dy / (region.height * f)))
        rv3d.view_camera_offset = (ox, oy)
    else:
        loc = rv3d.view_location.copy()
        cx, cy = region.width / 2.0, region.height / 2.0
        a = view3d_utils.region_2d_to_location_3d(region, rv3d, (cx, cy), loc)
        b = view3d_utils.region_2d_to_location_3d(region, rv3d, (cx + dx, cy + dy), loc)
        rv3d.view_location = loc - (b - a)
    region.tag_redraw()


def _zoom(region, dy):
    rv3d = region.data
    k = math.exp(dy * 0.008)          # drag up = closer
    if rv3d.view_perspective == 'CAMERA':
        f = _zoom_fac(rv3d.view_camera_zoom) * k
        z = 50.0 * (2.0 * math.sqrt(f) - math.sqrt(2.0))
        rv3d.view_camera_zoom = max(-30.0, min(600.0, z))
    else:
        rv3d.view_distance = max(1e-4, rv3d.view_distance / k)
    region.tag_redraw()


def _draw_hint():
    mode = _state["mode"]
    if not mode:
        return
    region = bpy.context.region
    if region is None:
        return
    text = "Pan: drag to move the canvas" if mode == 'PAN' else "Zoom: drag up or down"
    scale = bpy.context.preferences.view.ui_scale
    font = 0
    blf.size(font, 15 * scale)
    w, h = blf.dimensions(font, text)
    pad = 9 * scale
    x = (region.width - w) / 2.0
    y = 46 * scale
    verts = ((x - pad, y - pad), (x + w + pad, y - pad), (x + w + pad, y + h + pad), (x - pad, y + h + pad))
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    batch = batch_for_shader(shader, 'TRIS', {"pos": verts}, indices=((0, 1, 2), (0, 2, 3)))
    gpu.state.blend_set('ALPHA')
    shader.bind()
    shader.uniform_float("color", (0.04, 0.52, 1.0, 0.9))
    batch.draw(shader)
    gpu.state.blend_set('NONE')
    blf.color(font, 1.0, 1.0, 1.0, 1.0)
    blf.position(font, x, y, 0)
    blf.draw(font, text)


def _gp_layer(context, op):
    ob = context.object
    if ob is None or ob.type != 'GREASEPENCIL':
        op.report({'WARNING'}, "Select a Grease Pencil object first")
        return None
    layer = ob.data.layers.active
    if layer is None:
        op.report({'WARNING'}, "No active Grease Pencil layer")
    return layer


# ---------------------------------------------------------------- operators

class PENCILDECK_OT_navigate(bpy.types.Operator):
    """Drag on the canvas to pan or zoom instead of drawing"""
    bl_idname = "pencildeck.navigate"
    bl_label = "PencilDeck: Pan or Zoom Mode"

    mode: bpy.props.EnumProperty(items=(('PAN', "Pan", ""), ('ZOOM', "Zoom", "")))

    def invoke(self, context, event):
        global _hint
        if context.window is None:
            return {'CANCELLED'}
        self._drag = None
        _state["mode"] = self.mode
        _state["stop"] = False
        if _hint is None:
            _hint = bpy.types.SpaceView3D.draw_handler_add(_draw_hint, (), 'WINDOW', 'POST_PIXEL')
        _redraw_3d(context)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        t, v = event.type, event.value
        if _state.get("stop"):  # the panel's Pan or Zoom button was tapped again
            _state["stop"] = False
            return self._end(context, {'FINISHED'})
        if v == 'PRESS':
            if t == 'F15':
                return self._end(context, {'FINISHED'})
            if t in {'F13', 'F14'}:
                _state["mode"] = 'PAN' if t == 'F13' else 'ZOOM'
                _redraw_3d(context)
                return {'RUNNING_MODAL'}
            if t == 'ESC':
                self._end(context, {'CANCELLED'})
                return {'CANCELLED', 'PASS_THROUGH'}
        if t == 'LEFTMOUSE':
            if v in {'PRESS', 'DOUBLE_CLICK'}:
                area, region = _canvas_under(context, event.mouse_x, event.mouse_y)
                if region is None:
                    return {'PASS_THROUGH'}
                self._drag = [region, event.mouse_x, event.mouse_y]
                return {'RUNNING_MODAL'}
            if v == 'RELEASE' and self._drag is not None:
                self._drag = None
                return {'RUNNING_MODAL'}
            return {'PASS_THROUGH'}
        if t in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'} and self._drag is not None:
            region, x0, y0 = self._drag
            dx, dy = event.mouse_x - x0, event.mouse_y - y0
            self._drag[1], self._drag[2] = event.mouse_x, event.mouse_y
            try:
                if _state["mode"] == 'PAN':
                    _pan(region, dx, dy)
                else:
                    _zoom(region, dy)
            except ReferenceError:
                self._drag = None
            return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}

    def _end(self, context, result):
        global _hint
        _state["mode"] = None
        if _hint is not None:
            bpy.types.SpaceView3D.draw_handler_remove(_hint, 'WINDOW')
            _hint = None
        _redraw_3d(context)
        return result

    def cancel(self, context):
        self._end(context, {'CANCELLED'})


class PENCILDECK_OT_camera(bpy.types.Operator):
    """Go back to the camera view, fit the camera frame and straighten a rotated canvas"""
    bl_idname = "pencildeck.camera"
    bl_label = "PencilDeck: Back to Camera"

    def invoke(self, context, event):
        area, region = _canvas_for(context, event)
        if region is None:
            self.report({'WARNING'}, "No 3D Viewport found")
            return {'CANCELLED'}
        if context.scene.camera is None:
            self.report({'WARNING'}, "This scene has no camera")
            return {'CANCELLED'}
        region.data.view_perspective = 'CAMERA'
        with context.temp_override(window=context.window, area=area, region=region):
            bpy.ops.view3d.view_center_camera()
        v = _view_get(context.scene.camera)
        if v["rot"]:
            _view_set(context.scene.camera, v["flip"], 0)  # straighten the canvas, keep the flip
        region.tag_redraw()
        return {'FINISHED'}


class PENCILDECK_OT_onion(bpy.types.Operator):
    """Turn onion skin on or off in every 3D Viewport"""
    bl_idname = "pencildeck.onion"
    bl_label = "PencilDeck: Onion Skin On/Off"

    def execute(self, context):
        win = context.window
        spaces = [a.spaces.active for a in win.screen.areas if a.type == 'VIEW_3D'] if win else []
        if not spaces:
            return {'CANCELLED'}
        on = not spaces[0].overlay.use_gpencil_onion_skin
        for s in spaces:
            s.overlay.use_gpencil_onion_skin = on
        _redraw_3d(context)
        self.report({'INFO'}, "Onion skin on" if on else "Onion skin off")
        return {'FINISHED'}


class PENCILDECK_OT_brush_size(bpy.types.Operator):
    """Make the Grease Pencil brush smaller or bigger"""
    bl_idname = "pencildeck.brush_size"
    bl_label = "PencilDeck: Brush Size"

    factor: bpy.props.FloatProperty(default=1.25, min=0.1, max=10.0)

    def execute(self, context):
        paint = getattr(context.tool_settings, "gpencil_paint", None)
        brush = paint.brush if paint else None
        if brush is None:
            self.report({'WARNING'}, "Switch to Draw mode first")
            return {'CANCELLED'}
        ups = getattr(paint, "unified_paint_settings", None)
        unified = ups is not None and getattr(ups, "use_unified_size", False)
        cur = ups.size if unified else brush.size
        new = int(round(cur * self.factor))
        if new == cur:
            new = cur + (1 if self.factor > 1.0 else -1)
        new = max(1, min(2000, new))
        if unified:
            ups.size = new
        brush.size = new
        self.report({'INFO'}, "Brush size %d" % new)
        return {'FINISHED'}


class PENCILDECK_OT_tool(bpy.types.Operator):
    """Switch to the Draw, Erase or Fill tool"""
    bl_idname = "pencildeck.tool"
    bl_label = "PencilDeck: Tool"

    kind: bpy.props.EnumProperty(items=(
        ('DRAW', "Draw", ""), ('ERASE', "Erase", ""), ('FILL', "Fill", ""),
        ('POLYLINE', "Polyline", ""), ('TRIM', "Trim", ""),
        ('EYEDROPPER', "Eyedropper", ""), ('INTERPOLATE', "Interpolate", "")))

    def invoke(self, context, event):
        from bl_ui.space_toolsystem_common import ToolSelectPanelHelper
        area, region = _canvas_for(context, event)
        if region is None:
            return {'CANCELLED'}
        with context.temp_override(window=context.window, area=area, region=region):
            cls = ToolSelectPanelHelper._tool_class_from_space_type('VIEW_3D')
            ids = [t.idname for t in ToolSelectPanelHelper._tools_flatten(cls.tools_from_context(bpy.context))
                   if t is not None]
            low = [(i, i.lower()) for i in ids]
            if self.kind == 'ERASE':
                pick = [i for i, l in low if "erase" in l and "annotate" not in l]
            elif self.kind == 'FILL':
                pick = [i for i, l in low if "fill" in l]
            elif self.kind != 'DRAW':
                word = self.kind.lower()
                pick = [i for i, l in low if word in l]
            else:
                pick = ([i for i, l in low if l in ("builtin.brush", "builtin_brush.draw")]
                        or [i for i, l in low if "draw" in l and "annotate" not in l])
            if not pick:
                self.report({'WARNING'}, "Switch to Draw mode first")
                return {'CANCELLED'}
            bpy.ops.wm.tool_set_by_id(name=pick[0], space_type='VIEW_3D')
        _redraw_3d(context)  # the sidebar panel shows the new tool at once
        return {'FINISHED'}


# ---------------------------------------------------------------- Windows bits

_user32 = None
if sys.platform == "win32":
    try:
        import ctypes
        from ctypes import wintypes

        class _COPYDATA(ctypes.Structure):
            _fields_ = [("dwData", ctypes.c_size_t), ("cbData", wintypes.DWORD), ("lpData", ctypes.c_void_p)]

        # Own instance, so setting argtypes here never clashes with other add-ons.
        _user32 = ctypes.WinDLL("user32")
        _user32.GetCapture.restype = ctypes.c_void_p
        _user32.ReleaseCapture.restype = wintypes.BOOL
        _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        _user32.GetAsyncKeyState.restype = ctypes.c_short
        _user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        _user32.FindWindowW.restype = ctypes.c_void_p
        _user32.IsWindow.argtypes = [ctypes.c_void_p]
        _user32.IsWindow.restype = wintypes.BOOL
        _user32.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p,
                                                ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
        _user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t

        class _RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class _POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        _user32.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.LPCWSTR, wintypes.LPCWSTR]
        _user32.FindWindowExW.restype = ctypes.c_void_p
        _user32.GetForegroundWindow.argtypes = []
        _user32.GetForegroundWindow.restype = ctypes.c_void_p
        _user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
        _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        _user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        _user32.IsWindowVisible.restype = wintypes.BOOL
        _user32.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(_RECT)]
        _user32.GetClientRect.restype = wintypes.BOOL
        _user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(_RECT)]
        _user32.GetWindowRect.restype = wintypes.BOOL
        _user32.ScreenToClient.argtypes = [ctypes.c_void_p, ctypes.POINTER(_POINT)]
        _user32.ScreenToClient.restype = wintypes.BOOL
        _user32.GetWindowTextW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
        _user32.GetWindowTextW.restype = ctypes.c_int
    except Exception:
        _user32 = None


# ---------------------------------------------------------------- shape tools let go of the mouse

# Shape tools (Line, Polyline, Arc, Curve, Box, Circle) hold the mouse for as long as they run
# (Windows SetCapture, from Blender's "blocking" operators; a pen with absolute motion skips it).
# A tap on PencilDeck Float then lands in Blender as one more point: the extra line to the
# Enter button. While no mouse button is down, let go of the mouse so the panel gets its taps.
# Blender handles this cleanly (WM_CAPTURECHANGED resets its grab state).
_SHAPE_OPS = "GREASE_PENCIL_OT_primitive_"


def _shape_tool_running():
    for win in bpy.context.window_manager.windows:
        for op in win.modal_operators:
            if op.bl_idname.startswith(_SHAPE_OPS):
                return True
    return False


def _release_mouse_for_panel():
    if _user32 is None or not _user32.GetCapture():
        return
    if any(_user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x01, 0x02, 0x04)):
        return
    if _shape_tool_running():
        _user32.ReleaseCapture()


# ---------------------------------------------------------------- scene helpers

def _main_window():
    wm = bpy.context.window_manager
    return wm.windows[0] if wm is not None and len(wm.windows) else None


def _biggest_view3d(win):
    best = None
    if win is None:
        return None
    for a in win.screen.areas:
        if a.type == 'VIEW_3D' and (best is None or a.width * a.height > best.width * best.height):
            best = a
    return best


def _window_region(area):
    if area is None:
        return None
    return next((r for r in area.regions if r.type == 'WINDOW'), None)


def _active_gp(win):
    ob = win.view_layer.objects.active if win is not None else None
    return ob if ob is not None and ob.type == 'GREASEPENCIL' else None


def _paint_brush(scene):
    paint = getattr(scene.tool_settings, "gpencil_paint", None)
    brush = paint.brush if paint is not None else None
    ups = getattr(paint, "unified_paint_settings", None) if paint is not None else None
    return brush, ups


def _ui_context(win, area):
    """Context for changing the interface from a timer. Region switches need a window in the
    context, or Blender crashes (ED_area_init with no window)."""
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=_window_region(area))


def _call_op(op, **props):
    """Run an operator from the panel link, with the main 3D Viewport as context."""
    win = _main_window()
    area = _biggest_view3d(win)
    region = _window_region(area)
    if win is None:
        return
    with bpy.context.temp_override(window=win, area=area, region=region):
        op('EXEC_DEFAULT', **props)


# ---------------------------------------------------------------- flip and rotate the canvas

# Done on the scene camera with delta transforms (mirror = delta scale X, roll = delta rotation
# about the camera's own view axis), so the camera's own animation and settings stay untouched.
# The camera keeps a "tk_view" property while it is flipped or rolled. Saving takes it off for a
# moment, opening a file clears it, and Export takes it off while it renders.

def _view_get(cam):
    if cam is None or "tk_view" not in cam:
        return {"flip": 0, "rot": 0}
    v = cam["tk_view"]
    return {"flip": int(v.get("flip", 0)), "rot": int(v.get("rot", 0))}


def _base_rotation(cam):
    if cam.rotation_mode == 'QUATERNION':
        return cam.rotation_quaternion.normalized().to_matrix()
    return cam.rotation_euler.to_matrix()


def _view_set(cam, flip, rot):
    """Apply flip (0/1) and roll (degrees, about the view axis) to the camera."""
    if cam is None or cam.rotation_mode == 'AXIS_ANGLE':
        return False
    rot = int(round(rot)) % 360
    if rot > 180:
        rot -= 360
    sx = abs(cam.delta_scale[0]) or 1.0
    cam.delta_scale[0] = -sx if flip else sx
    roll = Matrix.Rotation(math.radians(rot), 3, _base_rotation(cam).col[2])
    if cam.rotation_mode == 'QUATERNION':
        cam.delta_rotation_quaternion = roll.to_quaternion()
    else:
        cam.delta_rotation_euler = roll.to_euler(cam.rotation_mode)
    if flip or rot:
        cam["tk_view"] = {"flip": int(bool(flip)), "rot": rot}
    elif "tk_view" in cam:
        del cam["tk_view"]
    return True


def _scene_camera():
    win = _main_window()
    return win.scene.camera if win is not None else None


def _flip_toggle():
    cam = _scene_camera()
    v = _view_get(cam)
    _view_set(cam, 0 if v["flip"] else 1, v["rot"])


def _rotate(step):
    """step > 0 turns the canvas clockwise on screen. A flipped view turns the other way."""
    cam = _scene_camera()
    v = _view_get(cam)
    _view_set(cam, v["flip"], v["rot"] + (-step if v["flip"] else step))


def _rotate_reset():
    cam = _scene_camera()
    v = _view_get(cam)
    if v["rot"]:
        _view_set(cam, v["flip"], 0)


_view_hold = {}


def _views_suspend():
    for ob in bpy.data.objects:
        if ob.type == 'CAMERA' and "tk_view" in ob and ob.name not in _view_hold:
            _view_hold[ob.name] = _view_get(ob)
            _view_set(ob, 0, 0)


def _views_resume():
    for name, v in list(_view_hold.items()):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            _view_set(ob, v["flip"], v["rot"])
    _view_hold.clear()


@persistent
def _on_save_pre(*_args):
    _views_suspend()


@persistent
def _on_save_post(*_args):
    if not _export["active"]:
        _views_resume()


@persistent
def _on_load_post(*_args):
    _view_hold.clear()
    _export["active"] = False
    for ob in bpy.data.objects:
        if ob.type == 'CAMERA' and "tk_view" in ob:
            _view_set(ob, 0, 0)


# ---------------------------------------------------------------- studio mode

# Hides the 3D Viewport's bars (header, tool settings, brush shelf, sidebar, tool bar, last-operation
# panel, gizmos) and the status bar. Tapping again brings back what was showing before.
# It only flips visibility switches: it never swaps screens, which is not safe while you draw.
_STUDIO_FLAGS = ("show_region_header", "show_region_tool_header", "show_region_toolbar", "show_region_ui",
                 "show_region_asset_shelf", "show_gizmo")


def _studio_on():
    wm = bpy.context.window_manager
    return wm is not None and "tk_studio" in wm


def _studio_toggle(keep=()):
    """keep: switches left alone when turning clean mode on (the inside panel keeps the sidebar).
    Call it with no area in the context (from a timer): then Blender hides the bars at once.
    With an area it slides them away, and after the slide the tool settings bar comes back."""
    wm = bpy.context.window_manager
    win = _main_window()
    area = _biggest_view3d(win)
    if area is None:
        return
    space = area.spaces.active
    with bpy.context.temp_override(window=win, screen=win.screen):
        if "tk_studio" in wm:
            saved = wm["tk_studio"]
            for k in _STUDIO_FLAGS:
                if hasattr(space, k) and k in saved and getattr(space, k) != bool(saved[k]):
                    setattr(space, k, bool(saved[k]))
            if "statusbar" in saved and win.screen.show_statusbar != bool(saved["statusbar"]):
                win.screen.show_statusbar = bool(saved["statusbar"])
            del wm["tk_studio"]
        else:
            saved = {k: int(getattr(space, k)) for k in _STUDIO_FLAGS if hasattr(space, k)}
            saved["statusbar"] = int(win.screen.show_statusbar)
            for k in _STUDIO_FLAGS:
                if k not in keep and hasattr(space, k) and getattr(space, k):
                    setattr(space, k, False)
            if win.screen.show_statusbar:
                win.screen.show_statusbar = False
            wm["tk_studio"] = saved
    area.tag_redraw()


# ---------------------------------------------------------------- drawing options

def _toggle_setting(attr):
    win = _main_window()
    if win is not None:
        ts = win.scene.tool_settings
        setattr(ts, attr, not getattr(ts, attr))


def _toggle_steady():
    brush, _ups = _paint_brush(_main_window().scene)
    if brush is not None and brush.is_editable:
        brush.use_smooth_stroke = not brush.use_smooth_stroke


def _fill_brushes():
    return [b for b in bpy.data.brushes if getattr(b, "gpencil_brush_type", "") == 'FILL' and b.is_editable]


def _gaps_on():
    return any(b.gpencil_settings.extend_stroke_factor > 0.0 for b in _fill_brushes())


def _toggle_gaps():
    brushes = _fill_brushes()
    if _gaps_on():
        for b in brushes:
            if b.gpencil_settings.extend_stroke_factor > 0.0:
                b["tk_gap"] = b.gpencil_settings.extend_stroke_factor
            b.gpencil_settings.extend_stroke_factor = 0.0
    else:
        for b in brushes:
            b.gpencil_settings.extend_stroke_factor = float(b.get("tk_gap", 0.1))


def _onion_step(d):
    win = _main_window()
    ob = _active_gp(win)
    if ob is None:
        return
    gp = ob.data
    n = max(0, min(10, gp.ghost_before_range + d))
    gp.ghost_before_range = n
    gp.ghost_after_range = n
    if d > 0:
        for a in win.screen.areas:
            if a.type == 'VIEW_3D' and not a.spaces.active.overlay.use_gpencil_onion_skin:
                with _ui_context(win, a):
                    a.spaces.active.overlay.use_gpencil_onion_skin = True
                a.tag_redraw()


def _set_size(value):
    brush, ups = _paint_brush(_main_window().scene)
    if brush is None:
        return
    px = max(1, min(2000, int(round(float(value)))))
    if ups is not None and ups.use_unified_size:
        ups.size = px
    brush.size = px


def _set_strength(value):
    brush, ups = _paint_brush(_main_window().scene)
    if brush is None:
        return
    v = max(0.0, min(1.0, float(value)))
    if ups is not None and ups.use_unified_strength:
        ups.strength = v
    brush.strength = v


# ---------------------------------------------------------------- export

_export = {"active": False, "restore": None, "started": 0.0}


def _export_finish():
    """Called by the link timer once the render job is gone."""
    r = _export["restore"]
    win = _main_window()
    if r is not None and win is not None:
        rd = win.scene.render
        try:
            rd.filepath = r["filepath"]
            rd.ffmpeg.format = r["container"]
            rd.ffmpeg.codec = r["codec"]
            if r["media_type"] is not None:
                rd.image_settings.media_type = r["media_type"]
            rd.image_settings.file_format = r["file_format"]
        except Exception as e:
            print("PencilDeck: could not restore output settings:", e)
    _export.update(active=False, restore=None)
    _views_resume()


# ---------------------------------------------------------------- link with the panel

_CMD_DIR = os.path.join(tempfile.gettempdir(), "PencilDeck")
_CMD_FILE = os.path.join(_CMD_DIR, "cmd.txt")
_CMD_WORK = os.path.join(_CMD_DIR, "cmd_work.txt")
_PANEL_CLASS, _PANEL_TITLE = "AutoHotkeyGUI", "PencilDeck Float"  # Float's panel window
_link = {"sent": "", "sent_at": 0.0, "checked_at": 0.0, "hwnd": None, "blocked_since": 0.0, "gone_since": 0.0}

_COMMANDS = {
    "studio": _studio_toggle,
    "flip": _flip_toggle,
    "rot+": lambda: _rotate(15),
    "rot-": lambda: _rotate(-15),
    "rot0": _rotate_reset,
    "onion+": lambda: _onion_step(1),
    "onion-": lambda: _onion_step(-1),
    "autokey": lambda: _toggle_setting("use_keyframe_insert_auto"),
    "behind": lambda: _toggle_setting("use_gpencil_draw_onback"),
    "join": lambda: _toggle_setting("use_gpencil_automerge_strokes"),
    "multi": lambda: _toggle_setting("use_grease_pencil_multi_frame_editing"),
    "steady": _toggle_steady,
    "gaps": _toggle_gaps,
    "hold+": lambda: _call_op(bpy.ops.pencildeck.hold, delta=1),
    "hold-": lambda: _call_op(bpy.ops.pencildeck.hold, delta=-1),
    "export": lambda: _call_op(bpy.ops.pencildeck.export),
}
_VALUES = {"size": _set_size, "str": _set_strength}


def _modal_names():
    return [op.bl_idname for w in bpy.context.window_manager.windows for op in w.modal_operators]


def _process_commands():
    """Run the panel's commands, but never in the middle of a stroke or a tool.
    Blender can crash if the screen or data changes under a running stroke."""
    if not os.path.exists(_CMD_FILE):
        _link["blocked_since"] = 0.0
        return
    running = _modal_names()
    others = [n for n in running if n != "PENCILDECK_OT_navigate"]
    now = time.monotonic()
    if others:
        if not _link["blocked_since"]:
            _link["blocked_since"] = now
        if now - _link["blocked_since"] < 10.0:
            return  # wait until the stroke or tool is finished
    else:
        _link["blocked_since"] = 0.0
    try:
        os.replace(_CMD_FILE, _CMD_WORK)
    except OSError:
        return  # the panel is writing right now; next tick
    try:
        with open(_CMD_WORK, encoding="utf-8-sig") as f:
            lines = [ln.strip() for ln in f if ln.strip()][-200:]
    except OSError:
        lines = []
    try:
        os.remove(_CMD_WORK)
    except OSError:
        pass
    last = {}
    for i, ln in enumerate(lines):
        if "=" in ln:
            last[ln.split("=", 1)[0]] = i
    later = []
    for i, ln in enumerate(lines):
        try:
            if "=" in ln:
                key, value = ln.split("=", 1)
                if last.get(key) == i and key in _VALUES:
                    _VALUES[key](value)
            elif ln in ("studio", "hold+", "hold-", "export") and running:
                later.append(ln)  # these wait until no tool at all is running
            elif ln in _COMMANDS:
                _COMMANDS[ln]()
        except Exception as e:
            print("PencilDeck: command %r failed: %s" % (ln, e))
    if later:
        try:
            with open(_CMD_FILE, "a", encoding="utf-8") as f:
                f.write("\n".join(later) + "\n")
        except OSError:
            pass
    _link["checked_at"] = 0.0  # send the new state right away


def _tool_kind(win, area):
    """The active tool as a short word the panel understands (draw, erase, fill, polyline, ...)."""
    try:
        with _ui_context(win, area):
            tool = win.workspace.tools.from_space_view3d_mode(bpy.context.mode, create=False)
        tid = (tool.idname if tool else "").lower()
    except Exception:
        return ""
    return _kind_from_idname(tid)


def _kind_from_idname(tid):
    tid = (tid or "").lower()
    if "annotate" in tid:
        return tid
    for word in ("polyline", "trim", "eyedropper", "interpolate", "erase", "fill"):
        if word in tid:
            return word
    if tid in ("builtin.brush", "builtin_brush.draw") or "draw" in tid:
        return "draw"
    return tid


def _state_text():
    win = _main_window()
    if win is None:
        return "ok=1"
    scene = win.scene
    ts = scene.tool_settings
    parts = ["ok=1"]
    brush, ups = _paint_brush(scene)
    if brush is not None:
        size = ups.size if ups is not None and ups.use_unified_size else brush.size
        strength = ups.strength if ups is not None and ups.use_unified_strength else brush.strength
        parts += ["size=%d" % size, "str=%.2f" % strength, "steady=%d" % brush.use_smooth_stroke]
    parts += ["ak=%d" % ts.use_keyframe_insert_auto,
              "behind=%d" % ts.use_gpencil_draw_onback,
              "join=%d" % ts.use_gpencil_automerge_strokes,
              "multi=%d" % ts.use_grease_pencil_multi_frame_editing,
              "gaps=%d" % _gaps_on()]
    area = _biggest_view3d(win)
    if area is not None:
        space = area.spaces.active
        parts += ["onion=%d" % space.overlay.use_gpencil_onion_skin,
                  "tb=%d" % space.show_region_toolbar,
                  "tool=%s" % _tool_kind(win, area)]
    ob = _active_gp(win)
    if ob is not None:
        parts += ["on=%d" % ob.data.ghost_before_range, "mode=%s" % ob.mode]
    v = _view_hold.get(scene.camera.name) if scene.camera is not None and _view_hold else None
    v = v or _view_get(scene.camera)
    parts += ["studio=%d" % _studio_on(), "flip=%d" % v["flip"],
              "rot=%d" % (-v["rot"] if v["flip"] else v["rot"]),
              "export=%d" % _export["active"]]
    return ";".join(parts)


def _float_window():
    """PencilDeck Float's panel window, or None (always None outside Windows)."""
    if _user32 is None:
        return None
    hwnd = _link["hwnd"]
    if not hwnd or not _user32.IsWindow(hwnd):
        hwnd = _user32.FindWindowW(_PANEL_CLASS, _PANEL_TITLE) or None
        _link["hwnd"] = hwnd
    return hwnd


def _send_state(text):
    hwnd = _float_window()
    if not hwnd:
        return False
    data = text.encode("utf-16-le")
    buf = ctypes.create_string_buffer(data, len(data))
    cds = _COPYDATA(0x544B, len(data), ctypes.addressof(buf))
    out = ctypes.c_size_t(0)
    ok = _user32.SendMessageTimeoutW(hwnd, 0x004A, 0, ctypes.addressof(cds), 0x0002, 80, ctypes.byref(out))
    if not ok:
        _link["hwnd"] = None
    return bool(ok)


def _float_keys_follow(now):
    """Float's F13-F24 keys exist only while Float is open, so nothing else shows them as shortcuts.
    Removed 5 seconds after Float closes, so a restart of Float doesn't flicker them."""
    if _float_window():
        _link["gone_since"] = 0.0
        if not addon_keymaps:
            _float_keys_add()
    elif addon_keymaps:
        if not _link["gone_since"]:
            _link["gone_since"] = now
        elif now - _link["gone_since"] > 5.0:
            _float_keys_remove()
            _link["gone_since"] = 0.0


def _link_tick():
    try:
        _release_mouse_for_panel()
        _process_commands()
        if _export["active"] and not bpy.app.is_job_running('RENDER') \
                and time.monotonic() - _export["started"] > 2.0:
            _export_finish()
        now = time.monotonic()
        if now - _link["checked_at"] >= 0.2:
            _link["checked_at"] = now
            _float_keys_follow(now)
            text = _state_text()
            if text != _link["sent"] or now - _link["sent_at"] > 1.0:
                if _send_state(text):
                    _link["sent"], _link["sent_at"] = text, now
    except Exception as e:
        print("PencilDeck Float link:", e)
    return 0.05


_toolbar_watch = {}


def _toolbar_tick():
    """While the tool bar is open from the panel, hide it again once a new tool is picked."""
    st = _toolbar_watch
    try:
        win, area = st.get("win"), st.get("area")
        if win is None or area is None:
            return None
        space = area.spaces.active
        if not space.show_region_toolbar:
            st.clear()
            return None
        with _ui_context(win, area):
            tool = bpy.context.workspace.tools.from_space_view3d_mode(bpy.context.mode, create=False)
            tid = tool.idname if tool else ""
            if tid != st.get("tool"):
                space.show_region_toolbar = False
                area.tag_redraw()
                st.clear()
                return None
    except (ReferenceError, AttributeError, RuntimeError, TypeError):
        st.clear()
        return None
    return 0.25


# ---------------------------------------------------------------- mode menu away from the panel

# Blender opens a menu (like the Tab mode pie) around the pointer. After a tap on the panel,
# Blender's idea of the pointer is often right at the panel's edge, so half the menu ended up
# behind the panel. The mode key moves the pointer to the middle of the free part of the canvas
# first. The panel windows are found with Windows calls made from Blender itself, so their
# position is in the same pixels as Blender's window, whatever the display scaling.
_MENU_OPS = {"wm.call_menu_pie", "wm.call_menu", "wm.call_panel"}


def _ghost_hwnd(win):
    """The Windows handle of this Blender window (same process, same client size)."""
    if _user32 is None:
        return None
    pid, hits, hw = os.getpid(), [], None
    while True:
        hw = _user32.FindWindowExW(None, hw, "GHOST_WindowClass", None)
        if not hw:
            break
        owner, r = wintypes.DWORD(), _RECT()
        _user32.GetWindowThreadProcessId(hw, ctypes.byref(owner))
        if owner.value == pid and _user32.IsWindowVisible(hw) \
                and _user32.GetClientRect(hw, ctypes.byref(r)) and (r.right, r.bottom) == (win.width, win.height):
            hits.append(hw)
    fg = _user32.GetForegroundWindow()
    return fg if fg in hits else (hits[0] if hits else None)


def _panel_rects(win):
    """The visible PencilDeck Float windows (panel, side sliders, tab) as (x0, y0, x1, y1)
    in this Blender window's coordinates (x to the right, y up from the bottom)."""
    main = _ghost_hwnd(win)
    if main is None:
        return []
    out, hw, buf = [], None, ctypes.create_unicode_buffer(128)
    while True:
        hw = _user32.FindWindowExW(None, hw, _PANEL_CLASS, None)
        if not hw:
            break
        _user32.GetWindowTextW(hw, buf, 128)
        r = _RECT()
        if not buf.value.startswith(_PANEL_TITLE) or not _user32.IsWindowVisible(hw) \
                or not _user32.GetWindowRect(hw, ctypes.byref(r)) or r.right <= r.left or r.bottom <= r.top:
            continue
        a, b = _POINT(r.left, r.top), _POINT(r.right, r.bottom)
        _user32.ScreenToClient(main, ctypes.byref(a))
        _user32.ScreenToClient(main, ctypes.byref(b))
        out.append((a.x, (win.height - 1) - b.y, b.x, (win.height - 1) - a.y))
    return out


def _free_spot(x0, y0, x1, y1, rects, half_h):
    """Middle of the widest part of the box (x0, y0)-(x1, y1) that no rect covers,
    at the box's middle height. A rect only counts if it reaches within half_h of that height."""
    cy = (y0 + y1) // 2
    spans = [(x0, x1)]
    for ax0, ay0, ax1, ay1 in rects:
        if ay1 < cy - half_h or ay0 > cy + half_h:
            continue  # above or below the menu
        cut = []
        for s0, s1 in spans:
            if ax1 <= s0 or ax0 >= s1:
                cut.append((s0, s1))  # beside this part
                continue
            if ax0 > s0:
                cut.append((s0, ax0))
            if ax1 < s1:
                cut.append((ax1, s1))
        spans = cut
    if not spans:
        return (x0 + x1) // 2, cy
    s0, s1 = max(spans, key=lambda s: s[1] - s[0])
    return (s0 + s1) // 2, cy


def _menu_spot(win, area, region):
    prefs = bpy.context.preferences
    half_h = int((prefs.view.pie_menu_radius + 40) * prefs.system.ui_scale)
    try:
        rects = _panel_rects(win)
    except Exception:
        rects = []
    for r in area.regions:  # the sidebar (where the PencilDeck panel lives) and the tool bar
        if r.type in {'UI', 'TOOLS'} and r.width > 1 and r.height > 1:
            rects.append((r.x, r.y, r.x + r.width, r.y + r.height))
    return _free_spot(region.x, region.y, region.x + region.width, region.y + region.height, rects, half_h)


def _warp(win, x, y):
    win.cursor_warp(int(x), int(y))  # also moves Blender's idea of the pointer, where menus open


def _tab_action():
    """What Tab does in the 3D Viewport with the user's own keymap: (operator id, properties)."""
    kc = bpy.context.window_manager.keyconfigs.user
    km = kc.keymaps.get("Object Non-modal") if kc is not None else None
    for kmi in (km.keymap_items if km is not None else ()):
        if not (kmi.active and kmi.idname and kmi.type == 'TAB' and kmi.value == 'PRESS') \
                or kmi.any or kmi.shift or kmi.ctrl or kmi.alt or kmi.oskey or getattr(kmi, "hyper", 0):
            continue
        props = {}
        if kmi.properties is not None:
            for p in kmi.properties.bl_rna.properties:
                k = p.identifier
                if k != "rna_type" and kmi.properties.is_property_set(k):
                    v = getattr(kmi.properties, k)
                    if isinstance(v, (bool, int, float, str)):
                        props[k] = v
        return kmi.idname, props
    return "object.mode_set", {"mode": 'EDIT', "toggle": True}


class PENCILDECK_OT_toolbar(bpy.types.Operator):
    """Show or hide the tool bar (T). It can hide itself again after you pick a tool"""
    bl_idname = "pencildeck.toolbar"
    bl_label = "PencilDeck: Tool Bar"

    auto_hide: bpy.props.BoolProperty(default=True)

    def invoke(self, context, event):
        area, region = _canvas_for(context, event)
        if area is None:
            return {'CANCELLED'}
        space = area.spaces.active
        show = not space.show_region_toolbar
        space.show_region_toolbar = show
        area.tag_redraw()
        _toolbar_watch.clear()
        if show and self.auto_hide:
            tool = context.workspace.tools.from_space_view3d_mode(context.mode, create=False)
            _toolbar_watch.update(win=context.window, area=area, tool=tool.idname if tool else "")
            if not bpy.app.timers.is_registered(_toolbar_tick):
                bpy.app.timers.register(_toolbar_tick, first_interval=0.25)
        return {'FINISHED'}


class PENCILDECK_OT_mode_menu(bpy.types.Operator):
    """Do what Tab does in the 3D Viewport (the mode pie, or the Edit mode switch).
    A menu opens in the middle of the free part of the canvas, never behind the panel"""
    bl_idname = "pencildeck.mode_menu"
    bl_label = "PencilDeck: Mode"

    def invoke(self, context, event):
        win = context.window
        area, region = _canvas_for(context, event)
        if win is None or region is None:
            self.report({'WARNING'}, "No 3D Viewport found")
            return {'CANCELLED'}
        idname, props = _tab_action()
        if idname in _MENU_OPS:
            try:
                _warp(win, *_menu_spot(win, area, region))
            except Exception:
                pass  # the menu still opens, only maybe at the old spot
        try:
            mod, fn = idname.split(".", 1)
            op = getattr(getattr(bpy.ops, mod), fn)
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                op('INVOKE_DEFAULT', **props)
        except Exception as e:
            lines = str(e).strip().splitlines()
            self.report({'WARNING'}, lines[-1] if lines else "Could not change the mode")
            return {'CANCELLED'}
        return {'FINISHED'}


class PENCILDECK_OT_new_frame(bpy.types.Operator):
    """Add a blank drawing, or a copy of the current one, a few frames ahead"""
    bl_idname = "pencildeck.new_frame"
    bl_label = "PencilDeck: New or Copy Frame"
    bl_options = {'REGISTER', 'UNDO'}

    step: bpy.props.IntProperty(default=1, min=1, max=24)
    copy: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        layer = _gp_layer(context, self)
        if layer is None:
            return {'CANCELLED'}
        scene = context.scene
        target = scene.frame_current + self.step
        if any(f.frame_number == target for f in layer.frames):
            scene.frame_set(target)
            self.report({'INFO'}, "Frame %d already has a drawing" % target)
            return {'FINISHED'}
        if self.copy:
            src = layer.current_frame()
            if src is None:
                self.report({'WARNING'}, "Nothing to copy on this frame")
                return {'CANCELLED'}
            layer.frames.copy(src.frame_number, target)
        else:
            layer.frames.new(target)
        scene.frame_set(target)
        self.report({'INFO'}, ("Copied drawing to frame %d" if self.copy else "New drawing on frame %d") % target)
        return {'FINISHED'}


class PENCILDECK_OT_hold(bpy.types.Operator):
    """Make the drawing on this frame last one frame longer or shorter. Later drawings move with it"""
    bl_idname = "pencildeck.hold"
    bl_label = "PencilDeck: Hold Longer or Shorter"
    bl_options = {'REGISTER', 'UNDO'}

    delta: bpy.props.IntProperty(default=1, min=-1, max=1)

    def execute(self, context):
        ob = context.view_layer.objects.active
        if ob is None or ob.type != 'GREASEPENCIL' or self.delta == 0:
            self.report({'WARNING'}, "Select a Grease Pencil object first")
            return {'CANCELLED'}
        scene = context.scene
        f = scene.frame_current
        layers = list(ob.data.layers)  # all layers, so line and colour layers stay in sync
        if self.delta < 0:
            for layer in layers:
                nums = {fr.frame_number for fr in layer.frames}
                if f in nums and f + 1 in nums:
                    self.report({'INFO'}, "This drawing already lasts only 1 frame")
                    return {'CANCELLED'}
        moved, last = 0, None
        for layer in layers:
            later = sorted((fr.frame_number for fr in layer.frames if fr.frame_number > f),
                           reverse=self.delta > 0)
            for n in later:
                layer.frames.move(n, n + self.delta)
                moved += 1
                last = n + self.delta if last is None else max(last, n + self.delta)
        if not moved:
            self.report({'INFO'}, "No later drawings to move")
            return {'CANCELLED'}
        if self.delta > 0 and last is not None and last > scene.frame_end:
            scene.frame_end = last
        self.report({'INFO'}, "Drawing held 1 frame longer" if self.delta > 0 else "Drawing held 1 frame shorter")
        return {'FINISHED'}


class PENCILDECK_OT_export(bpy.types.Operator):
    """Render the whole animation to an MP4 video in an "exports" folder next to the .blend file"""
    bl_idname = "pencildeck.export"
    bl_label = "PencilDeck: Export MP4"

    dry_run: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE', 'HIDDEN'})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self, event, title="Export the animation as MP4?",
            message="Renders every frame; this can take a while", confirm_text="Export")

    def execute(self, context):
        if _export["active"] or bpy.app.is_job_running('RENDER'):
            self.report({'WARNING'}, "A render is already running")
            return {'CANCELLED'}
        rd = context.scene.render
        if bpy.data.filepath:
            folder = os.path.join(os.path.dirname(bpy.data.filepath), "exports")
            stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
        else:
            folder = os.path.join(os.path.expanduser("~"), "Videos", "PencilDeck")
            stem = "animation"
        os.makedirs(folder, exist_ok=True)
        ims = rd.image_settings
        _export["restore"] = {"filepath": rd.filepath, "file_format": ims.file_format,
                              "media_type": getattr(ims, "media_type", None),
                              "container": rd.ffmpeg.format, "codec": rd.ffmpeg.codec}
        rd.filepath = os.path.join(folder, "%s_%s_" % (stem, time.strftime("%Y-%m-%d_%H%M")))
        if hasattr(ims, "media_type"):
            ims.media_type = 'VIDEO'
        ims.file_format = 'FFMPEG'
        rd.ffmpeg.format = 'MPEG4'
        rd.ffmpeg.codec = 'H264'
        _export.update(active=True, started=time.monotonic())
        _views_suspend()  # never render a flipped or rotated camera
        if not self.dry_run:
            bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
            self.report({'INFO'}, "Exporting the video to " + folder)
        return {'FINISHED'}


classes = (
    PENCILDECK_OT_navigate,
    PENCILDECK_OT_camera,
    PENCILDECK_OT_onion,
    PENCILDECK_OT_brush_size,
    PENCILDECK_OT_tool,
    PENCILDECK_OT_toolbar,
    PENCILDECK_OT_mode_menu,
    PENCILDECK_OT_new_frame,
    PENCILDECK_OT_hold,
    PENCILDECK_OT_export,
)

_HANDLERS = (("save_pre", "_on_save_pre"), ("save_post", "_on_save_post"), ("load_post", "_on_load_post"))


# ---------------------------------------------------------------- finish shapes with a double tap

# Shape tools (Polyline, Line, Arc, Curve, Box, Circle) keep every tap until you confirm, and
# Blender confirms them only with Enter or the middle mouse button. PencilDeck adds a double tap,
# the way Blender's own polyline gestures (Sculpt mode) finish. Add-ons may not add items to modal
# key maps ("Modal key-maps not supported for add-on key-config"), so the item goes into the key
# map preset in use, only while PencilDeck is on. It is never saved in the preferences.
_FINISH_MAP = "Primitive Tool Modal Map"
_finish_items = []


def _finish_gesture_add():
    kcs = bpy.context.window_manager.keyconfigs
    conf = kcs.active
    km = conf.keymaps.get(_FINISH_MAP) if conf is not None else None
    if km is None:
        return
    for kmi in km.keymap_items:
        if kmi.type == 'LEFTMOUSE' and kmi.value == 'DOUBLE_CLICK' and kmi.propvalue == 'CONFIRM':
            return  # already there (from PencilDeck or the user's own key map)
    _finish_items.append((km, km.keymap_items.new_modal("CONFIRM", 'LEFTMOUSE', 'DOUBLE_CLICK', any=True)))
    kcs.update()


def _finish_gesture_remove():
    for km, kmi in _finish_items:
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass  # that key map preset is gone already
    _finish_items.clear()
    try:
        bpy.context.window_manager.keyconfigs.update()
    except Exception:
        pass


def register():
    for c in classes:
        bpy.utils.register_class(c)
    try:
        os.makedirs(_CMD_DIR, exist_ok=True)
        if os.path.exists(_CMD_FILE):
            os.remove(_CMD_FILE)  # old taps from before Blender started
    except OSError:
        pass
    if not bpy.app.timers.is_registered(_link_tick):
        bpy.app.timers.register(_link_tick, first_interval=0.5, persistent=True)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if globals()[fn] not in lst:
            lst.append(globals()[fn])
    if bpy.context.window_manager.keyconfigs.addon is not None:
        _finish_gesture_add()


def _float_keys_add():
    """The keys PencilDeck Float presses (F13-F24, some with Shift or Ctrl)."""
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None or addon_keymaps:
        return
    km = kc.keymaps.new(name="Window", space_type='EMPTY', region_type='WINDOW')

    def add(idname, key, shift=False, ctrl=False, **props):
        kmi = km.keymap_items.new(idname, key, 'PRESS', shift=shift, ctrl=ctrl)
        for k, v in props.items():
            setattr(kmi.properties, k, v)
        addon_keymaps.append((km, kmi))

    add("pencildeck.navigate", 'F13', mode='PAN')
    add("pencildeck.navigate", 'F14', mode='ZOOM')
    add("pencildeck.camera", 'F16')
    add("pencildeck.onion", 'F17')
    add("pencildeck.mode_menu", 'F17', shift=True)
    add("pencildeck.brush_size", 'F18', factor=0.8)
    add("pencildeck.brush_size", 'F19', factor=1.25)
    add("pencildeck.tool", 'F20', kind='DRAW')
    add("pencildeck.tool", 'F21', kind='ERASE')
    add("pencildeck.tool", 'F22', kind='FILL')
    add("pencildeck.tool", 'F20', shift=True, kind='POLYLINE')
    add("pencildeck.tool", 'F21', shift=True, kind='TRIM')
    add("pencildeck.tool", 'F22', shift=True, kind='EYEDROPPER')
    add("pencildeck.tool", 'F20', ctrl=True, kind='INTERPOLATE')
    add("pencildeck.toolbar", 'F16', shift=True, auto_hide=True)
    add("pencildeck.toolbar", 'F16', ctrl=True, auto_hide=False)
    for step, mods in ((1, {}), (2, {"shift": True}), (3, {"ctrl": True})):
        add("pencildeck.new_frame", 'F23', step=step, copy=False, **mods)
        add("pencildeck.new_frame", 'F24', step=step, copy=True, **mods)


def _float_keys_remove():
    for km, kmi in addon_keymaps:
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    addon_keymaps.clear()


def unregister():
    global _hint
    _float_keys_remove()
    _finish_gesture_remove()
    if _hint is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_hint, 'WINDOW')
        _hint = None
    if bpy.app.timers.is_registered(_toolbar_tick):
        bpy.app.timers.unregister(_toolbar_tick)
    if bpy.app.timers.is_registered(_link_tick):
        bpy.app.timers.unregister(_link_tick)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if globals()[fn] in lst:
            lst.remove(globals()[fn])
    try:
        if _export["active"]:
            _export_finish()
        _views_resume()
        for ob in bpy.data.objects:  # give the camera back as it was
            if ob.type == 'CAMERA' and "tk_view" in ob:
                _view_set(ob, 0, 0)
    except Exception:
        pass
    _toolbar_watch.clear()
    for c in reversed(classes):
        bpy.utils.unregister_class(c)

