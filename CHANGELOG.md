# Changelog

All notable changes to PencilDeck. Versions follow MAJOR.MINOR.PATCH: a fix raises PATCH, a new feature raises MINOR, a big change raises MAJOR.

## Unreleased

### Added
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
- New name: PencilDeck (the project started as "Blender Touch Keys"). Starting point: the Touch Keys add-on 2.0.3 (now `extension/`) and its floating panel 2.2.4 (now `float/`).
- Operator names are now `pencildeck.*` (were `touchkeys.*`).
- The mode menu opens clear of the sidebar and the tool bar too.
- Tapping Pan or Zoom again turns it off.

### Fixed
- Clean screen now also hides the tool settings bar. Blender slid the bars away, and after the slide the tool settings bar came back.
