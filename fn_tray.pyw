# MX Keys Fn-lock tray toggle. Left-click the tray icon to flip Fn-lock on the keyboard itself
# (same as pressing Fn+Esc). Talks HID++ 2.0 directly over Bluetooth; no Logi Options+ needed.
import hid, threading, time, sys, os, json, ctypes, webbrowser
from ctypes import wintypes
from PIL import Image, ImageDraw, ImageFont
import pystray
from pystray import MenuItem as Item

VID, PID = 0x046D, 0xB361          # Logitech MX Keys (Mac variant) over Bluetooth
FEATURE_FN_INVERSION = 0x40A3
SWID = 0x0A

class Keyboard:
    def __init__(self):
        self.feat_idx = None
    def _path(self):
        for d in hid.enumerate(VID, PID):
            if d['usage_page'] == 0xFF43:
                return d['path']
        return None
    def _call(self, dev, feat_idx, func, params=b''):
        msg = bytes([0x11, 0xFF, feat_idx, (func << 4) | SWID]) + params
        dev.write(msg + bytes(20 - len(msg)))
        for _ in range(20):
            r = dev.read(20, 500)
            if not r:
                continue
            r = bytes(r)
            if r[1] == 0xFF and r[2] == feat_idx and (r[3] & 0x0F) == SWID:
                return r
            if r[1] == 0xFF and r[2] in (0xFF, 0x8F):
                raise IOError('HID++ error %s' % r.hex())
        raise IOError('no reply')
    def _open(self):
        p = self._path()
        if not p:
            raise IOError('MX Keys not connected')
        dev = hid.device(); dev.open_path(p)
        if self.feat_idx is None:
            self.feat_idx = self._call(dev, 0x00, 0x00, bytes([FEATURE_FN_INVERSION >> 8, FEATURE_FN_INVERSION & 0xFF]))[4]
            if not self.feat_idx:
                raise IOError('Fn-inversion feature not found')
        return dev
    def get(self):
        dev = self._open()
        try:
            return self._call(dev, self.feat_idx, 0x00, bytes([0xFF]))[5]
        finally:
            dev.close()
    def set(self, inverted):
        dev = self._open()
        try:
            return self._call(dev, self.feat_idx, 0x01, bytes([0xFF, 1 if inverted else 0]))[5]
        finally:
            dev.close()

CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
AUTO_APPS = ('excel.exe',)         # apps that should get function keys automatically
# explorer.exe is special-cased: it owns the desktop, taskbar and tray flyouts too, so only
# real File Explorer windows (class CabinetWClass) count — otherwise opening the tray
# overflow menu flips Fn-lock.
EXPLORER_CLASSES = ('CabinetWClass', 'ExploreWClass')
def load_cfg():
    try:
        return json.load(open(CFG_PATH))
    except Exception:
        return {'auto': True}
def save_cfg():
    try:
        json.dump(cfg, open(CFG_PATH, 'w'))
    except Exception:
        pass
cfg = load_cfg()
LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fn_tray.log')
def log(msg):
    try:
        with open(LOG_PATH, 'a') as f:
            f.write(time.strftime('%H:%M:%S ') + msg + chr(10))
    except Exception:
        pass

_user32, _k32 = ctypes.windll.user32, ctypes.windll.kernel32
def foreground_app():
    """Return (exe_name, window_class) of the foreground window."""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return '', ''
    cls = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(hwnd, cls, 256)
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = _k32.OpenProcess(0x1000, False, pid.value)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return '', cls.value
    try:
        buf = ctypes.create_unicode_buffer(1024); n = wintypes.DWORD(1024)
        if _k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return os.path.basename(buf.value).lower(), cls.value
        return '', cls.value
    finally:
        _k32.CloseHandle(h)

kb = Keyboard()
state = None   # on this MX Keys: 0 = F1-F12 act as function keys (Fn-lock ON), 1 = media keys, None = unknown

def make_icon(s):
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if s == 0:   colour, label = (66, 133, 244), 'F'     # blue  = function keys
    elif s == 1: colour, label = (52, 168, 83), '♪'      # green = media keys
    else:        colour, label = (120, 120, 120), '?'    # grey  = keyboard not reachable
    d.rounded_rectangle((2, 2, 62, 62), radius=14, fill=colour)
    try:
        font = ImageFont.truetype('seguisym.ttf' if label == '♪' else 'segoeuib.ttf', 44)
    except Exception:
        font = ImageFont.load_default()
    bbox = d.textbbox((0, 0), label, font=font)
    d.text(((64 - bbox[2] - bbox[0]) / 2, (64 - bbox[3] - bbox[1]) / 2 - 2), label, fill='white', font=font)
    return img

def title(s):
    return {0: 'MX Keys: F1-F12 = function keys (Fn-lock ON)',
            1: 'MX Keys: F1-F12 = media keys (Fn-lock OFF)'}.get(s, 'MX Keys: not connected')

def refresh(icon):
    global state
    try:
        s = kb.get()
    except Exception:
        s = None
    if s != state:
        state = s
        icon.icon = make_icon(s); icon.title = title(s)

def toggle(icon, item=None):
    global state
    try:
        s = kb.get()
        state = kb.set(0 if s else 1)
    except Exception:
        state = None
    icon.icon = make_icon(state); icon.title = title(state)

def set_state(icon, want):
    global state
    try:
        state = kb.set(want)
    except Exception:
        state = None
    icon.icon = make_icon(state); icon.title = title(state)

def poller(icon):
    global state
    in_app = None; tick = 0
    while True:
        time.sleep(0.5); tick += 1
        if cfg.get('auto', True):
            exe, cls = foreground_app()
            now = exe in AUTO_APPS or (exe == 'explorer.exe' and cls in EXPLORER_CLASSES)
            if now != in_app:
                log('foreground=%s class=%s trigger=%s' % (exe, cls, now))
                if in_app is not None or now:          # transition (or app already focused at startup)
                    set_state(icon, 0 if now else 1)   # 0 = function keys, 1 = media keys
                in_app = now
        else:
            in_app = None
        if tick % 10 == 0:
            refresh(icon)

def toggle_auto(icon, item):
    cfg['auto'] = not cfg.get('auto', True); save_cfg()

# "If this quietly fixed your workflow" links — opened on explicit menu click only.
BMAC_URL = 'https://buymeacoffee.com/dmori.dev'
VENMO_URL = 'https://venmo.com/u/dillanmori1'
def open_bmac(icon, item): webbrowser.open(BMAC_URL)
def open_venmo(icon, item): webbrowser.open(VENMO_URL)

def main():
    import ctypes
    ctypes.windll.kernel32.CreateMutexW(None, False, 'Local\MXKeysFnToggle')
    if ctypes.windll.kernel32.GetLastError() == 183:   # ERROR_ALREADY_EXISTS -> already running
        return
    icon = pystray.Icon('mxkeys-fn', make_icon(None), title(None), menu=pystray.Menu(
        Item('Toggle Fn-lock', toggle, default=True),
        Item('Auto: function keys in Excel', toggle_auto, checked=lambda item: cfg.get('auto', True)),
        Item('Refresh', refresh),
        pystray.Menu.SEPARATOR,
        Item('Buy me a coffee', open_bmac),
        Item('Venmo', open_venmo),
        pystray.Menu.SEPARATOR,
        Item('Quit', lambda i, _: i.stop())))
    def setup(i):
        i.visible = True
        refresh(i)
        threading.Thread(target=poller, args=(i,), daemon=True).start()
    icon.run(setup=setup)

if __name__ == '__main__':
    main()
