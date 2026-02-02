import os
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
