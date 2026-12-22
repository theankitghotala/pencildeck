# PencilDeck: touch-first panel for drawing and animating with Grease Pencil in Blender.
# Name, version and licence live in blender_manifest.toml.
#   core.py   the actions behind every button, and the link to PencilDeck Float (Windows)
#   panel.py  the touch panel inside Blender (3D Viewport sidebar, "PencilDeck" tab)
# SPDX-License-Identifier: GPL-3.0-or-later

if "core" in locals():  # Blender is reloading the extension: reload its parts too
    import importlib
    importlib.reload(core)
    importlib.reload(panel)
else:
    from . import core, panel


def register():
    core.register()
    panel.register()


def unregister():
    panel.unregister()
    core.unregister()
