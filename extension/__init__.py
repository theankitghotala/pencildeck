# PencilDeck: touch-first panel for drawing and animating with Grease Pencil in Blender.
# Name, version and licence live in blender_manifest.toml.
#   core.py           the actions behind every button, and the link to PencilDeck Float (Windows)
#   drawing_setup.py  "Set up for drawing": the PencilDeck workspace and everything needed to draw
#   guide.py          the welcome card, the quick guide and the add-on preferences
#   panel.py          the touch panel inside Blender (3D Viewport sidebar, "PencilDeck" tab)
# SPDX-License-Identifier: GPL-3.0-or-later

if "core" in locals():  # Blender is reloading the extension: reload its parts too
    import importlib
    importlib.reload(core)
    importlib.reload(drawing_setup)
    importlib.reload(guide)
    importlib.reload(panel)
else:
    from . import core, drawing_setup, guide, panel


def register():
    core.register()
    drawing_setup.register()
    guide.register()
    panel.register()


def unregister():
    panel.unregister()
    guide.unregister()
    drawing_setup.unregister()
    core.unregister()
