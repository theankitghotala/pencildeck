# PencilDeck

A touch-first panel for drawing and animating with Grease Pencil in Blender. Use Blender on a tablet, a touch laptop or a pen display, with no keyboard needed.

> **Status: early development.** Not ready for use yet. Version 1.0 is planned for Windows, macOS and Linux.

## Planned for 1.0

- A see-through touch panel inside Blender, with big buttons for tools, undo and redo, frames, onion skin, timing, and flipping or turning the canvas
- One tap for a clean, distraction-free drawing layout
- Touch-sized pop-ups for brushes, colour and layers
- Size and opacity sliders that work with every brush
- A short setup guide on first start
- PencilDeck Float: an optional floating panel for Windows

## Works with

- An iPad or Android tablet showing your computer's screen (for example with SpaceDesk or Sidecar)
- Touch laptops, Surface devices and pen displays

## What's in this repository

| Folder | What it is |
| --- | --- |
| `extension/` | The Blender extension (Blender 5.2 or newer): `panel.py` is the PencilDeck tab in the sidebar and its pop-ups, `drawing_setup.py` the "Set up for drawing" button, `guide.py` the welcome card and quick guide, `core.py` the actions shared with PencilDeck Float |
| `float/` | PencilDeck Float, the optional floating panel for Windows (AutoHotkey v2), formerly Blender Touch Keys. Settings: `%APPDATA%\PencilDeck\PencilDeck Float.ini` |

## Privacy

PencilDeck works offline and collects no data.

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).

Blender is a trademark of the Blender Foundation. PencilDeck is not made by, affiliated with or endorsed by the Blender Foundation.
