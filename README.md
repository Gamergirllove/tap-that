# tap-that

Windows auto-tap overlay tool. Drag a 60%-transparent target box over any spot on screen, hit START, and it taps the exact center (marked by the precision crosshair dot) at your chosen rate.

## Features
- 🎯 Draggable transparent overlay with center precision dot = exact tap point
- ⚡ Adjustable taps per second (1–25)
- ⏱️ Auto-cycle: taps 5 seconds, rests 4 seconds, repeats
- 🖱️ Click-through overlay while tapping (taps pass through to the app underneath)
- ⌨️ Global stop hotkey: **Ctrl+9** (works even when the app isn't focused)
- 📌 Always on top
- 🚫 Zero dependencies — pure Python stdlib + Win32 ctypes

## Requirements
- Windows 10/11
- Python 3.11+

## Run
Double-click `Launch Auto Tapper.bat` or `auto_tapper.pyw`, or:

```
pythonw auto_tapper.pyw
```

## Usage
1. Drag the pink TAP ZONE box over your target — line up the center crosshair dot
2. Set taps per second
3. Hit **START**
4. Stop with **STOP**, **Esc**, or **Ctrl+9** from anywhere

## License
MIT
