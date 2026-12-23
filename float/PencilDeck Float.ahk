#Requires AutoHotkey v2.0
#SingleInstance Force
;@Ahk2Exe-SetName PencilDeck Float
;@Ahk2Exe-SetDescription PencilDeck Float: a touch key panel for Blender
;@Ahk2Exe-SetVersion 0.1.0
;@Ahk2Exe-SetCopyright GPL-3.0-or-later
;@Ahk2Exe-SetOrigFilename PencilDeck Float.exe
Persistent
CoordMode("Mouse", "Screen")

; ====================================================================
;  PencilDeck Float 0.1.0  -  a glass key panel for Blender (AutoHotkey v2)
;  Part of PencilDeck (https://github.com/theankitghotala/pencildeck).
;  Before 0.1.0 it was called Blender Touch Keys (last version 2.2.4).
;
;  Made for drawing in Blender on an iPad mirrored with SpaceDesk (Windows).
;  - Tapping the panel never takes focus away from Blender.
;  - Gear button: choose sections, icons only, size, see-through, theme.
;  - Minus button: shrink to a small "Deck" tab. Tap the tab to open it.
;  - Drag the title to move the panel. It remembers where you put it.
;  - Pan, Zoom, Camera, Onion, the tools, brush size and New/Copy frame
;    need the PencilDeck extension in Blender (it listens for keys F13-F24
;    while this panel is open).
;  - Canvas, Timing, Drawing options and the side sliders talk to PencilDeck
;    through a small command file; PencilDeck sends Blender's state back, so
;    switches light up. The dot next to the title is green while that works.
;  - Settings live in %APPDATA%\PencilDeck\PencilDeck Float.ini.
;  - Laptop keyboard: Ctrl+Alt+K shows or hides the panel.
; ====================================================================

APP          := "PencilDeck Float"
APP_DIR      := A_AppData "\PencilDeck"
INI          := APP_DIR "\PencilDeck Float.ini"
LNK          := A_Startup "\PencilDeck Float.lnk"
MoveFromTouchKeys()
BLENDER      := "ahk_exe blender.exe"
BLENDER_MAIN := "ahk_class GHOST_WindowClass ahk_exe blender.exe"
ACCENT       := 0xFF0A84FF

; ---------- Settings (the gear button changes these; saved in the .ini) ----------
SWITCHES := ["main", "play", "draw", "more", "canvas", "timing", "opts", "view", "keys", "nums", "sliders"
           , "iconsOnly", "autoHide", "blur", "toolbarAuto", "pointerBackAll"]
Cfg := Map("main", 1, "play", 1, "draw", 1, "more", 0, "canvas", 1, "timing", 1, "opts", 1
         , "view", 1, "keys", 1, "nums", 0, "sliders", 1
         , "iconsOnly", 0, "autoHide", 1, "blur", 0, "toolbarAuto", 1, "pointerBackAll", 0
         , "size", "M", "glass", "Mid", "theme", "Light", "step", "1")
for k, v in Cfg.Clone()
    Cfg[k] := IniRead(INI, "settings", k, v)
for k in SWITCHES
    Cfg[k] := (IsInteger(Cfg[k]) && Cfg[k] != 0) ? 1 : 0
; 2.2.3: the old "pointerBack" switch (on by default before) is gone; the new one starts off
if (IniRead(INI, "settings", "pointerBack", "") != "")
    try IniDelete(INI, "settings", "pointerBack")

; ---------- Buttons: id, icon, label, action, style, repeat while held ----------
; Icons: "g:" + Segoe Fluent Icons glyph, "t:" + text, "c:" + drawn shape.
; Actions: "send:" + AutoHotkey keys (^ Ctrl, + Shift, ! Alt), "hold:" sticky key,
;          "nav:" pan/zoom mode, "frame:" new/copy frame, "esc", "scrub",
;          "cmd:" a command for PencilDeck in Blender (written to the command file).
Btn := Map()
AddBtn("undo",      Gl(0xE7A7), "Undo",   "send:^z", "", true)
AddBtn("redo",      Gl(0xE7A6), "Redo",   "send:^+z", "", true)
AddBtn("esc",       Gl(0xE711), "Esc",    "esc", "red")
AddBtn("enter",     Gl(0xE73E), "Enter",  "send:{Enter}", "green")
AddBtn("start",     Gl(0xE892), "Start",  "send:+{Left}")
AddBtn("play",      Gl(0xE768), "Play / Pause", "send:{Space}", "accent")
AddBtn("keyprev",   "c:keyprev", "Key",   "send:{Down}", "", true)
AddBtn("frameprev", Gl(0xE76B), "Frame",  "send:{Left}", "", true)
AddBtn("framenext", Gl(0xE76C), "Frame",  "send:{Right}", "", true)
AddBtn("keynext",   "c:keynext", "Key",   "send:{Up}", "", true)
AddBtn("scrub",     "",         "Drag to scrub frames", "scrub", "scrub")
AddBtn("tdraw",     Gl(0xE70F), "Draw",   "send:{F20}")
AddBtn("terase",    Gl(0xE75C), "Erase",  "send:{F21}")
AddBtn("tfill",     Gl(0xE790), "Fill",   "send:{F22}")
AddBtn("onion",     Gl(0xE81E), "Onion",  "send:{F17}")
AddBtn("toolbar",   "t:T",      "tools",  "toolbar")
AddBtn("tpoly",     "c:polyline", "Polyline", "send:+{F20}")
AddBtn("ttrim",     Gl(0xE8C6), "Trim",   "send:+{F21}")
AddBtn("teyedrop",  "c:eyedrop", "Eyedrop", "send:+{F22}")
AddBtn("tinterp",   "c:interp", "Interp", "send:^{F20}")
AddBtn("sizedown",  "c:dot",    "Size",   "send:{F18}", "", true)
AddBtn("sizeup",    "c:bigdot", "Size",   "send:{F19}", "", true)
AddBtn("fnew",      Gl(0xE710), "New",    "frame:new")
AddBtn("fcopy",     Gl(0xE8C8), "Copy",   "frame:copy")
AddBtn("pan",       Gl(0xE7C2), "Pan",    "nav:pan")
AddBtn("zoom",      Gl(0xE71E), "Zoom",   "nav:zoom")
AddBtn("camera",    Gl(0xE722), "Camera", "send:{F16}")
AddBtn("max",       Gl(0xE740), "Max",    "send:^{Space}")
AddBtn("ctrl",      "t:Ctrl",   "erase",  "hold:Ctrl")
AddBtn("shift",     "t:Shift",  "steady", "hold:Shift")
AddBtn("alt",       "t:Alt",    "",       "hold:Alt")
AddBtn("tab",       "t:Tab",    "mode",   "mode")
loop 10
    AddBtn("n" (A_Index - 1), "t:" (A_Index - 1), "", "send:" (A_Index - 1))
AddBtn("bksp",      Gl(0xE750), "Back",   "send:{Backspace}", "", true)
AddBtn("minus",     "t:-",      "",       "send:-")
AddBtn("dot",       "t:.",      "",       "send:.")
AddBtn("del",       Gl(0xE74D), "Del",    "send:{Delete}")
AddBtn("nenter",    Gl(0xE73E), "Enter",  "send:{Enter}", "green")
AddBtn("studio",    "c:studio",  "Studio",   "cmd:studio")
AddBtn("flip",      "c:flip",    "Flip",     "cmd:flip")
AddBtn("rotl",      "c:rotl",    "Turn",     "cmd:rot-")
AddBtn("rotr",      "c:rotr",    "Turn",     "cmd:rot+")
AddBtn("holdm",     "t:" Chr(0x2212) "1", "Shorter", "cmd:hold-")
AddBtn("holdp",     "t:+1",      "Longer",   "cmd:hold+")
AddBtn("onionm",    "c:onion-",  "Onion",    "cmd:onion-")
AddBtn("onionp",    "c:onion+",  "Onion",    "cmd:onion+")
AddBtn("autokey",   "c:rec",     "Auto key", "cmd:autokey")
AddBtn("behind",    "c:behind",  "Behind",   "cmd:behind")
AddBtn("join",      "c:join",    "Join",     "cmd:join")
AddBtn("multi",     "c:multi",   "Multi",    "cmd:multi")
AddBtn("steady",    "c:steady",  "Steady",   "cmd:steady")
AddBtn("gaps",      "c:gaps",    "Gaps",     "cmd:gaps")
AddBtn("export",    Gl(0xE714),  "Export MP4", "cmd:export")
; buttons that light up from Blender's state, and small number badges
for id, key in Map("studio", "studio", "flip", "flip", "autokey", "ak", "behind", "behind", "join", "join"
                 , "multi", "multi", "steady", "steady", "gaps", "gaps", "onion", "onion", "export", "export")
    Btn[id].state := key
Btn["onionp"].badge := "on"
; tool buttons light up while that tool is active in Blender, T while the tool bar is open
for id, kind in Map("tdraw", "draw", "terase", "erase", "tfill", "fill", "tpoly", "polyline"
                  , "ttrim", "trim", "teyedrop", "eyedropper", "tinterp", "interpolate")
    Btn[id].tool := kind
Btn["toolbar"].state := "tb"
Btn["export"].confirm := true, Btn["export"].armed := 0
Btn["rotr"].badge := "rot"

; ---------- Sections (4 columns; "id:2" makes a button 2 columns wide) ----------
SECTIONS := [
    {id: "main", title: "Main",     rows: [["undo", "redo", "esc", "enter"]]},
    {id: "play", title: "Playback", rows: [["start", "play:2", "onion"], ["keyprev", "frameprev", "framenext", "keynext"], ["scrub:4"]]},
    {id: "draw", title: "Draw",     rows: [["tdraw", "terase", "tfill", "toolbar"], ["sizedown", "sizeup", "fnew", "fcopy"]]},
    {id: "more", title: "More tools", rows: [["tpoly", "ttrim", "teyedrop", "tinterp"]]},
    {id: "canvas", title: "Canvas", rows: [["studio", "flip", "rotl", "rotr"]]},
    {id: "timing", title: "Timing", rows: [["holdm", "holdp", "onionm", "onionp"]]},
    {id: "opts", title: "Drawing options", rows: [["autokey", "behind", "join", "multi"], ["steady", "gaps", "export:2"]]},
    {id: "view", title: "View",     rows: [["pan", "zoom", "camera", "max"]]},
    {id: "keys", title: "Keys",     rows: [["ctrl", "shift", "alt", "tab"]]},
    {id: "nums", title: "Numbers",  rows: [["n7", "n8", "n9", "bksp"], ["n4", "n5", "n6", "minus"], ["n1", "n2", "n3", "dot"], ["n0:2", "del", "nenter"]]}
]
SET_ROWS := [
    {type: "sw",  key: "main",      label: "Main buttons"},
    {type: "sw",  key: "play",      label: "Playback"},
    {type: "sw",  key: "draw",      label: "Draw tools and frames"},
    {type: "sw",  key: "more",      label: "More tools"},
    {type: "sw",  key: "canvas",    label: "Canvas: studio, flip, turn"},
    {type: "sw",  key: "timing",    label: "Timing and onion"},
    {type: "sw",  key: "opts",      label: "Drawing options"},
    {type: "sw",  key: "view",      label: "Pan, zoom, camera"},
    {type: "sw",  key: "keys",      label: "Ctrl, Shift, Alt, Tab"},
    {type: "sw",  key: "nums",      label: "Number pad"},
    {type: "sw",  key: "sliders",   label: "Side sliders"},
    {type: "sw",  key: "iconsOnly", label: "Icons only"},
    {type: "seg", key: "size",      label: "Size",          opts: ["S", "M", "L"]},
    {type: "seg", key: "glass",     label: "See-through",   opts: ["Less", "Mid", "More"]},
    {type: "seg", key: "theme",     label: "Theme",         opts: ["Light", "Dark"]},
    {type: "seg", key: "step",      label: "New/Copy step", opts: ["1", "2", "3"]},
    {type: "sw",  key: "toolbarAuto", label: "T closes after a pick"},
    {type: "sw",  key: "pointerBackAll", label: "Pointer back, all buttons"},
    {type: "sw",  key: "autoHide",  label: "Only over Blender"},
    {type: "sw",  key: "blur",      label: "Frosted blur (test)"},
    {type: "done", key: "",         label: "Done"}
]

; ---------- State ----------
held      := Map("Ctrl", false, "Shift", false, "Alt", false)
navMode   := ""
page      := "keys"
wanted    := true
shown     := ""
collapsed := IniRead(INI, "panel", "collapsed", "0") = "1"
pressedId := ""
scrubbing := false
scrubX    := 0
repId     := ""
hits      := []
hdrBottom := 0
lastPtr   := {ok: false, x: 0, y: 0}    ; where the pen last was over Blender
lastPtrWin := 0
BS        := Map()     ; Blender's state, sent by the add-on (WM_COPYDATA)
BS_raw    := ""
linkTick  := 0         ; when the add-on last talked to us
linkShown := -1
CMD_DIR   := A_Temp "\PencilDeck"
CMD_FILE  := CMD_DIR "\cmd.txt"
try DirCreate(CMD_DIR)
sideX     := IniRead(INI, "sliders", "x", "")
sideY     := IniRead(INI, "sliders", "y", "")
sideShown := 0
sideHits  := []
slideKey  := ""        ; slider being dragged: "size" or "str"
slideVal  := Map("size", 0.3, "str", 1.0)
slideSent := 0
slideLocal := Map("size", 0, "str", 0)
px := IniRead(INI, "panel", "x", "")
py := IniRead(INI, "panel", "y", "")

; ---------- GDI+ ----------
if !DllCall("GetModuleHandle", "Str", "gdiplus", "Ptr")
    DllCall("LoadLibrary", "Str", "gdiplus", "Ptr")
gsi := Buffer(24, 0)
NumPut("UInt", 1, gsi)
gdipToken := 0
DllCall("gdiplus\GdiplusStartup", "Ptr*", &gdipToken, "Ptr", gsi, "Ptr", 0)
FMT_C := 0, FMT_L := 0
DllCall("gdiplus\GdipCreateStringFormat", "Int", 0x5000, "Int", 0, "Ptr*", &FMT_C)
DllCall("gdiplus\GdipSetStringFormatAlign", "Ptr", FMT_C, "Int", 1)
DllCall("gdiplus\GdipSetStringFormatLineAlign", "Ptr", FMT_C, "Int", 1)
DllCall("gdiplus\GdipCreateStringFormat", "Int", 0x5000, "Int", 0, "Ptr*", &FMT_L)
DllCall("gdiplus\GdipSetStringFormatLineAlign", "Ptr", FMT_L, "Int", 1)
FontCache := Map()
ICON_FONT := HasFont("Segoe Fluent Icons") ? "Segoe Fluent Icons" : "Segoe MDL2 Assets"

; ---------- Windows ----------
; E0x08080000 = WS_EX_NOACTIVATE (never steals focus) + WS_EX_LAYERED (see-through glass)
opts   := "+AlwaysOnTop -Caption +ToolWindow -DPIScale +E0x08080000"
panel  := Gui(opts, APP)
tabGui := Gui(opts, APP " tab")
sideGui := Gui(opts, APP " sliders")
NoTouchDelay(panel.Hwnd)
NoTouchDelay(tabGui.Hwnd)
NoTouchDelay(sideGui.Hwnd)

if (IsInteger(px) && IsInteger(py) && OnScreen(px, py))
    px := Integer(px), py := Integer(py)
else
    DefaultPos()

A_IconTip := APP
if FileExist(A_ScriptDir "\PencilDeck Float.ico")
    try TraySetIcon(A_ScriptDir "\PencilDeck Float.ico")
A_TrayMenu.Delete()
A_TrayMenu.Add("Show / hide panel  (Ctrl+Alt+K)", (*) => ToggleWanted())
A_TrayMenu.Add("Customize...", (*) => OpenSettings())
A_TrayMenu.Add("Reset position", (*) => ResetPos())
A_TrayMenu.Add("Start with Windows", ToggleStartup)
A_TrayMenu.Add()
A_TrayMenu.Add("Exit", (*) => ExitApp())
A_TrayMenu.Default := "Show / hide panel  (Ctrl+Alt+K)"
if FileExist(LNK)
    A_TrayMenu.Check("Start with Windows")

OnMessage(0x0201, OnDown)     ; WM_LBUTTONDOWN
OnMessage(0x0203, OnDown)     ; WM_LBUTTONDBLCLK: a fast second tap
OnMessage(0x0202, OnUp)       ; WM_LBUTTONUP
OnMessage(0x0200, OnMove)     ; WM_MOUSEMOVE
OnMessage(0x0215, OnLost)     ; WM_CAPTURECHANGED
OnMessage(0x0232, OnMoved)    ; WM_EXITSIZEMOVE: the panel was dragged
OnMessage(0x004A, OnCopyData) ; WM_COPYDATA: Blender's state from the add-on
OnExit(Cleanup)
SetTimer(Refresh, 250)
SetTimer(TrackPointer, 40)
Refresh(true)
if (IniRead(INI, "panel", "welcomed", "0") != "1") {
    TrayTip("Switch to Blender and the key panel appears.", APP)
    IniWrite(1, INI, "panel", "welcomed")
}

^!k::ToggleWanted()

; ============================== Buttons ==============================

Gl(code) => "g:" Chr(code)

AddBtn(id, icon, label, action, style := "", rep := false) {
    Btn[id] := {icon: icon, label: label, action: action, style: style, rep: rep}
}

DoAction(b) {
    global navMode
    a := b.action
    if b.HasOwnProp("confirm") {
        if (A_TickCount > b.armed) {        ; first tap: ask for a second one
            b.armed := A_TickCount + 3000
            Render()
            SetTimer(Render, -3100)
            return
        }
        b.armed := 0
    }
    if (a = "esc") {
        navMode := ""
        SendToBlender("{Esc}")
        Render()
    } else if (SubStr(a, 1, 5) = "send:") {
        SendToBlender(SubStr(a, 6))
    } else if (SubStr(a, 1, 5) = "hold:") {
        ToggleHold(SubStr(a, 6))
    } else if (SubStr(a, 1, 4) = "nav:") {
        ToggleNav(SubStr(a, 5))
    } else if (SubStr(a, 1, 6) = "frame:") {
        mods := (Cfg["step"] = "2") ? "+" : (Cfg["step"] = "3") ? "^" : ""
        SendToBlender(mods . ((a = "frame:new") ? "{F23}" : "{F24}"))
    } else if (SubStr(a, 1, 4) = "cmd:") {
        SendCmd(SubStr(a, 5))
    } else if (a = "mode") {
        ; Shift+F17 = the add-on's mode key: does what Tab does, but a menu (like the mode pie)
        ; opens in the free middle of the canvas instead of behind the panel.
        ; Without the add-on answering, plain Tab.
        SendToBlender(LinkAlive() ? "+{F17}" : "{Tab}")
    } else if (a = "toolbar") {
        ; Shift+F16 = tool bar hides itself after a pick, Ctrl+F16 = it stays open
        SendToBlender(Cfg["toolbarAuto"] ? "+{F16}" : "^{F16}")
    }
}

; Remembers where the pen or finger last was over Blender (checked 25 times a second).
TrackPointer() {
    global lastPtr, lastPtrWin
    MouseGetPos(&mx, &my, &hw)
    if (!hw || hw = panel.Hwnd || hw = tabGui.Hwnd)
        return
    if (hw != lastPtrWin) {
        try
            name := WinGetProcessName("ahk_id " hw)
        catch
            return
        if (name != "blender.exe")
            return
        lastPtrWin := hw
    }
    lastPtr := {ok: true, x: mx, y: my}
}

; Enter puts the pointer back where the pen was before it sends its key, so a shape
; tool (Polyline, Line) ends exactly there. Other buttons leave the pointer on the
; panel unless "Pointer back, all buttons" is on (off by default since 2.2.3: the
; add-on frees the mouse during shape tools, which was the real cause of the extra
; polyline line, and the jump after every tap was annoying).
RestorePointer(isEnter := false) {
    if (!lastPtr.ok || (!isEnter && !Cfg["pointerBackAll"]))
        return
    MouseMove(lastPtr.x, lastPtr.y, 0)
    if isEnter {
        ; nudge once and wait a little longer, so Blender surely sees the pen's spot
        Sleep(25)
        MouseMove(lastPtr.x + 1, lastPtr.y, 0)
        MouseMove(lastPtr.x, lastPtr.y, 0)
        Sleep(45)
    } else {
        Sleep(30)
    }
}

; Sends keys to Blender. Ctrl/Shift/Alt that are held by the panel are lifted
; for a moment so each button sends exactly its own shortcut.
SendToBlender(keys) {
    if !FocusBlender()
        return
    for name, down in held {
        if down {
            if (name = "Alt")
                Send("{Blind}{vkE8}")
            Send("{" name " up}")
        }
    }
    Send(keys)
    for name, down in held {
        if down
            Send("{" name " down}")
    }
}

FocusBlender() {
    if WinActive(BLENDER)
        return true
    if !WinExist(BLENDER_MAIN)
        return false
    WinActivate(BLENDER_MAIN)
    return WinWaitActive(BLENDER_MAIN, , 1) != 0
}

ToggleHold(name) {
    if held[name] {
        if (name = "Alt")
            Send("{Blind}{vkE8}")      ; stops Windows opening the window menu
        Send("{" name " up}")
        held[name] := false
    } else {
        if !FocusBlender()
            return
        Send("{" name " down}")
        held[name] := true
    }
    Render()
}

ReleaseAll() {
    for name, down in held {
        if down {
            if (name = "Alt")
                Send("{Blind}{vkE8}")
            Send("{" name " up}")
            held[name] := false
        }
    }
}

ToggleNav(mode) {
    global navMode
    if (navMode = mode) {
        SendToBlender("{F15}")
        navMode := ""
    } else {
        SendToBlender((mode = "pan") ? "{F13}" : "{F14}")
        navMode := mode
    }
    Render()
}

IsActive(b) {
    a := b.action
    if (SubStr(a, 1, 5) = "hold:")
        return held[SubStr(a, 6)]
    if (SubStr(a, 1, 4) = "nav:")
        return navMode = SubStr(a, 5)
    if b.HasOwnProp("state")
        return BS.Has(b.state) && BS[b.state] = "1"
    if b.HasOwnProp("tool")
        return BS.Has("tool") && BS["tool"] = b.tool
    return false
}

; Commands for PencilDeck go into a small file it checks 20 times a second.
SendCmd(c) {
    try FileAppend(c "`n", CMD_FILE, "UTF-8-RAW")
}

LinkAlive() => (linkTick && A_TickCount - linkTick < 3000) ? 1 : 0

; PencilDeck sends "key=value;key=value" with Blender's state.
OnCopyData(wParam, lParam, msg, hwnd) {
    global BS_raw, linkTick
    if (NumGet(lParam, 0, "UPtr") != 0x544B)
        return
    s := StrGet(NumGet(lParam, 2 * A_PtrSize, "Ptr"), NumGet(lParam, A_PtrSize, "UInt") // 2, "UTF-16")
    wasDead := !LinkAlive()
    linkTick := A_TickCount
    if (s != BS_raw) {
        BS_raw := s
        BS.Clear()
        for part in StrSplit(s, ";") {
            kv := StrSplit(part, "=", , 2)
            if (kv.Length = 2)
                BS[kv[1]] := kv[2]
        }
        SetTimer(RenderAll, -10)
    } else if wasDead {
        SetTimer(RenderAll, -10)
    }
    return true
}

RenderAll() {
    if (shown = "panel")
        Render()
    if sideShown
        RenderSide()
}

StartRepeat(id) {
    global repId := id
    SetTimer(RepeatTick, -380)
}

RepeatTick() {
    if (repId = "" || pressedId != repId)
        return
    DoAction(Btn[repId])
    SetTimer(RepeatTick, -70)
}

StopRepeat() {
    global repId := ""
    SetTimer(RepeatTick, 0)
}

; ============================== Touch and mouse ==============================

OnDown(wParam, lParam, msg, hwnd) {
    global pressedId, scrubbing, scrubX, page
    if (hwnd = tabGui.Hwnd) {
        SetCollapsed(false)
        return 0
    }
    if (hwnd = sideGui.Hwnd) {
        SideDown(lParam << 48 >> 48, lParam << 32 >> 48, hwnd)
        return 0
    }
    if (hwnd != panel.Hwnd)
        return
    x := lParam << 48 >> 48
    y := lParam << 32 >> 48
    h := HitAt(x, y)
    if !IsObject(h) {
        if (y < hdrBottom)
            PostMessage(0xA1, 2, 0, , "ahk_id " hwnd)   ; drag the panel by its title
        return 0
    }
    if (h.kind = "hdr") {
        if (h.id = "save") {
            SendToBlender("^s")
        } else if (h.id = "gear") {
            page := (page = "settings") ? "keys" : "settings"
            Render()
        } else if (h.id = "min") {
            SetCollapsed(true)
        }
        return 0
    }
    if (h.kind = "set") {
        SettingTap(h, x)
        return 0
    }
    b := Btn[h.id]
    pressedId := h.id
    DllCall("SetCapture", "Ptr", hwnd)
    if (b.action = "scrub") {
        scrubbing := true
        scrubX := x
        Render()
        return 0
    }
    Render()
    if b.rep {
        ; Undo, Redo, Frame, Key, Size, Back: act at once and repeat while held
        DoAction(b)
        StartRepeat(h.id)
    }
    return 0
}

; Other buttons act when the finger lifts (slide off the button to cancel).
OnUp(wParam, lParam, msg, hwnd) {
    if (hwnd = sideGui.Hwnd) {
        SideUp()
        return
    }
    if (hwnd != panel.Hwnd)
        return
    id := pressedId
    act := false
    if (id != "" && !scrubbing && !Btn[id].rep) {
        h := HitAt(lParam << 48 >> 48, lParam << 32 >> 48)
        act := IsObject(h) && h.kind = "btn" && h.id = id
    }
    EndPress()
    if act {
        RestorePointer(Btn[id].action = "send:{Enter}")
        DoAction(Btn[id])
    }
}

OnLost(wParam, lParam, msg, hwnd) {
    if (hwnd = panel.Hwnd)
        EndPress()
    else if (hwnd = sideGui.Hwnd)
        SideUp()
}

EndPress() {
    global pressedId, scrubbing
    StopRepeat()
    if (pressedId = "" && !scrubbing)
        return
    pressedId := ""
    scrubbing := false
    DllCall("ReleaseCapture")
    Render()
}

OnMove(wParam, lParam, msg, hwnd) {
    global scrubX
    if (hwnd = sideGui.Hwnd) {
        if (slideKey != "")
            SlideTo(lParam << 32 >> 48)
        return
    }
    if (!scrubbing || hwnd != panel.Hwnd)
        return
    x := lParam << 48 >> 48
    stepPx := Max(6, Round(14 * Scale()))
    while (x - scrubX >= stepPx) {
        SendToBlender("{Right}")
        scrubX += stepPx
    }
    while (scrubX - x >= stepPx) {
        SendToBlender("{Left}")
        scrubX -= stepPx
    }
}

HitAt(x, y) {
    for h in hits {
        if (x >= h.x && x < h.x + h.w && y >= h.y && y < h.y + h.h)
            return h
    }
    return ""
}

SettingTap(h, x) {
    global page
    if (h.type = "sw") {
        Cfg[h.key] := Cfg[h.key] ? 0 : 1
    } else if (h.type = "seg") {
        i := Floor((x - h.sx) / h.sw) + 1
        Cfg[h.key] := h.opts[Max(1, Min(h.opts.Length, i))]
    } else if (h.type = "done") {
        page := "keys"
    }
    for k, v in Cfg
        IniWrite(v, INI, "settings", k)
    Refresh(true)
}

; ============================== Show and hide ==============================

SetCollapsed(on) {
    global collapsed := on
    if on
        ReleaseAll()
    IniWrite(on ? 1 : 0, INI, "panel", "collapsed")
    Refresh(true)
}

OpenSettings() {
    global page := "settings", wanted := true, collapsed := false
    Refresh(true)
}

ToggleWanted() {
    global wanted
    wanted := !wanted
    if !wanted
        ReleaseAll()
    Refresh(true)
}

; Runs 4 times a second: shows the panel (or the tab) only while Blender is in front.
Refresh(force := false) {
    global shown, sideShown
    want := ""
    if (wanted && (!Cfg["autoHide"] || WinActive(BLENDER) || OwnActive()))
        want := collapsed ? "tab" : "panel"
    wantSide := (want = "panel" && Cfg["sliders"]) ? 1 : 0
    if (wantSide != sideShown || (force && wantSide)) {
        if wantSide {
            pos := SidePos()
            sideGui.Show(Format("NA x{} y{}", pos.x, pos.y))
            sideShown := 1
            RenderSide()
        } else {
            sideGui.Hide()
            sideShown := 0
        }
    }
    if (want = shown && !force) {
        if (want = "panel" && LinkAlive() != linkShown)
            Render()   ; the link dot changed colour
        return
    }
    if (want != "panel")
        panel.Hide()
    if (want != "tab")
        tabGui.Hide()
    if (want = "") {
        ReleaseAll()
    } else if (want = "panel") {
        panel.Show(Format("NA x{} y{}", px, py))
        Render()
    } else {
        tabGui.Show(Format("NA x{} y{}", px, py))
        RenderTab()
    }
    shown := want
}

OwnActive() => WinActive("ahk_id " panel.Hwnd) || WinActive("ahk_id " tabGui.Hwnd) || WinActive("ahk_id " sideGui.Hwnd)

OnMoved(wParam, lParam, msg, hwnd) {
    global px, py, sideX, sideY
    if (hwnd = sideGui.Hwnd) {
        WinGetPos(&x, &y, , , "ahk_id " hwnd)
        sideX := x, sideY := y
        IniWrite(x, INI, "sliders", "x")
        IniWrite(y, INI, "sliders", "y")
        return
    }
    if (hwnd != panel.Hwnd)
        return
    WinGetPos(&x, &y, , , "ahk_id " hwnd)
    px := x, py := y
    IniWrite(px, INI, "panel", "x")
    IniWrite(py, INI, "panel", "y")
}

DefaultPos() {
    global px, py
    MonitorGetWorkArea(MonitorGetPrimary(), &l, &t, &r, &b)
    px := r - Round(270 * Scale())
    py := t + Round(60 * Scale())
}

ResetPos() {
    DefaultPos()
    IniWrite(px, INI, "panel", "x")
    IniWrite(py, INI, "panel", "y")
    Refresh(true)
}

OnScreen(x, y) {
    loop MonitorGetCount() {
        MonitorGet(A_Index, &l, &t, &r, &b)
        if (x >= l - 20 && x <= r - 60 && y >= t - 20 && y <= b - 60)
            return true
    }
    return false
}

WorkAreaAt(x, y, &l, &t, &r, &b) {
    loop MonitorGetCount() {
        MonitorGetWorkArea(A_Index, &l, &t, &r, &b)
        if (x >= l && x < r && y >= t && y < b)
            return
    }
    MonitorGetWorkArea(MonitorGetPrimary(), &l, &t, &r, &b)
}

; PencilDeck Float replaces Blender Touch Keys. The first time it starts, it takes over the old
; panel's settings and its "Start with Windows" shortcut, and closes the old panel if it is running.
MoveFromTouchKeys() {
    try DirCreate(APP_DIR)
    old := A_ScriptDir "\Blender Touch Keys.ini"
    if (!FileExist(INI) && FileExist(old))
        try FileCopy(old, INI)
    oldLnk := A_Startup "\Blender Touch Keys.lnk"
    if FileExist(oldLnk) {
        try FileDelete(oldLnk)
        if !FileExist(LNK)
            try FileCreateShortcut(A_ScriptFullPath, LNK, A_ScriptDir)
    }
    hidden := A_DetectHiddenWindows
    DetectHiddenWindows(true)
    for hwnd in WinGetList("ahk_class AutoHotkey") {
        if InStr(WinGetTitle(hwnd), "\Blender Touch Keys.ahk")
            try PostMessage(0x0111, 65307, 0, , hwnd)   ; AutoHotkey's own "Exit" command
    }
    DetectHiddenWindows(hidden)
}

ToggleStartup(name, *) {
    if FileExist(LNK) {
        FileDelete(LNK)
        A_TrayMenu.Uncheck(name)
    } else {
        FileCreateShortcut(A_ScriptFullPath, LNK, A_ScriptDir)
        A_TrayMenu.Check(name)
    }
}

; Turns off Windows' press-and-hold and flick delays, so pen and finger taps fire at once.
NoTouchDelay(hwnd) => DllCall("SetProp", "Ptr", hwnd, "Str", "MicrosoftTabletPenServiceProperty", "Ptr", 0x10019)

Cleanup(*) {
    ReleaseAll()
    for k, f in FontCache
        DllCall("gdiplus\GdipDeleteFont", "Ptr", f)
    DllCall("gdiplus\GdipDeleteStringFormat", "Ptr", FMT_C)
    DllCall("gdiplus\GdipDeleteStringFormat", "Ptr", FMT_L)
    DllCall("gdiplus\GdiplusShutdown", "Ptr", gdipToken)
}

; ============================== Look ==============================

Scale() => A_ScreenDPI / 96 * ((Cfg["size"] = "S") ? 0.85 : (Cfg["size"] = "L") ? 1.2 : 1.0)

GlassMul() => (Cfg["glass"] = "Less") ? 1.25 : (Cfg["glass"] = "More") ? 0.65 : 1.0

Glass(c) {
    a := Min(255, Round(((c >> 24) & 0xFF) * GlassMul()))
    return (a << 24) | (c & 0xFFFFFF)
}

Theme() {
    if (Cfg["theme"] = "Dark")
        return {top: 0xC8262629, bot: 0xBC18181B, edge: 0x40FFFFFF, hi: 0x1EFFFFFF
              , btn: 0x22FFFFFF, btnEdge: 0x1CFFFFFF, press: 0x40FFFFFF, off: 0x30FFFFFF
              , ink: 0xFFF5F5F7, sub: 0xFFA1A1A6
              , green: 0x7030D158, greenInk: 0xFFFFFFFF, red: 0x70FF453A, redInk: 0xFFFFFFFF
              , track: 0x1CFFFFFF}
    return {top: 0xC4FFFFFF, bot: 0xB0EEF1F6, edge: 0x2A000000, hi: 0xD9FFFFFF
          , btn: 0x99FFFFFF, btnEdge: 0x16000000, press: 0x22000000, off: 0x26000000
          , ink: 0xFF1D1D1F, sub: 0xFF6E6E73
          , green: 0x5934C759, greenInk: 0xFF0A5A21, red: 0x4FFF3B30, redInk: 0xFF9C1C14
          , track: 0x73FFFFFF}
}

Render() {
    global hits, hdrBottom, linkShown
    s := Scale(), t := Theme()
    m := Round(12 * s), pad := Round(10 * s), gap := Round(6 * s)
    bw := Round(50 * s), bh := Round((Cfg["iconsOnly"] ? 42 : 52) * s)
    hdr := Round(38 * s), cap := Round(20 * s), scrubH := Round(30 * s), rowH := Round(34 * s)
    pw := pad * 2 + bw * 4 + gap * 3
    WorkAreaAt(px + 40, py + 40, &wl, &wt, &wr, &wb)
    if (page = "settings") {
        ; shrink the rows if the Customize page would not fit on the screen
        rowH := Min(rowH, Floor((wb - wt - 2 * m - hdr - pad - Round(8 * s)) / SET_ROWS.Length))
        ph := hdr + SET_ROWS.Length * rowH + Round(8 * s) + pad
    } else {
        loop 2 {
            ph := hdr, nrows := 0
            for sec in SECTIONS {
                if !Cfg[sec.id]
                    continue
                ph += cap
                for row in sec.rows
                    ph += (InStr(row[1], "scrub") ? scrubH : bh) + gap, nrows += 1
            }
            ph += pad - gap
            if (ph < hdr + pad)
                ph := hdr + Round(44 * s)
            avail := wb - wt - 2 * m
            if (A_Index = 2 || ph <= avail || nrows = 0)
                break
            ; too tall for the screen: make the rows a little shorter so everything fits
            fixed := hdr + pad + (nrows - 1) * gap
            f := Max(0.5, (avail - fixed) / (ph - fixed))
            cap := Floor(cap * f), bh := Floor(bh * f), scrubH := Floor(scrubH * f)
        }
    }
    winW := pw + 2 * m, winH := ph + 2 * m
    sf := Surface(winW, winH)
    g := sf.g
    hits := []
    x0 := m, y0 := m, r := Round(18 * s)

    ; glass panel
    if !Cfg["blur"]
        Shadow(g, x0, y0, pw, ph, r, s)
    GradRound(g, Glass(t.top), Glass(t.bot), x0, y0, pw, ph, r)
    StrokeRound(g, t.hi, 1, x0 + 1.5, y0 + 1.5, pw - 3, ph - 3, r - 1)
    StrokeRound(g, t.edge, 1, x0 + 0.5, y0 + 0.5, pw - 1, ph - 1, r)

    ; title bar
    hdrBottom := y0 + hdr
    title := (page = "settings") ? "Customize" : "PencilDeck"
    Text(g, title, GetFont("Segoe UI Semibold", 13.5 * s), t.ink, x0 + pad + 2 * s, y0, pw, hdr, FMT_L)
    if (page != "settings") {
        ; green: PencilDeck in Blender is answering, red: it is not
        linkShown := LinkAlive()
        tw := MeasureW(g, title, GetFont("Segoe UI Semibold", 13.5 * s))
        Ellipse(g, linkShown ? 0xFF30D158 : 0xFFFF453A, x0 + pad + 2 * s + tw + 6 * s, y0 + hdr / 2 - 3 * s, 6 * s, 6 * s)
    }
    ib := Round(30 * s), ih := Round(28 * s), iy := y0 + Round(5 * s), xr := x0 + pw - Round(6 * s)
    HeaderIcon(g, t, s, "min", Chr(0xE921), xr - ib, iy, ib, ih, false)
    HeaderIcon(g, t, s, "gear", Chr(0xE713), xr - 2 * ib, iy, ib, ih, page = "settings")
    if (page != "settings")
        HeaderIcon(g, t, s, "save", Chr(0xE74E), xr - 3 * ib, iy, ib, ih, false)

    y := y0 + hdr
    if (page = "settings") {
        DrawSettings(g, t, s, x0 + pad, y, pw - 2 * pad, rowH)
    } else {
        anyOn := false
        for sec in SECTIONS {
            if !Cfg[sec.id]
                continue
            anyOn := true
            Text(g, sec.title, GetFont("Segoe UI Semibold", 11 * s), t.sub, x0 + pad + 2 * s, y, pw, cap, FMT_L)
            y += cap
            for row in sec.rows {
                rh := InStr(row[1], "scrub") ? scrubH : bh
                x := x0 + pad
                for cell in row {
                    parts := StrSplit(cell, ":")
                    id := parts[1]
                    span := (parts.Length > 1) ? Integer(parts[2]) : 1
                    w := span * bw + (span - 1) * gap
                    DrawBtn(g, t, s, id, x, y, w, rh)
                    hits.Push({kind: "btn", id: id, x: x, y: y, w: w, h: rh})
                    x += w + gap
                }
                y += rh + gap
            }
        }
        if !anyOn
            Text(g, "Tap the gear to turn sections on", GetFont("Segoe UI", 11 * s), t.sub, x0, y, pw, Round(40 * s), FMT_C)
    }

    wx := Max(wl, Min(px, wr - winW)), wy := Max(wt, Min(py, wb - winH))
    UpdateLayered(panel.Hwnd, sf.hdc, wx, wy, winW, winH)
    Blur(panel.Hwnd, Cfg["blur"], x0, y0, pw, ph, r)
    FreeSurface(sf)
}

RenderTab() {
    s := Scale(), t := Theme()
    m := Round(8 * s), pw := Round(96 * s), ph := Round(40 * s), r := Round(20 * s)
    winW := pw + 2 * m, winH := ph + 2 * m
    sf := Surface(winW, winH)
    g := sf.g
    Shadow(g, m, m, pw, ph, r, s)
    GradRound(g, Glass(t.top), Glass(t.bot), m, m, pw, ph, r)
    StrokeRound(g, t.hi, 1, m + 1.5, m + 1.5, pw - 3, ph - 3, r - 1)
    StrokeRound(g, t.edge, 1, m + 0.5, m + 0.5, pw - 1, ph - 1, r)
    Text(g, Chr(0xE765), GetFont(ICON_FONT, 16 * s), t.ink, m + Round(10 * s), m, Round(26 * s), ph, FMT_C)
    Text(g, "Deck", GetFont("Segoe UI Semibold", 13 * s), t.ink, m + Round(40 * s), m, pw, ph, FMT_L)
    WorkAreaAt(px + 20, py + 20, &wl, &wt, &wr, &wb)
    UpdateLayered(tabGui.Hwnd, sf.hdc, Max(wl, Min(px, wr - winW)), Max(wt, Min(py, wb - winH)), winW, winH)
    FreeSurface(sf)
}

; ============================== Side sliders ==============================
; Procreate-style: brush size on top, opacity below. Drag the small bar at the top
; (or any empty part) to move them. They follow the tool you are using in Blender.

SideDims() {
    s := Scale()
    d := {s: s, m: Round(10 * s), pw: Round(54 * s), pad: Round(8 * s), grip: Round(18 * s), icon: Round(22 * s)
        , track: Round(150 * s), tw: Round(30 * s), label: Round(20 * s), gap: Round(10 * s)}
    d.ph := d.pad + d.grip + 2 * (d.icon + d.track + d.label) + d.gap + d.pad
    d.winW := d.pw + 2 * d.m, d.winH := d.ph + 2 * d.m
    return d
}

SidePos() {
    d := SideDims()
    if (IsInteger(sideX) && IsInteger(sideY) && OnScreen(Integer(sideX) + 20, Integer(sideY) + 20)) {
        WorkAreaAt(Integer(sideX) + 20, Integer(sideY) + 20, &l, &t, &r, &b)
        return {x: Max(l, Min(Integer(sideX), r - d.winW)), y: Max(t, Min(Integer(sideY), b - d.winH))}
    }
    WorkAreaAt(px + 40, py + 40, &l, &t, &r, &b)
    return {x: l + Round(6 * d.s), y: t + Max(0, (b - t - d.winH) // 2)}
}

SizeFromT(t) => Round(1 + 199 * t * t)          ; finer steps for small brushes
TFromSize(size) => Sqrt(Max(0, Min(1, (size - 1) / 199)))

SlideShown(key) {
    if (slideKey = key || A_TickCount < slideLocal[key])
        return slideVal[key]
    if (key = "size" && BS.Has("size"))
        return TFromSize(BS["size"] + 0)
    if (key = "str" && BS.Has("str"))
        return Max(0, Min(1, BS["str"] + 0))
    return slideVal[key]
}

SlideText(key) {
    v := SlideShown(key)
    if (key = "size")
        return String((slideKey = key || A_TickCount < slideLocal[key] || !BS.Has("size")) ? SizeFromT(v) : BS["size"])
    return Round(v * 100) "%"
}

RenderSide() {
    global sideHits
    d := SideDims(), s := d.s, t := Theme()
    sf := Surface(d.winW, d.winH)
    g := sf.g
    sideHits := []
    x0 := d.m, y0 := d.m, r := Round(16 * s)
    if !Cfg["blur"]
        Shadow(g, x0, y0, d.pw, d.ph, r, s)
    GradRound(g, Glass(t.top), Glass(t.bot), x0, y0, d.pw, d.ph, r)
    StrokeRound(g, t.hi, 1, x0 + 1.5, y0 + 1.5, d.pw - 3, d.ph - 3, r - 1)
    StrokeRound(g, t.edge, 1, x0 + 0.5, y0 + 0.5, d.pw - 1, d.ph - 1, r)
    FillRound(g, t.off, x0 + d.pw / 2 - 10 * s, y0 + d.pad + d.grip / 2 - 2 * s, 20 * s, 4 * s, 2 * s)
    y := y0 + d.pad + d.grip
    cx := x0 + d.pw / 2
    for key in ["size", "str"] {
        iy := y + d.icon / 2 - 6 * s
        if (key = "size") {
            Ellipse(g, t.ink, cx - 6 * s, iy, 12 * s, 12 * s)
        } else {
            StrokeEllipse(g, t.ink, 1.6 * s, cx - 6 * s, iy, 12 * s, 12 * s)
            Pie(g, t.ink, cx - 6 * s, iy, 12 * s, 12 * s, 90, 180)
        }
        y += d.icon
        tx := x0 + (d.pw - d.tw) / 2
        FillRound(g, Glass(t.btn), tx, y, d.tw, d.track, d.tw / 2)
        StrokeRound(g, t.btnEdge, 1, tx + 0.5, y + 0.5, d.tw - 1, d.track - 1, d.tw / 2)
        v := SlideShown(key)
        fh := Max(d.tw, d.track * v)
        FillRound(g, (slideKey = key) ? ACCENT : 0xB30A84FF, tx, y + d.track - fh, d.tw, fh, d.tw / 2)
        ky := Max(y + 3 * s, Min(y + d.track - 7 * s, y + d.track - d.track * v - 2 * s))
        FillRound(g, 0xFFFFFFFF, tx + 5 * s, ky, d.tw - 10 * s, 4 * s, 2 * s)
        sideHits.Push({kind: "slider", key: key, x: x0, y: y - 8 * s, w: d.pw, h: d.track + 16 * s, ty: y, th: d.track})
        y += d.track
        Text(g, SlideText(key), GetFont("Segoe UI Semibold", 10.5 * s), t.ink, x0, y, d.pw, d.label, FMT_C)
        y += d.label + d.gap
    }
    pos := SidePos()
    UpdateLayered(sideGui.Hwnd, sf.hdc, pos.x, pos.y, d.winW, d.winH)
    Blur(sideGui.Hwnd, Cfg["blur"], x0, y0, d.pw, d.ph, r)
    FreeSurface(sf)
}

SideDown(x, y, hwnd) {
    global slideKey
    for h in sideHits {
        if (x >= h.x && x < h.x + h.w && y >= h.y && y < h.y + h.h) {
            slideKey := h.key
            DllCall("SetCapture", "Ptr", hwnd)
            SlideTo(y)
            return
        }
    }
    PostMessage(0xA1, 2, 0, , "ahk_id " hwnd)   ; not on a slider: move the sliders
}

SlideTo(y) {
    for h in sideHits {
        if (h.kind = "slider" && h.key = slideKey) {
            slideVal[slideKey] := Max(0, Min(1, (h.ty + h.th - y) / h.th))
            RenderSide()
            if (A_TickCount - slideSent >= 60)
                SendSlider()
            else
                SetTimer(SendSlider, -60)
            return
        }
    }
}

SendSlider(key := "") {
    global slideSent
    k := (key != "") ? key : slideKey
    if (k = "")
        return
    v := slideVal[k]
    SendCmd((k = "size") ? "size=" SizeFromT(v) : "str=" Format("{:.2f}", v))
    slideSent := A_TickCount
}

SideUp() {
    global slideKey
    if (slideKey = "")
        return
    k := slideKey
    SetTimer(SendSlider, 0)
    SendSlider(k)
    slideLocal[k] := A_TickCount + 900   ; keep showing this value until Blender confirms it
    slideKey := ""
    DllCall("ReleaseCapture")
    RenderSide()
}

HeaderIcon(g, t, s, id, glyph, x, y, w, h, on) {
    if on
        FillRound(g, ACCENT, x + 2 * s, y, w - 4 * s, h, Round(h / 2))
    Text(g, glyph, GetFont(ICON_FONT, 14 * s), on ? 0xFFFFFFFF : t.ink, x, y, w, h, FMT_C)
    hits.Push({kind: "hdr", id: id, x: x, y: y, w: w, h: h})
}

DrawBtn(g, t, s, id, x, y, w, h) {
    b := Btn[id]
    if (b.style = "scrub") {
        FillRound(g, scrubbing ? 0x590A84FF : Glass(t.track), x, y, w, h, Round(h / 2))
        StrokeRound(g, t.btnEdge, 1, x + 0.5, y + 0.5, w - 1, h - 1, Round(h / 2))
        Text(g, Chr(0xE76B), GetFont(ICON_FONT, 11 * s), t.sub, x + 4 * s, y, 22 * s, h, FMT_C)
        Text(g, Chr(0xE76C), GetFont(ICON_FONT, 11 * s), t.sub, x + w - 26 * s, y, 22 * s, h, FMT_C)
        Text(g, b.label, GetFont("Segoe UI", 11 * s), t.sub, x, y, w, h, FMT_C)
        return
    }
    radius := Round(11 * s)
    active := IsActive(b)
    fill := Glass(t.btn), ink := t.ink, labelInk := t.sub
    if (b.style = "accent" || active)
        fill := ACCENT, ink := 0xFFFFFFFF, labelInk := 0xE6FFFFFF
    else if (b.style = "green")
        fill := Glass(t.green), ink := t.greenInk, labelInk := t.greenInk
    else if (b.style = "red")
        fill := Glass(t.red), ink := t.redInk, labelInk := t.redInk
    FillRound(g, fill, x, y, w, h, radius)
    if !(b.style = "accent" || active)
        StrokeRound(g, t.btnEdge, 1, x + 0.5, y + 0.5, w - 1, h - 1, radius)
    if (pressedId = id)
        FillRound(g, t.press, x, y, w, h, radius)
    showLabel := !Cfg["iconsOnly"] && b.label != ""
    iconPx := (Cfg["iconsOnly"] ? 19 : 17) * s
    if (showLabel && w > Round(60 * s)) {
        ; wide button: icon and words on one line
        font := GetFont("Segoe UI Semibold", 12.5 * s)
        tw := MeasureW(g, b.label, font)
        total := iconPx + 7 * s + tw
        ix := x + (w - total) / 2
        DrawIcon(g, b.icon, ink, ix + iconPx / 2, y + h / 2, iconPx, s)
        Text(g, b.label, font, ink, ix + iconPx + 7 * s, y, tw + 6, h, FMT_L)
    } else if showLabel {
        DrawIcon(g, b.icon, ink, x + w / 2, y + h * 0.40, iconPx, s)
        Text(g, b.label, GetFont("Segoe UI", 10.5 * s), labelInk, x, y + h * 0.66, w, h * 0.30, FMT_C)
    } else {
        DrawIcon(g, b.icon, ink, x + w / 2, y + h / 2, iconPx, s)
    }
    if (b.HasOwnProp("armed") && A_TickCount < b.armed)
        DrawBadge(g, s, "tap again", x + w, y)
    if (b.HasOwnProp("badge") && BS.Has(b.badge)) {
        v := BS[b.badge]
        if (b.badge = "rot")
            v := (v = "0") ? "" : v Chr(0xB0)
        if (v != "")
            DrawBadge(g, s, v, x + w, y)
    }
}

; (the badge text is called "label": a variable named "text" would hide the Text() function,
; because AutoHotkey names ignore upper and lower case)
DrawBadge(g, s, label, right, top) {
    f := GetFont("Segoe UI Semibold", 9 * s)
    w := Max(14 * s, MeasureW(g, label, f) + 8 * s), h := 14 * s
    FillRound(g, ACCENT, right - w - 3 * s, top + 3 * s, w, h, h / 2)
    Text(g, label, f, 0xFFFFFFFF, right - w - 3 * s, top + 3 * s, w, h, FMT_C)
}

DrawIcon(g, icon, ink, cx, cy, size, s) {
    kind := SubStr(icon, 1, 2), val := SubStr(icon, 3)
    if (kind = "g:") {
        Text(g, val, GetFont(ICON_FONT, size), ink, cx - size, cy - size, size * 2, size * 2, FMT_C)
    } else if (kind = "t:") {
        Text(g, val, GetFont("Segoe UI Semibold", size * 0.9), ink, cx - size * 2, cy - size, size * 4, size * 2, FMT_C)
    } else if (val = "dot") {
        Ellipse(g, ink, cx - 3 * s, cy - 3 * s, 6 * s, 6 * s)
    } else if (val = "bigdot") {
        Ellipse(g, ink, cx - 7.5 * s, cy - 7.5 * s, 15 * s, 15 * s)
    } else if (val = "keyprev" || val = "keynext") {
        dir := (val = "keynext") ? 1 : -1
        Diamond(g, ink, cx - dir * 4 * s, cy, 5.5 * s)
        chevron := Chr((dir > 0) ? 0xE76C : 0xE76B)
        Text(g, chevron, GetFont(ICON_FONT, size * 0.62), ink, cx + dir * 8 * s - size, cy - size, size * 2, size * 2, FMT_C)
    } else if (val = "polyline") {
        pts := [cx - 8 * s, cy + 5 * s, cx - 2.5 * s, cy - 5 * s, cx + 2.5 * s, cy + 3 * s, cx + 8 * s, cy - 5 * s]
        Lines(g, ink, 1.8 * s, pts)
        loop 4
            Ellipse(g, ink, pts[2 * A_Index - 1] - 2 * s, pts[2 * A_Index] - 2 * s, 4 * s, 4 * s)
    } else if (val = "eyedrop") {
        Lines(g, ink, 2.2 * s, [cx - 7 * s, cy + 7 * s, cx + 2 * s, cy - 2 * s])
        Lines(g, ink, 2.6 * s, [cx - 0.5 * s, cy - 4.5 * s, cx + 4.5 * s, cy + 0.5 * s])
        Ellipse(g, ink, cx + 1.5 * s, cy - 8.5 * s, 7 * s, 7 * s)
    } else if (val = "studio") {
        k := 8 * s, l := 4.5 * s
        Lines(g, ink, 2 * s, [cx - k, cy - k + l, cx - k, cy - k, cx - k + l, cy - k])
        Lines(g, ink, 2 * s, [cx + k - l, cy - k, cx + k, cy - k, cx + k, cy - k + l])
        Lines(g, ink, 2 * s, [cx - k, cy + k - l, cx - k, cy + k, cx - k + l, cy + k])
        Lines(g, ink, 2 * s, [cx + k - l, cy + k, cx + k, cy + k, cx + k, cy + k - l])
    } else if (val = "flip") {
        loop 3
            Lines(g, ink, 1.4 * s, [cx, cy - 9 * s + (A_Index - 1) * 6.5 * s, cx, cy - 6.5 * s + (A_Index - 1) * 6.5 * s])
        Poly(g, ink, [cx - 2.5 * s, cy - 6 * s, cx - 2.5 * s, cy + 6 * s, cx - 9 * s, cy + 6 * s])
        Lines(g, ink, 1.5 * s, [cx + 2.5 * s, cy - 6 * s, cx + 2.5 * s, cy + 6 * s, cx + 9 * s, cy + 6 * s, cx + 2.5 * s, cy - 6 * s])
    } else if (val = "rotl" || val = "rotr") {
        RotIcon(g, ink, cx, cy, s, val = "rotr")
    } else if (val = "onion-" || val = "onion+") {
        Text(g, Chr(0xE81E), GetFont(ICON_FONT, size * 0.85), ink, cx - 2.5 * s - size, cy - 1.5 * s - size, size * 2, size * 2, FMT_C)
        Text(g, (val = "onion+") ? "+" : Chr(0x2212), GetFont("Segoe UI Semibold", size * 0.8), ink, cx + 2 * s, cy - 1 * s, size, size, FMT_C)
    } else if (val = "rec") {
        Ellipse(g, ink, cx - 5.5 * s, cy - 5.5 * s, 11 * s, 11 * s)
    } else if (val = "behind") {
        FillRound(g, ink, cx - 8 * s, cy - 8 * s, 10 * s, 10 * s, 2 * s)
        StrokeRound(g, ink, 1.6 * s, cx - 2 * s, cy - 2 * s, 10 * s, 10 * s, 2 * s)
    } else if (val = "join") {
        Lines(g, ink, 1.8 * s, [cx - 8 * s, cy - 6 * s, cx - 1 * s, cy, cx + 8 * s, cy])
        Lines(g, ink, 1.8 * s, [cx - 8 * s, cy + 6 * s, cx - 1 * s, cy])
        Ellipse(g, ink, cx - 3 * s, cy - 2 * s, 4 * s, 4 * s)
    } else if (val = "multi") {
        loop 3 {
            o := (A_Index - 2) * 3.2 * s
            StrokeRound(g, ink, 1.5 * s, cx - 5.5 * s + o, cy - 5.5 * s - o, 11 * s, 11 * s, 2 * s)
        }
    } else if (val = "steady") {
        pts := []
        loop 9 {
            xx := -8 + (A_Index - 1) * 2
            pts.Push(cx + xx * s, cy + 3.2 * s * Sin(xx * 0.45))
        }
        Lines(g, ink, 1.9 * s, pts)
    } else if (val = "gaps") {
        Arc(g, ink, 1.9 * s, cx - 7 * s, cy - 7 * s, 14 * s, 14 * s, 35, 290)
        Ellipse(g, ink, cx - 2 * s, cy - 2 * s, 4 * s, 4 * s)
    } else if (val = "interp") {
        Diamond(g, ink, cx - 7.5 * s, cy, 4 * s)
        Diamond(g, ink, cx + 7.5 * s, cy, 4 * s)
        for dx in [-2.8, 0, 2.8]
            Ellipse(g, ink, cx + dx * s - 1 * s, cy - 1 * s, 2 * s, 2 * s)
    }
}

; Curved arrow: clockwise (cw = true) or anticlockwise.
RotIcon(g, ink, cx, cy, s, cw) {
    r := 6.5 * s, ccy := cy + 0.5 * s
    start := cw ? 150 : 30, sweep := cw ? 270 : -270
    Arc(g, ink, 1.9 * s, cx - r, ccy - r, 2 * r, 2 * r, start, sweep)
    e := (start + sweep) * 3.14159265 / 180
    ex := cx + r * Cos(e), ey := ccy + r * Sin(e)
    d := cw ? 1 : -1
    tx := -Sin(e) * d, ty := Cos(e) * d
    a := 3.6 * s, nx := -ty, ny := tx
    Poly(g, ink, [ex + tx * a, ey + ty * a, ex - tx * a * 0.4 + nx * a, ey - ty * a * 0.4 + ny * a
               , ex - tx * a * 0.4 - nx * a, ey - ty * a * 0.4 - ny * a])
}

Arc(g, argb, width, x, y, w, h, start, sweep) {
    pen := 0
    DllCall("gdiplus\GdipCreatePen1", "UInt", argb, "Float", width, "Int", 2, "Ptr*", &pen)
    DllCall("gdiplus\GdipSetPenStartCap", "Ptr", pen, "Int", 2)
    DllCall("gdiplus\GdipSetPenEndCap", "Ptr", pen, "Int", 2)
    DllCall("gdiplus\GdipDrawArc", "Ptr", g, "Ptr", pen, "Float", x, "Float", y, "Float", w, "Float", h, "Float", start, "Float", sweep)
    DllCall("gdiplus\GdipDeletePen", "Ptr", pen)
}

Poly(g, argb, coords) {
    n := coords.Length // 2
    buf := Buffer(8 * n)
    loop n
        NumPut("Float", coords[2 * A_Index - 1], "Float", coords[2 * A_Index], buf, 8 * (A_Index - 1))
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    DllCall("gdiplus\GdipFillPolygon", "Ptr", g, "Ptr", br, "Ptr", buf, "Int", n, "Int", 0)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}

StrokeEllipse(g, argb, width, x, y, w, h) {
    pen := 0
    DllCall("gdiplus\GdipCreatePen1", "UInt", argb, "Float", width, "Int", 2, "Ptr*", &pen)
    DllCall("gdiplus\GdipDrawEllipse", "Ptr", g, "Ptr", pen, "Float", x, "Float", y, "Float", w, "Float", h)
    DllCall("gdiplus\GdipDeletePen", "Ptr", pen)
}

Pie(g, argb, x, y, w, h, start, sweep) {
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    DllCall("gdiplus\GdipFillPie", "Ptr", g, "Ptr", br, "Float", x, "Float", y, "Float", w, "Float", h, "Float", start, "Float", sweep)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}

Lines(g, argb, width, coords) {
    n := coords.Length // 2
    buf := Buffer(8 * n)
    loop n
        NumPut("Float", coords[2 * A_Index - 1], "Float", coords[2 * A_Index], buf, 8 * (A_Index - 1))
    pen := 0
    DllCall("gdiplus\GdipCreatePen1", "UInt", argb, "Float", width, "Int", 2, "Ptr*", &pen)
    DllCall("gdiplus\GdipSetPenStartCap", "Ptr", pen, "Int", 2)
    DllCall("gdiplus\GdipSetPenEndCap", "Ptr", pen, "Int", 2)
    DllCall("gdiplus\GdipSetPenLineJoin", "Ptr", pen, "Int", 2)
    DllCall("gdiplus\GdipDrawLines", "Ptr", g, "Ptr", pen, "Ptr", buf, "Int", n)
    DllCall("gdiplus\GdipDeletePen", "Ptr", pen)
}

DrawSettings(g, t, s, x, y, w, rowH) {
    lblFont := GetFont("Segoe UI", 12.5 * s)
    for row in SET_ROWS {
        if (row.type = "done") {
            dh := Min(Round(34 * s), rowH), dy := y + Round(4 * s)
            FillRound(g, ACCENT, x, dy, w, dh, Round(10 * s))
            Text(g, row.label, GetFont("Segoe UI Semibold", 12.5 * s), 0xFFFFFFFF, x, dy, w, dh, FMT_C)
            hits.Push({kind: "set", type: "done", key: "", x: x, y: dy, w: w, h: dh})
            y += rowH
            continue
        }
        Text(g, row.label, lblFont, t.ink, x + 2 * s, y, w, rowH, FMT_L)
        if (row.type = "sw") {
            on := Cfg[row.key]
            sw := Round(38 * s), sh := Round(22 * s)
            sx := x + w - sw, sy := y + (rowH - sh) / 2
            FillRound(g, on ? ACCENT : t.off, sx, sy, sw, sh, sh / 2)
            kx := on ? sx + sw - sh + 2 * s : sx + 2 * s
            Ellipse(g, 0xFFFFFFFF, kx, sy + 2 * s, sh - 4 * s, sh - 4 * s)
            hits.Push({kind: "set", type: "sw", key: row.key, x: x, y: y, w: w, h: rowH})
        } else {
            n := row.opts.Length
            segW := Round(40 * s), segH := Round(24 * s)
            sx := x + w - segW * n, sy := y + (rowH - segH) / 2
            FillRound(g, t.off, sx, sy, segW * n, segH, Round(8 * s))
            for i, opt in row.opts {
                cx := sx + (i - 1) * segW
                sel := (Cfg[row.key] = opt)
                if sel
                    FillRound(g, ACCENT, cx + 2 * s, sy + 2 * s, segW - 4 * s, segH - 4 * s, Round(6 * s))
                Text(g, opt, GetFont("Segoe UI Semibold", 11 * s), sel ? 0xFFFFFFFF : t.ink, cx, sy, segW, segH, FMT_C)
            }
            hits.Push({kind: "set", type: "seg", key: row.key, opts: row.opts, sx: sx, sw: segW, x: sx, y: y, w: segW * n, h: rowH})
        }
        y += rowH
    }
}

; ============================== GDI+ drawing helpers ==============================

Surface(w, h) {
    hdc := DllCall("CreateCompatibleDC", "Ptr", 0, "Ptr")
    bi := Buffer(40, 0)
    NumPut("UInt", 40, "Int", w, "Int", -h, "UShort", 1, "UShort", 32, bi)
    bits := 0
    hbm := DllCall("CreateDIBSection", "Ptr", hdc, "Ptr", bi, "UInt", 0, "Ptr*", &bits, "Ptr", 0, "UInt", 0, "Ptr")
    obm := DllCall("SelectObject", "Ptr", hdc, "Ptr", hbm, "Ptr")
    g := 0
    DllCall("gdiplus\GdipCreateFromHDC", "Ptr", hdc, "Ptr*", &g)
    DllCall("gdiplus\GdipSetSmoothingMode", "Ptr", g, "Int", 4)
    DllCall("gdiplus\GdipSetTextRenderingHint", "Ptr", g, "Int", 4)
    DllCall("gdiplus\GdipGraphicsClear", "Ptr", g, "UInt", 0)
    return {hdc: hdc, hbm: hbm, obm: obm, g: g}
}

FreeSurface(sf) {
    DllCall("gdiplus\GdipDeleteGraphics", "Ptr", sf.g)
    DllCall("SelectObject", "Ptr", sf.hdc, "Ptr", sf.obm)
    DllCall("DeleteObject", "Ptr", sf.hbm)
    DllCall("DeleteDC", "Ptr", sf.hdc)
}

UpdateLayered(hwnd, hdc, x, y, w, h) {
    pt := Buffer(8), sz := Buffer(8), src := Buffer(8, 0)
    NumPut("Int", x, "Int", y, pt)
    NumPut("Int", w, "Int", h, sz)
    ; BLENDFUNCTION: AC_SRC_OVER, 0, 255, AC_SRC_ALPHA  /  ULW_ALPHA = 2
    DllCall("UpdateLayeredWindow", "Ptr", hwnd, "Ptr", 0, "Ptr", pt, "Ptr", sz, "Ptr", hdc, "Ptr", src, "UInt", 0, "UInt*", 0x01FF0000, "UInt", 2)
}

; Optional frosted blur of whatever is behind the panel (Windows 10/11).
Blur(hwnd, on, x, y, w, h, r) {
    static was := Map()
    if (!on && !(was.Has(hwnd) && was[hwnd]))
        return
    ap := Buffer(16, 0)
    NumPut("Int", on ? 3 : 0, ap)                       ; 3 = ACCENT_ENABLE_BLURBEHIND
    wd := Buffer(A_PtrSize * 3, 0)
    NumPut("Int", 19, wd, 0)                            ; WCA_ACCENT_POLICY
    NumPut("Ptr", ap.Ptr, wd, A_PtrSize)
    NumPut("UPtr", 16, wd, A_PtrSize * 2)
    DllCall("user32\SetWindowCompositionAttribute", "Ptr", hwnd, "Ptr", wd)
    if on {
        rgn := DllCall("CreateRoundRectRgn", "Int", x, "Int", y, "Int", x + w + 1, "Int", y + h + 1, "Int", r * 2, "Int", r * 2, "Ptr")
        DllCall("SetWindowRgn", "Ptr", hwnd, "Ptr", rgn, "Int", 1)
    } else {
        DllCall("SetWindowRgn", "Ptr", hwnd, "Ptr", 0, "Int", 1)
    }
    was[hwnd] := on
}

HasFont(name) {
    fam := 0
    DllCall("gdiplus\GdipCreateFontFamilyFromName", "WStr", name, "Ptr", 0, "Ptr*", &fam)
    if fam
        DllCall("gdiplus\GdipDeleteFontFamily", "Ptr", fam)
    return fam != 0
}

GetFont(name, px) {
    key := name "|" Round(px * 10)
    if FontCache.Has(key)
        return FontCache[key]
    fam := 0
    DllCall("gdiplus\GdipCreateFontFamilyFromName", "WStr", name, "Ptr", 0, "Ptr*", &fam)
    if !fam
        DllCall("gdiplus\GdipCreateFontFamilyFromName", "WStr", "Segoe UI", "Ptr", 0, "Ptr*", &fam)
    font := 0
    DllCall("gdiplus\GdipCreateFont", "Ptr", fam, "Float", px, "Int", 0, "Int", 2, "Ptr*", &font)
    FontCache[key] := font
    return font
}

Text(g, str, font, argb, x, y, w, h, fmt) {
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    rc := Buffer(16)
    NumPut("Float", x, "Float", y, "Float", w, "Float", h, rc)
    DllCall("gdiplus\GdipDrawString", "Ptr", g, "WStr", str, "Int", -1, "Ptr", font, "Ptr", rc, "Ptr", fmt, "Ptr", br)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}

MeasureW(g, str, font) {
    rc := Buffer(16, 0), out := Buffer(16, 0)
    NumPut("Float", 2000, "Float", 500, rc, 8)
    DllCall("gdiplus\GdipMeasureString", "Ptr", g, "WStr", str, "Int", -1, "Ptr", font, "Ptr", rc, "Ptr", FMT_L, "Ptr", out, "Ptr", 0, "Ptr", 0)
    return NumGet(out, 8, "Float")
}

NewPath() {
    p := 0
    DllCall("gdiplus\GdipCreatePath", "Int", 0, "Ptr*", &p)
    return p
}

AddRound(p, x, y, w, h, r) {
    r := Max(1, Min(r, w / 2, h / 2))
    d := r * 2
    DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x, "Float", y, "Float", d, "Float", d, "Float", 180, "Float", 90)
    DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x + w - d, "Float", y, "Float", d, "Float", d, "Float", 270, "Float", 90)
    DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x + w - d, "Float", y + h - d, "Float", d, "Float", d, "Float", 0, "Float", 90)
    DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x, "Float", y + h - d, "Float", d, "Float", d, "Float", 90, "Float", 90)
    DllCall("gdiplus\GdipClosePathFigure", "Ptr", p)
}

FillPath(g, argb, p) {
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    DllCall("gdiplus\GdipFillPath", "Ptr", g, "Ptr", br, "Ptr", p)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}

FillRound(g, argb, x, y, w, h, r) {
    p := NewPath()
    AddRound(p, x, y, w, h, r)
    FillPath(g, argb, p)
    DllCall("gdiplus\GdipDeletePath", "Ptr", p)
}

StrokeRound(g, argb, width, x, y, w, h, r) {
    p := NewPath()
    AddRound(p, x, y, w, h, r)
    pen := 0
    DllCall("gdiplus\GdipCreatePen1", "UInt", argb, "Float", width, "Int", 2, "Ptr*", &pen)
    DllCall("gdiplus\GdipDrawPath", "Ptr", g, "Ptr", pen, "Ptr", p)
    DllCall("gdiplus\GdipDeletePen", "Ptr", pen)
    DllCall("gdiplus\GdipDeletePath", "Ptr", p)
}

GradRound(g, c1, c2, x, y, w, h, r) {
    rc := Buffer(16)
    NumPut("Float", x, "Float", y - 1, "Float", w, "Float", h + 2, rc)
    br := 0
    DllCall("gdiplus\GdipCreateLineBrushFromRect", "Ptr", rc, "UInt", c1, "UInt", c2, "Int", 1, "Int", 0, "Ptr*", &br)
    p := NewPath()
    AddRound(p, x, y, w, h, r)
    DllCall("gdiplus\GdipFillPath", "Ptr", g, "Ptr", br, "Ptr", p)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
    DllCall("gdiplus\GdipDeletePath", "Ptr", p)
}

; Soft shadow around the panel only (never under the glass).
Shadow(g, x, y, w, h, r, s) {
    loop 6 {
        i := A_Index * s
        p := NewPath()
        AddRound(p, x - i, y - i + 2 * s, w + 2 * i, h + 2 * i, r + i)
        AddRound(p, x, y, w, h, r)
        FillPath(g, (14 - A_Index * 2) << 24, p)
        DllCall("gdiplus\GdipDeletePath", "Ptr", p)
    }
}

Ellipse(g, argb, x, y, w, h) {
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    DllCall("gdiplus\GdipFillEllipse", "Ptr", g, "Ptr", br, "Float", x, "Float", y, "Float", w, "Float", h)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}

Diamond(g, argb, cx, cy, r) {
    pts := Buffer(32)
    NumPut("Float", cx, "Float", cy - r, "Float", cx + r, "Float", cy, "Float", cx, "Float", cy + r, "Float", cx - r, "Float", cy, pts)
    br := 0
    DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
    DllCall("gdiplus\GdipFillPolygon", "Ptr", g, "Ptr", br, "Ptr", pts, "Int", 4, "Int", 0)
    DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
}
