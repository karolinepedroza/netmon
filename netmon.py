#!/usr/bin/env python3
import gi
gi.require_version('GLib', '2.0')
gi.require_version('AyatanaAppIndicator3', '0.1')
gi.require_version('Gtk', '3.0')
from gi.repository import GLib, AyatanaAppIndicator3, Gtk
import subprocess
import time
import threading
import signal
import os
from PIL import Image, ImageDraw


ICON_DIR = '/home/kps/.local/share/netmon'


class Netmon:
    def __init__(self):
        os.makedirs(ICON_DIR, exist_ok=True)

        self.indicator = AyatanaAppIndicator3.Indicator.new(
            "netmon",
            "network-wired",
            AyatanaAppIndicator3.IndicatorCategory.HARDWARE
        )
        self.indicator.set_status(AyatanaAppIndicator3.IndicatorStatus.ACTIVE)
        self._build_menu()

        self.interface = self._get_interface()
        self.prev_rx, self.prev_tx = self._get_bytes()
        self.prev_time = time.monotonic()

        self.dl_speed = 0.0
        self.ul_speed = 0.0
        self.latency = -1.0
        self.status = "ok"

        self._make_icon()
        self.indicator.set_icon_full(os.path.join(ICON_DIR, 'icon.png'), "NetMon")
        self.indicator.set_label("0 KB/s", "")

        GLib.timeout_add(1000, self._tick_speed)
        GLib.timeout_add(5000, self._tick_ping)

    def _get_interface(self):
        try:
            with open('/proc/net/route') as f:
                for line in f.readlines()[1:]:
                    parts = line.strip().split()
                    if len(parts) > 1 and parts[1] == '00000000':
                        return parts[0]
        except Exception:
            pass
        try:
            r = subprocess.run(['ip', '-4', 'route', 'show', 'default'],
                               capture_output=True, text=True, timeout=2)
            if r.stdout:
                return r.stdout.split()[4]
        except Exception:
            pass
        return 'eth0'

    def _get_bytes(self):
        try:
            with open('/proc/net/dev') as f:
                for line in f.readlines()[2:]:
                    if line.strip().startswith(self.interface + ':'):
                        parts = line.split(':')[1].split()
                        return int(parts[0]), int(parts[8])
        except Exception:
            pass
        return 0, 0

    def _tick_speed(self):
        rx, tx = self._get_bytes()
        now = time.monotonic()
        dt = now - self.prev_time
        if dt > 0:
            self.dl_speed = max(0, (rx - self.prev_rx) / dt)
            self.ul_speed = max(0, (tx - self.prev_tx) / dt)
        self.prev_rx, self.prev_tx = rx, tx
        self.prev_time = now
        self._update_icon()
        self.indicator.set_label(self._fmt(self.dl_speed), "")
        self._update_menu()
        return True

    def _tick_ping(self):
        def do_ping():
            for target in ['1.1.1.1', '8.8.8.8', 'google.com']:
                try:
                    r = subprocess.run(['ping', '-c', '1', '-W', '2', target],
                                       capture_output=True, text=True, timeout=3)
                    if r.returncode == 0:
                        for line in r.stdout.split('\n'):
                            if 'time=' in line:
                                try:
                                    self.latency = float(
                                        line.split('time=')[1].replace(' ms', '').split()[0]
                                    )
                                except Exception:
                                    self.latency = 0
                                break
                        self.status = "ok" if self.latency < 80 else "weak"
                        return
                except Exception:
                    continue
            self.status = "down"
            self.latency = -1

        threading.Thread(target=do_ping, daemon=True).start()
        return True

    def _fmt(self, bps):
        if bps < 0:
            return "0 B/s"
        if bps < 1024:
            return f"{bps:.0f} B/s"
        if bps < 1024 * 1024:
            return f"{bps / 1024:.1f} KB/s"
        return f"{bps / (1024 * 1024):.1f} MB/s"

    def _get_color(self):
        if self.status == "down":
            return (255, 40, 40)
        if self.status == "weak":
            return (255, 214, 0)
        return (50, 220, 50)

    def _make_icon(self):
        s = 22
        img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cx, cy = s // 2, s // 2
        r, g, b = self._get_color()

        draw.ellipse([cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5],
                     fill=(r, g, b, 64))
        draw.ellipse([cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5],
                     fill=(r, g, b, 255))
        draw.ellipse([cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5],
                     outline=(0, 0, 0, 64), width=1)
        img.save(os.path.join(ICON_DIR, 'icon.png'))

    def _update_icon(self):
        self._make_icon()
        self.indicator.set_icon_full(os.path.join(ICON_DIR, 'icon.png'), "NetMon")

    def _build_menu(self):
        menu = Gtk.Menu()

        self.menu_dl = Gtk.MenuItem(label="Download: --")
        self.menu_dl.set_sensitive(False)
        menu.append(self.menu_dl)

        self.menu_ul = Gtk.MenuItem(label="Upload: --")
        self.menu_ul.set_sensitive(False)
        menu.append(self.menu_ul)

        self.menu_status = Gtk.MenuItem(label="Status: --")
        self.menu_status.set_sensitive(False)
        menu.append(self.menu_status)

        menu.append(Gtk.SeparatorMenuItem())
        quit_item = Gtk.MenuItem(label="Sair")
        quit_item.connect("activate", lambda w: Gtk.main_quit())
        menu.append(quit_item)
        menu.show_all()
        self.indicator.set_menu(menu)

    def _update_menu(self):
        status_lbl = {"ok": "OK", "weak": "FRACO", "down": "SEM INTERNET"}.get(self.status, "?")
        lat = f"  {self.latency:.0f}ms" if self.latency >= 0 else ""
        self.menu_dl.set_label(f"Download: {self._fmt(self.dl_speed)}")
        self.menu_ul.set_label(f"Upload:   {self._fmt(self.ul_speed)}")
        self.menu_status.set_label(f"Status:   [{status_lbl}]{lat}")

    def run(self):
        signal.signal(signal.SIGINT, lambda s, f: Gtk.main_quit())
        Gtk.main()


if __name__ == "__main__":
    Netmon().run()
