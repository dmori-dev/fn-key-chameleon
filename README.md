<div align="center">
  <h1>🦎 FnKeyChameleon</h1>
  <p>A tiny Windows tray app that flips your <strong>Logitech MX Keys</strong>' hardware Fn-lock automatically when you focus Excel (or any app you list) — so <code>F2</code>, <code>F4</code>, <code>F9</code> work for shortcuts in Excel, and flip back to media/brightness keys everywhere else.</p>

  <p>
    <img src="https://img.shields.io/github/v/release/dmori-dev/fn-key-chameleon?display_name=tag&label=version" alt="Version" />
    <img src="https://img.shields.io/github/license/dmori-dev/fn-key-chameleon" alt="License" />
    <img src="https://img.shields.io/badge/platform-windows-0078d4" alt="Windows" />
    <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+" />
  </p>
</div>

---

## What it does

Excel wants `F2` to edit a cell, `F4` to anchor `$A$1`, `F9` to recalc. Everywhere else you want those top-row keys for volume, brightness, and media. Fn-lock is a global hardware toggle and Logi Options+ has no per-app switch for it.

This gives you one.

- **Blue `F`** in tray → F1–F12 act as function keys (Fn-lock **on**)
- **Green `♪`** in tray → F1–F12 act as media keys (Fn-lock **off**)
- **Grey `?`** → keyboard asleep / not connected

Zero key remapping, no AutoHotkey, no dependency on Logi Options+. It talks straight to the keyboard over Bluetooth using Logitech's HID++ 2.0 protocol (feature `0x40A3`, *Fn inversion for multi-host devices*), so the keyboard's actual Fn-lock state and Options+ all stay in sync.

## Install

```powershell
git clone https://github.com/dmori-dev/fn-key-chameleon.git
cd fn-key-chameleon
.\install.ps1
```

`install.ps1` will:

1. `pip install` the three dependencies (`hidapi`, `pystray`, `pillow`) into your user site
2. Create a **Startup** shortcut so it launches at login
3. Create a Desktop shortcut and start the app now

Requires Python 3.9+ on PATH (`pythonw.exe` is used so no console window appears).

## Use

| Action | Result |
| --- | --- |
| Left-click tray icon | Toggle Fn-lock |
| Right-click → *Auto: function keys in Excel* | Turn auto mode on/off (default: on) |
| Right-click → *Refresh* | Re-read state from keyboard |
| Right-click → *Quit* | Exit |

Auto mode only reacts to focus **transitions**: entering a listed app → function keys, leaving it → media keys. If you toggle manually while inside Excel, that choice is respected until you switch away. The app also polls the keyboard every 5 s so pressing `Fn+Esc` on the keyboard itself updates the tray icon.

To add more trigger apps, edit `AUTO_APPS` in `fn_tray.pyw`:

```python
AUTO_APPS = ('excel.exe', 'code.exe', 'winword.exe')
```

## Other Logitech keyboards

`VID`/`PID` at the top of `fn_tray.pyw` are set for the **MX Keys Mac** (PID `0xB361`) connected over **Bluetooth**. For a different model or a Bolt/Unifying receiver:

- Change the PID
- For receivers, change the HID usage page filter (`0xFF43` → `0xFF00`) and device index (`0xFF` → the receiver slot)
- Any keyboard exposing HID++ feature `0x40A3` should work
- `0x40A2`/`0x40A1` variants need a small tweak to the payload

PRs welcome if you get it working on another model — add your `PID`/`USAGE_PAGE` to a config block and send it in.

## How it works (short version)

1. Enumerate HID interfaces for the Logitech VID and pick the vendor collection (usage page `0xFF43`)
2. `IRoot.getFeature(0x40A3)` → feature index
3. `getGlobalFnInversion(host=0xFF)` → current state; `setGlobalFnInversion(host=0xFF, state)` → flip it
4. A background thread watches `GetForegroundWindow()` and calls step 3 on transitions

Files written next to the script: `config.json` (auto-mode setting) and `fn_tray.log` (focus transitions, for troubleshooting).

## Support

If this quietly fixed your workflow, you can send a thanks:

<p>
  <a href="https://buymeacoffee.com/dmori.dev"><img src="https://img.shields.io/badge/buy%20me%20a-coffee-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee" /></a>
  <a href="https://venmo.com/u/dillanmori1"><img src="https://img.shields.io/badge/venmo-%40dillanmori1-3d95ce?style=for-the-badge&logo=venmo&logoColor=white" alt="Venmo" /></a>
</p>

Everything I build is free and open source — no pressure, ever.

## License

[MIT](LICENSE)
