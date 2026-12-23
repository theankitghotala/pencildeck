# PencilDeck

A touch-first panel for drawing and animating with Grease Pencil in Blender. Use Blender on a tablet, a touch laptop or a pen display, with no keyboard needed. Free and open source.

![PencilDeck next to a full canvas in Blender](docs/images/setup.png)

> **Status: beta.** Version 0.1.0 works on Windows. macOS and Linux should work too but haven't been tested yet. If you try it there, please [tell us how it went](https://github.com/theankitghotala/pencildeck/issues).

**Install page:** https://theankitghotala.github.io/pencildeck/

## Contents

- [Install](#install)
- [First steps](#first-steps)
- [The panel](#the-panel)
- [Shapes without a keyboard](#shapes-without-a-keyboard)
- [PencilDeck Float (Windows, optional)](#pencildeck-float-windows-optional)
- [Updates](#updates)
- [Problems?](#problems)
- [Remove PencilDeck](#remove-pencildeck)
- [For developers](#for-developers)

## Install

You need **Blender 5.2 or newer**. Pick one of these three ways.

1. **Drag and drop (easiest).** Open the [install page](https://theankitghotala.github.io/pencildeck/) and drag the blue PencilDeck button into Blender's window. Click Install. Blender also adds PencilDeck's update list, so new versions show up by themselves. If Blender asks, allow online access.
2. **Add the update list by hand.** In Blender, go to Edit → Preferences → Get Extensions. Open the Repositories menu (the small ⌄ at the top right) → **+** → **Add Remote Repository**, and paste:
   ```
   https://theankitghotala.github.io/pencildeck/index.json
   ```
   Then search for PencilDeck and click Install.
3. **Offline.** Download `pencildeck-<version>.zip` from the install page. In Blender, go to Get Extensions → ⌄ → **Install from Disk** and pick the file. You won't get automatic updates this way.

## First steps

1. The **PencilDeck** tab opens in the 3D Viewport's sidebar by itself the first time. If you close the sidebar, press **N** or use View → Sidebar.
2. Tap **Set up for drawing**. In one tap you get:
   - a PencilDeck workspace (a full canvas with a timeline strip);
   - something to draw on (it makes a "Drawing" if there isn't one);
   - Draw mode and the camera view.
3. **Brush**, **Colour** and **Layers** at the top of the panel open pop-ups. Tap outside a pop-up to close it.
4. Draw! The **?** at the top of the panel opens a quick guide at any time.

![The Brush, Colour and Layers pop-ups](docs/images/popups.png)

## The panel

| Section | What's in it |
| --- | --- |
| Main | Undo and Redo. Brush, Colour and Layers pop-ups. Play, frame and keyframe jumps. **New** and **Copy** add a drawing a few frames on. The tools: Draw, Erase, Fill, Polyline, Trim, Pick colour, Interpolate and All tools. Onion skin. Mode menu |
| Brush | **Size** and **Opacity**, the same values as Blender's own tool settings bar (metres or pixels, whichever your brush uses). **Steady** (smooth stroke) and **Pressure** |
| Timing | **Hold −1 / +1**: make a drawing shorter or longer. Onion-skin frames. **Animate on 1s, 2s or 3s**: how far New and Copy jump |
| Canvas | **Fit**, **Flip** and **Turn** the canvas, **Pan** and **Zoom** with one finger. **Clean screen** hides every bar except this panel. **Full-canvas workspace** opens the PencilDeck workspace |
| Drawing options | Auto key, Draw behind, Join strokes, Multi-frame, Close gaps, and **Export MP4**, which asks before it starts |

![The welcome card and the quick guide](docs/images/guide.png)

## Shapes without a keyboard

Blender's shape tools (Polyline, Line, Arc, Curve, Box, Circle) keep going until you confirm them, and normally only Enter does that. With PencilDeck, **double-tap the canvas** to finish a shape:

- Double-tap the last point to finish there.
- Double-tap anywhere else to add one last point there and finish.

Right-click cancels a shape. On most touch screens, a long press counts as a right-click.

If double-taps don't register, make the two taps quicker or closer together. You can also raise Preferences → Input → Double Click Speed.

## PencilDeck Float (Windows, optional)

PencilDeck Float is a floating glass panel that sits *outside* Blender. It has keys that a panel inside Blender can't offer: Enter, Esc, Ctrl, Shift, Alt, Tab and a number pad.

It's handy when Blender runs on a tablet screen (for example an iPad with SpaceDesk). Tapping it never takes focus away from Blender. It talks to the PencilDeck extension, so its switches light up with Blender's state.

- Download **PencilDeck-Float-<version>.exe** from the install page and run it. The .exe isn't signed, so Windows may warn about an unknown app: click More info → Run anyway.
- If you have [AutoHotkey v2](https://www.autohotkey.com/), you can run the **.ahk** script instead.
- Right-click its tray icon for **Start with Windows**, **Customize...** and **Exit**. On a laptop keyboard, **Ctrl+Alt+K** shows or hides it.
- Its settings are saved in `%APPDATA%\PencilDeck\PencilDeck Float.ini`.
- PencilDeck listens for Float's keys (F13–F24) only while Float is open.

Float used to be called Blender Touch Keys. The first time it starts, it takes over Blender Touch Keys' settings and closes the old panel.

## Updates

If you installed with drag and drop or the update list, Blender checks for new versions itself. Go to Edit → Preferences → Get Extensions to see and install them. Each version's changes are in [CHANGELOG.md](CHANGELOG.md).

## Problems?

- **I can't see the panel.** Press **N** over the 3D Viewport and tap the **PencilDeck** tab. Or go to Edit → Preferences → Add-ons → PencilDeck → **Open the PencilDeck tab now**.
- **The tools are missing.** They show in Draw mode. Tap **Set up for drawing**, or switch to Draw mode yourself.
- **A shape won't finish.** Double-tap the canvas (see [Shapes without a keyboard](#shapes-without-a-keyboard)).
- **Float's dot is red.** Blender isn't answering. Check that Blender is open and that PencilDeck is turned on in Preferences → Add-ons.
- **Something else.** [Report a problem](https://github.com/theankitghotala/pencildeck/issues). Tell us your Blender version and system, and what you tapped.

## Remove PencilDeck

Go to Edit → Preferences → Add-ons, find PencilDeck, then use its ⌄ menu → Uninstall. To remove PencilDeck Float, exit it from its tray icon and delete the file. Its settings are in `%APPDATA%\PencilDeck`.

## Privacy

PencilDeck works offline and collects no data. Blender only goes online to check PencilDeck's update list if you allowed online access.

## For developers

| Folder | What it is |
| --- | --- |
| `extension/` | The Blender extension (Blender 5.2 or newer).<br>`panel.py`: the PencilDeck tab in the sidebar and its pop-ups.<br>`drawing_setup.py`: the "Set up for drawing" button.<br>`guide.py`: the welcome card and quick guide.<br>`core.py`: the actions shared with PencilDeck Float. |
| `float/` | PencilDeck Float, the optional floating panel for Windows (AutoHotkey v2). |
| `tools/` | `build_release.py` makes a release: the extension zip, the update list, the install page and Float's .exe. `site_template.html` is the install page. |
| `docs/images/` | Pictures for this guide and the install page. |

How to make a release is in [RELEASING.md](RELEASING.md).

## Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).

Blender is a trademark of the Blender Foundation. PencilDeck is not made by, affiliated with or endorsed by the Blender Foundation.
