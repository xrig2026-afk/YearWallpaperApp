import os
import ctypes
import datetime
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.ttk as ttk
import math
from tkinter import colorchooser, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

# -------------------- DEFAULTS --------------------
DEFAULT_TITLE = "i am the LORD"

DEFAULTS = {
    "bg": (12, 12, 16),
    "passed": (150, 150, 160),
    "left": (60, 60, 70),
    "today": (255, 200, 0),
    "text": (235, 235, 235),
    "box_size": 16,
    "box_gap": 7,
    "columns": 26,
    "title_size": 34,
    "progress_size": 22,
}

OUTPUT_DIR = r"C:\YearWallpaperApp"
OUTPUT_PNG = os.path.join(OUTPUT_DIR, "year_progress_wallpaper.png")
ENGINE_PY = os.path.join(OUTPUT_DIR, "engine_run.py")

TASK_NAME = "YearWallpaperAutoDaily"
# --------------------------------------------------

def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % rgb

def hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i+2], 16) for i in (0, 2, 4))

def get_screen_resolution():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)

def load_font(size, custom_font_path=None):
    candidates = []
    if custom_font_path and os.path.exists(custom_font_path):
        candidates.append(custom_font_path)

    # Some common fonts
    candidates += [
        "Consolas.ttf",
        "arial.ttf",
    ]

    for f in candidates:
        try:
            return ImageFont.truetype(f, size)
        except:
            pass
    return ImageFont.load_default()

def safe_text_size(draw, text, font):
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        return bbox[2] - bbox[0], bbox[3] - bbox[1]
    except:
        return draw.textsize(text, font=font)

def set_wallpaper(path):
    SPI_SETDESKWALLPAPER = 20
    return ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, path, 3)


def create_gradient_image(w, h, top_color=(6, 35, 86), bottom_color=(6, 6, 10)):
    img = Image.new("RGB", (w, h), bottom_color)
    draw = ImageDraw.Draw(img)
    for i in range(h):
        ratio = i / float(h - 1)
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        draw.line([(0, i), (w, i)], fill=(r, g, b))
    return ImageTk.PhotoImage(img)

def generate_wallpaper(settings, title_text, font_path=None):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    W, H = get_screen_resolution()

    today = datetime.date.today()
    year_start = datetime.date(today.year, 1, 1)
    year_end = datetime.date(today.year, 12, 31)

    total_days = (year_end - year_start).days + 1
    passed_days = (today - year_start).days
    days_left = total_days - passed_days - 1
    percent_done = (passed_days / total_days) * 100

    img = Image.new("RGB", (W, H), settings["bg"])
    draw = ImageDraw.Draw(img)

    font_title = load_font(settings["title_size"], font_path)
    font_small = load_font(settings["progress_size"], font_path)

    BOX_SIZE = settings["box_size"]
    BOX_GAP = settings["box_gap"]
    COLUMNS = settings["columns"]

    rows = (total_days + COLUMNS - 1) // COLUMNS
    grid_w = COLUMNS * BOX_SIZE + (COLUMNS - 1) * BOX_GAP
    grid_h = rows * BOX_SIZE + (rows - 1) * BOX_GAP

    top_block_h = max(120, settings["title_size"] + settings["progress_size"] + 70)
    total_block_h = top_block_h + grid_h

    start_y = (H - total_block_h) // 2
    grid_start_y = start_y + top_block_h
    grid_start_x = (W - grid_w) // 2

    # Title centered
    title_w, _ = safe_text_size(draw, title_text, font_title)
    title_x = (W - title_w) // 2
    title_y = start_y
    draw.text((title_x, title_y), title_text, fill=settings["text"], font=font_title)

    # Progress line: 6% • 23 • 355
    progress_line = f"{percent_done:.0f}% • {passed_days} • {days_left}"
    prog_w, _ = safe_text_size(draw, progress_line, font_small)
    prog_x = (W - prog_w) // 2
    prog_y = title_y + settings["title_size"] + 18
    draw.text((prog_x, prog_y), progress_line, fill=settings["text"], font=font_small)

    # Boxes
    for day in range(total_days):
        row = day // COLUMNS
        col = day % COLUMNS

        x = grid_start_x + col * (BOX_SIZE + BOX_GAP)
        y = grid_start_y + row * (BOX_SIZE + BOX_GAP)

        if day < passed_days:
            color = settings["passed"]
        elif day == passed_days:
            color = settings["today"]
        else:
            color = settings["left"]

        draw.rectangle([x, y, x + BOX_SIZE, y + BOX_SIZE], fill=color)

    img.save(OUTPUT_PNG)
    return OUTPUT_PNG

def write_engine_file():
    """
    This file is used by Task Scheduler to run silently daily.
    It reads the current saved settings from app.py defaults in a simple way.
    For simplicity: it uses the same defaults (non-UI users won't edit settings daily).
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    content = r'''import os
import ctypes
import datetime
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = r"C:\YearWallpaperApp"
OUTPUT_PNG = os.path.join(OUTPUT_DIR, "year_progress_wallpaper.png")

TITLE_TEXT = "i am the LORD"

SETTINGS = {
    "bg": (12, 12, 16),
    "passed": (150, 150, 160),
    "left": (60, 60, 70),
    "today": (255, 200, 0),
    "text": (235, 235, 235),
    "box_size": 16,
    "box_gap": 7,
    "columns": 26,
    "title_size": 34,
    "progress_size": 22,
}

def get_screen_resolution():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)

def load_font(size):
    candidates = ["Consolas.ttf", "arial.ttf"]
    for f in candidates:
        try:
            return ImageFont.truetype(f, size)
        except:
            pass
    return ImageFont.load_default()

def safe_text_size(draw, text, font):
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        return bbox[2] - bbox[0], bbox[3] - bbox[1]
    except:
        return draw.textsize(text, font=font)

def set_wallpaper(path):
    SPI_SETDESKWALLPAPER = 20
    return ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, path, 3)

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    W, H = get_screen_resolution()

    today = datetime.date.today()
    year_start = datetime.date(today.year, 1, 1)
    year_end = datetime.date(today.year, 12, 31)

    total_days = (year_end - year_start).days + 1
    passed_days = (today - year_start).days
    days_left = total_days - passed_days - 1
    percent_done = (passed_days / total_days) * 100

    img = Image.new("RGB", (W, H), SETTINGS["bg"])
    draw = ImageDraw.Draw(img)

    font_title = load_font(SETTINGS["title_size"])
    font_small = load_font(SETTINGS["progress_size"])

    BOX_SIZE = SETTINGS["box_size"]
    BOX_GAP = SETTINGS["box_gap"]
    COLUMNS = SETTINGS["columns"]

    rows = (total_days + COLUMNS - 1) // COLUMNS
    grid_w = COLUMNS * BOX_SIZE + (COLUMNS - 1) * BOX_GAP
    grid_h = rows * BOX_SIZE + (rows - 1) * BOX_GAP

    top_block_h = max(120, SETTINGS["title_size"] + SETTINGS["progress_size"] + 70)
    total_block_h = top_block_h + grid_h

    start_y = (H - total_block_h) // 2
    grid_start_y = start_y + top_block_h
    grid_start_x = (W - grid_w) // 2

    title_w, _ = safe_text_size(draw, TITLE_TEXT, font_title)
    title_x = (W - title_w) // 2
    title_y = start_y
    draw.text((title_x, title_y), TITLE_TEXT, fill=SETTINGS["text"], font=font_title)

    progress_line = f"{percent_done:.0f}% • {passed_days} • {days_left}"
    prog_w, _ = safe_text_size(draw, progress_line, font_small)
    prog_x = (W - prog_w) // 2
    prog_y = title_y + SETTINGS["title_size"] + 18
    draw.text((prog_x, prog_y), progress_line, fill=SETTINGS["text"], font=font_small)

    for day in range(total_days):
        row = day // COLUMNS
        col = day % COLUMNS

        x = grid_start_x + col * (BOX_SIZE + BOX_GAP)
        y = grid_start_y + row * (BOX_SIZE + BOX_GAP)

        if day < passed_days:
            color = SETTINGS["passed"]
        elif day == passed_days:
            color = SETTINGS["today"]
        else:
            color = SETTINGS["left"]

        draw.rectangle([x, y, x + BOX_SIZE, y + BOX_SIZE], fill=color)

    img.save(OUTPUT_PNG)
    set_wallpaper(OUTPUT_PNG)

if __name__ == "__main__":
    main()
'''
    with open(ENGINE_PY, "w", encoding="utf-8") as f:
        f.write(content)

def enable_daily_task():
    # kept for compatibility - this signature now requires a time string
    return enable_daily_task_at("00:01")


def enable_daily_task_at(time_str: str):
    write_engine_file()

    # Validate time_str as HH:MM (24-hour)
    try:
        parts = time_str.split(":")
        if len(parts) != 2:
            raise ValueError("bad format")
        h = int(parts[0])
        m = int(parts[1])
        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError("out of range")
        timestr = f"{h:02d}:{m:02d}"
    except Exception:
        return False, "Invalid time format. Use HH:MM (24-hour)."

    # Try to create the scheduled task using PowerShell so we can set
    # -StartWhenAvailable (run if missed) and -WakeToRun (wake from sleep).
    try:
        py_path = sys.executable.replace("'", "''")
        engine_path = ENGINE_PY.replace("'", "''")
        wake_flag = ' -WakeToRun' if True else ''
        # default to StartWhenAvailable so the task will run if the machine was off
        ps = (
            f"$py = '{py_path}'; $engine = '{engine_path}';"
            f" $action = New-ScheduledTaskAction -Execute $py -Argument $engine;"
            f" $trigger = New-ScheduledTaskTrigger -Daily -At '{timestr}';"
            f" $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable{wake_flag};"
            f" Register-ScheduledTask -TaskName '{TASK_NAME}' -Action $action -Trigger $trigger -Settings $settings -RunLevel Highest -User 'SYSTEM' -Force"
        )
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True)
        if r.returncode == 0:
            return True, f"Daily auto-update enabled ({timestr})."
        # fall through to schtasks fallback
    except Exception:
        r = None

    # Fallback: try using schtasks (may not support StartWhenAvailable/WakeToRun)
    try:
        cmd = [
            "schtasks",
            "/Create",
            "/F",
            "/TN", TASK_NAME,
            "/SC", "DAILY",
            "/ST", timestr,
            "/TR", f'"{sys.executable}" "{ENGINE_PY}"',
            "/RU", "SYSTEM",
        ]
        r2 = subprocess.run(cmd, capture_output=True, text=True)
        if r2.returncode == 0:
            return True, f"Daily auto-update enabled ({timestr})."
        else:
            return False, (r2.stderr or r2.stdout or (r.stderr if r else "Unknown error"))
    except Exception as e:
        return False, str(e)

def disable_daily_task():
    cmd = ["schtasks", "/Delete", "/F", "/TN", TASK_NAME]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        return True, "Daily auto-update disabled."
    else:
        return False, r.stderr or r.stdout

# -------------------- UI --------------------
def create_glass_panel_image(w, h, base_color=(255, 255, 255), alpha=200, radius=12):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    def round_rect(draw, xy, r, fill):
        x0, y0, x1, y1 = xy
        draw.rectangle([x0 + r, y0, x1 - r, y1], fill=fill)
        draw.rectangle([x0, y0 + r, x1, y1 - r], fill=fill)
        draw.pieslice([x0, y0, x0 + 2 * r, y0 + 2 * r], 180, 270, fill=fill)
        draw.pieslice([x1 - 2 * r, y0, x1, y0 + 2 * r], 270, 360, fill=fill)
        draw.pieslice([x0, y1 - 2 * r, x0 + 2 * r, y1], 90, 180, fill=fill)
        draw.pieslice([x1 - 2 * r, y1 - 2 * r, x1, y1], 0, 90, fill=fill)

    # subtle vertical gradient in the glass
    for i in range(h):
        t = i / float(max(1, h - 1))
        r = int(base_color[0] * (1 - t) + 255 * t)
        g = int(base_color[1] * (1 - t) + 255 * t)
        b = int(base_color[2] * (1 - t) + 255 * t)
        a = int(alpha * (0.9 + 0.1 * (1 - t)))
        draw.line([(0, i), (w, i)], fill=(r, g, b, a))

    # mask to rounded rect
    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    img.putalpha(mask)
    return ImageTk.PhotoImage(img)


class CollapsibleFrame(tk.Frame):
    """A frame with a header that can expand/collapse with smooth animation."""
    def __init__(self, master, text="", *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self._open = True
        self._animating = False

        header = ttk.Frame(self, style='Card.TFrame')
        header.pack(fill="x", pady=(0, 6), padx=6)

        self._toggle_btn = ttk.Button(header, text="▼", width=2, style='Toggle.TButton', command=self.toggle)
        self._toggle_btn.pack(side="left")
        ttk.Label(header, text=text, anchor="w", style='Card.TLabel').pack(side="left", padx=(8, 0))

        # canvas + inner frame to animate height
        self._canvas = tk.Canvas(self, height=0, highlightthickness=0, bd=0, relief="flat")
        self._inner = tk.Frame(self._canvas)
        self._window = self._canvas.create_window(0, 0, anchor="nw", window=self._inner)
        self._canvas.pack(fill="x")

        self._glass_img = None

        self._inner.bind("<Configure>", self._on_inner_config)

    def _on_inner_config(self, event=None):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        if self._open and not self._animating:
            h = self._inner.winfo_reqheight()
            self._canvas.configure(height=h)

    def add_glass_background(self, color=(255,255,255), alpha=200, radius=10):
        # Wait until widgets have been laid out and sizes are known
        canvas_w = self._canvas.winfo_width()
        inner_h = self._inner.winfo_reqheight()
        inner_w = self._inner.winfo_reqwidth()
        if canvas_w <= 1 or inner_h <= 1:
            self.after(50, lambda: self.add_glass_background(color=color, alpha=alpha, radius=radius))
            return

        # size the glass to the inner content width rather than the full canvas width
        if inner_w and inner_w > 24:
            w = max(48, inner_w - 12)
        else:
            w = max(48, canvas_w - 12)
        h = max(24, inner_h - 12)
        try:
            self._glass_img = create_glass_panel_image(w, h, base_color=color, alpha=alpha, radius=radius)
            if hasattr(self, '_glass_id'):
                try:
                    self._canvas.itemconfig(self._glass_id, image=self._glass_img)
                except Exception:
                    self._glass_id = self._canvas.create_image(6, 6, anchor='nw', image=self._glass_img)
                    self._canvas.tag_lower(self._glass_id, self._window)
            else:
                self._glass_id = self._canvas.create_image(6, 6, anchor='nw', image=self._glass_img)
                # ensure the glass image is behind the inner window
                try:
                    self._canvas.tag_lower(self._glass_id, self._window)
                except Exception:
                    pass
        except Exception:
            pass

        # update glass size when inner content changes
        def _update_on_config(event=None):
            self.after(5, lambda: self.add_glass_background(color=color, alpha=alpha, radius=radius))
        # bind once
        try:
            self._inner.unbind('<Configure>')
        except Exception:
            pass
        self._inner.bind('<Configure>', _update_on_config)

    def toggle(self):
        if self._animating:
            return
        self._open = not self._open
        self._toggle_btn.config(text=("▾" if self._open else "▸"))
        target = self._inner.winfo_reqheight() if self._open else 0
        self._animate_height(current=self._canvas.winfo_height(), target=target)

    def _animate_height(self, current, target, steps=12, delay=16):
        self._animating = True
        start = float(current)
        end = float(target)
        duration = steps

        def step(i):
            t = i / float(duration)
            # smooth ease in/out
            ease = 0.5 * (1 - math.cos(math.pi * t))
            nh = int(start + (end - start) * ease)
            self._canvas.configure(height=max(0, nh))
            if i < duration:
                self.after(delay, lambda: step(i + 1))
            else:
                self._canvas.configure(height=target)
                self._animating = False

        step(0)

    
class HoverButton(tk.Button):
    """A simple Button with smooth color hover animation."""
    def __init__(self, master=None, bg="#1e6fff", fg="white", hover="#3b82ff", active="#1757d8", radius=6, **kw):
        super().__init__(master, **kw)
        self._bg = bg
        self._fg = fg
        self._hover = hover
        self._active = active
        self.configure(bg=self._bg, fg=self._fg, bd=0, relief="flat", activebackground=self._active)
        self._after_id = None
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_enter(self, e=None):
        self._animate_bg(self._bg, self._hover)

    def _on_leave(self, e=None):
        self._animate_bg(self._hover, self._bg)

    def _on_press(self, e=None):
        self.configure(bg=self._active)

    def _on_release(self, e=None):
        self.configure(bg=self._hover)

    def _animate_bg(self, start, end, steps=6, delay=20):
        try:
            if self._after_id:
                self.after_cancel(self._after_id)
        except Exception:
            pass

        def hex_to_rgb(h):
            h = h.lstrip('#')
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

        def rgb_to_hex(rgb):
            return "#%02x%02x%02x" % rgb

        s = hex_to_rgb(start)
        e = hex_to_rgb(end)
        step_cols = [(e[i] - s[i]) / float(steps) for i in range(3)]

        def step(i=0):
            if i > steps:
                return
            cur = [int(s[j] + step_cols[j] * i) for j in range(3)]
            try:
                self.configure(bg=rgb_to_hex(tuple(cur)))
            except Exception:
                pass
            if i < steps:
                self._after_id = self.after(delay, lambda: step(i + 1))

        step(0)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Year Wallpaper Builder (Minimal)")
        self.geometry("520x560")
        self.resizable(False, False)

        self.settings = DEFAULTS.copy()
        self.title_text = tk.StringVar(value=DEFAULT_TITLE)

        self.bg_hex = tk.StringVar(value=rgb_to_hex(self.settings["bg"]))
        self.passed_hex = tk.StringVar(value=rgb_to_hex(self.settings["passed"]))
        self.left_hex = tk.StringVar(value=rgb_to_hex(self.settings["left"]))
        self.today_hex = tk.StringVar(value=rgb_to_hex(self.settings["today"]))
        self.text_hex = tk.StringVar(value=rgb_to_hex(self.settings["text"]))
        self.auto_time_var = tk.StringVar(value="00:01")

        self._build()
        # Apply modern theme + gradient background
        try:
            self._apply_theme()
        except Exception:
            pass
        # Start in-app daily updater (works while the app is running)
        try:
            self._start_daily_thread()
        except Exception:
            pass

    def pick_color(self, var):
        c = colorchooser.askcolor(title="Pick Color")
        if c and c[1]:
            var.set(c[1])
            return c[1]

    def apply_hex_to_settings(self):
        self.settings["bg"] = hex_to_rgb(self.bg_hex.get())
        self.settings["passed"] = hex_to_rgb(self.passed_hex.get())
        self.settings["left"] = hex_to_rgb(self.left_hex.get())
        self.settings["today"] = hex_to_rgb(self.today_hex.get())
        self.settings["text"] = hex_to_rgb(self.text_hex.get())

    def _build(self):
        pad = 8

        # Create a scrollable area so the whole UI fits smaller windows
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0)
        vscroll = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = ttk.Frame(canvas)
        self._inner_window = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_frame_config(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            # keep inner width to its requested width (but not larger than canvas)
            try:
                inner_req = inner.winfo_reqwidth()
                target_w = inner_req if inner_req and inner_req < canvas.winfo_width() else canvas.winfo_width()
                canvas.itemconfig(self._inner_window, width=target_w)
            except Exception:
                pass

        inner.bind('<Configure>', _on_frame_config)
        def _on_canvas_config(event):
            try:
                inner_req = inner.winfo_reqwidth()
                target_w = inner_req if inner_req and inner_req < event.width else event.width
                canvas.itemconfig(self._inner_window, width=target_w)
            except Exception:
                pass
        canvas.bind('<Configure>', _on_canvas_config)

        # mouse wheel scrolling (Windows)
        def _on_mousewheel(e):
            try:
                canvas.yview_scroll(int(-1*(e.delta/120)), 'units')
            except Exception:
                pass
        canvas.bind_all('<MouseWheel>', _on_mousewheel)

        # top content goes into `inner` instead of `self`
        top_parent = inner

        tk.Label(top_parent, text="Wallpaper Text", font=("Segoe UI", 11, "bold")).pack(pady=(12, 2))
        tk.Entry(top_parent, textvariable=self.title_text, width=40).pack(pady=(0, 10))

        frame_sizes = CollapsibleFrame(top_parent, text="Sizes")
        frame_sizes.pack(fill="x", padx=12, pady=8)

        self.box_size_var = tk.IntVar(value=self.settings["box_size"])
        self.box_gap_var = tk.IntVar(value=self.settings["box_gap"])
        self.columns_var = tk.IntVar(value=self.settings["columns"])
        self.title_size_var = tk.IntVar(value=self.settings["title_size"])
        self.progress_size_var = tk.IntVar(value=self.settings["progress_size"])

        def add_row(lbl, var, minv=1, maxv=100):
            row = ttk.Frame(frame_sizes._inner)
            row.pack(fill="x", pady=6, padx=6)
            ttk.Label(row, text=lbl, width=14, anchor="w").pack(side="left")

            # horizontal slider
            scale_container = ttk.Frame(row)
            scale_container.pack(side="left", fill="x", expand=True, padx=(6, 6))

            scale = ttk.Scale(scale_container, from_=minv, to=maxv, orient="horizontal")
            scale.pack(fill="x", expand=True)

            # manual input
            ent = ttk.Entry(row, textvariable=var, width=6)
            ent.pack(side="left")

            # sync scale -> var
            def _scale_cmd(v):
                try:
                    iv = int(float(v))
                    if iv < minv:
                        iv = minv
                    if iv > maxv:
                        iv = maxv
                    var.set(iv)
                except Exception:
                    pass
            scale.configure(command=_scale_cmd)

            # sync var -> scale (when var changes programmatically)
            def _on_var(*a):
                try:
                    v = int(var.get())
                    if v < minv:
                        v = minv
                    if v > maxv:
                        v = maxv
                    scale.set(v)
                except Exception:
                    pass
            try:
                var.trace_add('write', lambda *a: _on_var())
            except Exception:
                try:
                    var.trace('w', _on_var)
                except Exception:
                    pass

            # sync entry manual edits -> var
            def _on_entry(e=None):
                try:
                    v = int(ent.get())
                    if v < minv:
                        v = minv
                    if v > maxv:
                        v = maxv
                    var.set(v)
                except Exception:
                    # restore entry to current var
                    try:
                        ent.delete(0, 'end')
                        ent.insert(0, str(var.get()))
                    except Exception:
                        pass
            ent.bind('<FocusOut>', _on_entry)
            ent.bind('<Return>', _on_entry)

            # initialize positions
            try:
                scale.set(var.get())
            except Exception:
                scale.set(minv)
                var.set(minv)

            return scale, ent

        add_row("Box Size", self.box_size_var)
        add_row("Box Gap", self.box_gap_var)
        add_row("Columns", self.columns_var)
        add_row("Title Size", self.title_size_var)
        add_row("Progress Size", self.progress_size_var)

        frame_colors = CollapsibleFrame(top_parent, text="Colors")
        frame_colors.pack(fill="x", padx=12, pady=8)

        def color_row(name, var):
            row = ttk.Frame(frame_colors._inner)
            row.pack(fill="x", pady=6, padx=6)
            ttk.Label(row, text=name, width=14, anchor="w").pack(side="left")
            ent = ttk.Entry(row, textvariable=var, width=12)
            ent.pack(side="left")
            # color swatch
            sw = tk.Label(row, width=3, bd=1, relief="solid", background=var.get())
            sw.pack(side="left", padx=(6, 4))
            def _on_pick():
                c = self.pick_color(var)
                if c:
                    sw.config(background=c)
            btn = ttk.Button(row, text="Pick", command=_on_pick)
            btn.pack(side="left")
            # update swatch when var changes
            def _trace_var(*a):
                try:
                    sw.config(background=var.get())
                except Exception:
                    pass
            try:
                var.trace_add('write', lambda *a: _trace_var())
            except Exception:
                try:
                    var.trace('w', _trace_var)
                except Exception:
                    pass
            return ent, sw, btn

        color_row("Background", self.bg_hex)
        color_row("Passed", self.passed_hex)
        color_row("Left", self.left_hex)
        color_row("Today", self.today_hex)
        color_row("Text", self.text_hex)

        # add subtle glass backgrounds to the collapsible areas
        try:
            frame_sizes.add_glass_background(color=(255,255,255), alpha=48, radius=10)
            frame_colors.add_glass_background(color=(255,255,255), alpha=48, radius=10)
        except Exception:
            pass

        # Auto-update time selector
        try:
            time_row = ttk.Frame(top_parent)
            time_row.pack(fill="x", padx=12, pady=(4, 6))
            ttk.Label(time_row, text="Auto Update Time", width=14, anchor="w").pack(side="left")
            ent_time = ttk.Entry(time_row, textvariable=self.auto_time_var, width=6)
            ent_time.pack(side="left")
            ttk.Label(time_row, text="(HH:MM)", foreground="gray").pack(side="left", padx=(6, 0))
        except Exception:
            pass

        frame_buttons = ttk.Frame(top_parent)
        frame_buttons.pack(fill="x", padx=12, pady=10)

        # Use HoverButton for smooth hover transitions
        try:
            gen_btn = HoverButton(frame_buttons, text="Generate + Set Wallpaper", command=self.on_generate, bg="#1e6fff", hover="#3b82ff", active="#1757d8")
            gen_btn.pack(fill="x", pady=6, ipady=8)
            en_btn = HoverButton(frame_buttons, text="Enable Daily Auto Update", command=self.on_enable, bg="#1e6fff", hover="#3b82ff", active="#1757d8")
            en_btn.pack(fill="x", pady=6, ipady=8)
            dis_btn = HoverButton(frame_buttons, text="Disable Daily Auto Update", command=self.on_disable, bg="#1e6fff", hover="#3b82ff", active="#1757d8")
            dis_btn.pack(fill="x", pady=6, ipady=8)
        except Exception:
            tk.Button(frame_buttons, text="Generate + Set Wallpaper", height=2, command=self.on_generate).pack(fill="x", pady=6)
            tk.Button(frame_buttons, text="Enable Daily Auto Update", height=2, command=self.on_enable).pack(fill="x", pady=6)
            tk.Button(frame_buttons, text="Disable Daily Auto Update", height=2, command=self.on_disable).pack(fill="x", pady=6)

        tk.Label(top_parent, text="Tip: This auto-detects your screen size.", fg="gray").pack(pady=(6, 0))

        # ensure initial scrollregion is calculated
        self.after(100, lambda: _on_frame_config())

    def on_generate(self):
        try:
            self.settings["box_size"] = int(self.box_size_var.get())
            self.settings["box_gap"] = int(self.box_gap_var.get())
            self.settings["columns"] = int(self.columns_var.get())
            self.settings["title_size"] = int(self.title_size_var.get())
            self.settings["progress_size"] = int(self.progress_size_var.get())

            self.apply_hex_to_settings()

            out = generate_wallpaper(self.settings, self.title_text.get().strip() or DEFAULT_TITLE)
            ok = set_wallpaper(out)

            if ok:
                messagebox.showinfo("Done", f"Wallpaper applied!\nSaved at:\n{out}")
            else:
                messagebox.showwarning("Generated", f"Wallpaper image generated but Windows didn't apply it.\nSaved at:\n{out}")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_enable(self):
        ok, msg = enable_daily_task_at(self.auto_time_var.get().strip())
        if ok:
            messagebox.showinfo("Success", msg)
        else:
            messagebox.showerror("Failed", msg)

    def on_disable(self):
        ok, msg = disable_daily_task()
        if ok:
            messagebox.showinfo("Success", msg)
        else:
            messagebox.showerror("Failed", msg)

    def _apply_theme(self):
        # create gradient background image sized to window geometry
        try:
            W = 520
            H = 560
            self._bg_img = create_gradient_image(W, H, top_color=(8, 50, 120), bottom_color=(6, 6, 12))
            bg_label = tk.Label(self, image=self._bg_img)
            bg_label.place(x=0, y=0, width=W, height=H)
            try:
                # send background image behind all other widgets
                bg_label.lower()
            except Exception:
                pass
        except Exception:
            pass

        # configure ttk styles
        try:
            style = ttk.Style()
            try:
                style.theme_use('vista')
            except Exception:
                style.theme_use('default')

            style.configure('Accent.TButton', background='#1e6fff', foreground='white', font=('Segoe UI', 10, 'bold'), borderwidth=0, focusthickness=3, focuscolor='')
            style.map('Accent.TButton', background=[('active', '#3b82ff'), ('pressed', '#1757d8')], relief=[('pressed', 'sunken'), ('!pressed', 'flat')])

            # Entry / Spinbox styles
            style.configure('TEntry', fieldbackground='#f6f7f9', background='#f6f7f9', foreground='#111827', padding=4)
            try:
                style.configure('TSpinbox', arrowsize=14, padding=2)
            except Exception:
                pass

            style.configure('Toggle.TButton', background='#f0f0f0', foreground='#111827', relief='flat')
            style.map('Toggle.TButton', background=[('active', '#e8e8e8')])

            style.configure('Card.TFrame', background='#f3f4f6')
            style.configure('Card.TLabel', background='#f3f4f6', foreground='#111827')

            # general option tweaks
            self.option_add('*Foreground', '#eaf4ff')
            self.option_add('*Font', ('Segoe UI', 10))
        except Exception:
            pass

    # ---- In-app daily updater (runs while GUI is open) ----
    def _last_run_file(self):
        return os.path.join(OUTPUT_DIR, "last_run.txt")

    def _read_last_run_date(self):
        p = self._last_run_file()
        try:
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    s = f.read().strip()
                    return datetime.date.fromisoformat(s)
        except Exception:
            return None
        return None

    def _write_last_run_date(self, d: datetime.date):
        p = self._last_run_file()
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(d.isoformat())
        except Exception:
            pass

    def _perform_daily_update(self):
        try:
            # Use current UI settings when performing update while app is open
            self.settings["box_size"] = int(self.box_size_var.get())
            self.settings["box_gap"] = int(self.box_gap_var.get())
            self.settings["columns"] = int(self.columns_var.get())
            self.settings["title_size"] = int(self.title_size_var.get())
            self.settings["progress_size"] = int(self.progress_size_var.get())
            self.apply_hex_to_settings()

            out = generate_wallpaper(self.settings, self.title_text.get().strip() or DEFAULT_TITLE)
            set_wallpaper(out)
            self._write_last_run_date(datetime.date.today())
        except Exception:
            pass

    def _daily_worker(self):
        # On start: if last run isn't today, perform update
        last = self._read_last_run_date()
        today = datetime.date.today()
        if last != today:
            self._perform_daily_update()

        while True:
            now = datetime.datetime.now()
            # calculate seconds until next day at 00:01
            tomorrow = (now + datetime.timedelta(days=1)).replace(hour=0, minute=1, second=5, microsecond=0)
            wait = (tomorrow - now).total_seconds()
            if wait <= 0:
                wait = 60
            time.sleep(wait)
            self._perform_daily_update()

    def _start_daily_thread(self):
        t = threading.Thread(target=self._daily_worker, daemon=True)
        t.start()

if __name__ == "__main__":
    App().mainloop()
