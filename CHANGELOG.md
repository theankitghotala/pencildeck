# Changelog

All notable changes to PencilDeck. Versions follow MAJOR.MINOR.PATCH: a fix raises PATCH, a new feature raises MINOR, a big change raises MAJOR.

## Unreleased

## 0.1.0 (beta), 23 December 2026

The first public test version.

### Added
- Install page with drag-and-drop install: https://theankitghotala.github.io/pencildeck/. It hosts PencilDeck's own update list, so Blender finds new versions by itself, and the full guide is in the README.
- PencilDeck Float comes as a ready-to-run .exe for Windows, with the .ahk script for AutoHotkey v2 users.
- tools/build_release.py builds a release in one go: the extension (checked and packed by Blender), the update list, the install page and Float's .exe.
- Setup guide. The first time PencilDeck is turned on, it opens the sidebar on the PencilDeck tab. A welcome card with three first steps stays at the top of the panel until you tap "Got it". The "?" in the panel's header opens a quick guide at any time, with links to the full guide and to report a problem. The same guide is in Preferences > Add-ons > PencilDeck.
- Set up for drawing: one button that gets you ready to draw. It opens a PencilDeck workspace (a full canvas with a timeline strip, copied the first time from Blender's own 2D Animation template) and finds or makes something to draw on. A new drawing stays in front of 3D objects and gets a camera if the scene has none. Then it switches to Draw mode, looks through the camera, and opens this panel with the tool bar, tool settings bar and brush shelf hidden. The button shows when you're not in Draw mode. In other workspaces, the Canvas section has a "Full-canvas workspace" button that does the same.
- Brush, Colour and Layers buttons at the top of the panel (in Draw mode). Each opens a pop-up that closes when you tap outside it:
  - Brush: Blender's own brush picker, with every brush and a search.
  - Colour: Colour or Material switch, a colour wheel, two colours to swap, Mix, and palettes. In Material mode it lists the object's materials.
  - Layers: New, Copy, Delete, Up, Down and Merge down as big buttons, the layer list (show, lock, onion), and Opacity.
- The PencilDeck tab in the 3D Viewport's sidebar (press N), with big touch-sized buttons:
  - Main: Undo, Redo, playback and frame number, New and Copy drawing, the tools (Draw, Erase, Fill, Polyline, Trim, Pick colour, Interpolate, All tools), onion skin on or off, and the mode menu.
  - Brush: Size and Opacity that always match Blender's own tool settings bar (metres for brushes whose Size Unit is Scene), Steady and Pressure.
  - Timing: Hold -1 and +1, onion-skin frames, and Animate on 1s, 2s or 3s for New and Copy.
  - Canvas: Fit, Flip, Turn left or right, Pan and Zoom, and Clean screen (hides every bar but this panel).
  - Drawing options: Auto key, Draw behind, Join strokes, Multi-frame, Close gaps and Export MP4.
- Export MP4 from the panel asks before it starts rendering.
- Double-tap the canvas to finish a shape (Polyline, Line, Arc, Curve, Box, Circle), so no Enter key is needed. Blender's own polyline gestures in Sculpt mode finish the same way. The panel shows this tip while a shape tool is active.

### Changed
- PencilDeck Float 0.1.0 is the floating panel that used to be called Blender Touch Keys 2.2.4:
  - Its window, title bar and tray icon say PencilDeck Float, and the small tab says "Deck".
  - Settings moved to %APPDATA%\PencilDeck\PencilDeck Float.ini.
  - Its command folder is now %TEMP%\PencilDeck.
  - The first time it starts, it takes over Blender Touch Keys' settings and "Start with Windows" shortcut, and closes the old panel.
- PencilDeck listens for Float's keys (F13-F24) only while Float is open, and stops 5 seconds after it closes. Without Float, tooltips no longer show "Shortcut: F20".
- New name: PencilDeck (the project started as "Blender Touch Keys"). Starting point: the Touch Keys add-on 2.0.3 (now `extension/`) and its floating panel 2.2.4 (now `float/`).
- Operator names are now `pencildeck.*` (were `touchkeys.*`).
- The mode menu opens clear of the sidebar and the tool bar too.
- Tapping Pan or Zoom again turns it off.

### Fixed
- Clean screen now also hides the tool settings bar. Blender slid the bars away, and after the slide the tool settings bar came back.
