"""
Запускає всі команди, зберігає output як PNG файли (скріншоти терміналу).
Потребує: pip install Pillow
"""

import subprocess
import sys
import os
from PIL import Image, ImageDraw, ImageFont

SCREENSHOTS_DIR = "screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

BG_COLOR   = (30, 30, 30)
TEXT_COLOR = (204, 204, 204)
GREEN      = (80, 200, 120)
YELLOW     = (255, 220, 80)
TITLE_COLOR = (100, 180, 255)
FONT_SIZE  = 15
PADDING    = 20

def get_font(size=FONT_SIZE):
    for font_path in [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
    ]:
        try:
            return ImageFont.truetype(font_path, size)
        except:
            continue
    return ImageFont.load_default()

def text_to_png(title: str, text: str, filename: str):
    font = get_font()
    lines = text.split("\n")

    # Calculate image size
    dummy = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(dummy)
    line_h = draw.textbbox((0, 0), "A", font=font)[3] + 4
    max_w = max(draw.textbbox((0, 0), line, font=font)[2] for line in lines) if lines else 800
    width  = max(max_w + PADDING * 2, 800)
    height = line_h * len(lines) + PADDING * 2 + 30

    img  = Image.new("RGB", (width, height), BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Title bar
    draw.rectangle([0, 0, width, 28], fill=(50, 50, 50))
    draw.text((PADDING, 6), f"  {title}", font=get_font(13), fill=TITLE_COLOR)

    # Text
    y = 35
    for line in lines:
        color = TEXT_COLOR
        if line.strip().startswith("==="):
            color = (80, 80, 80)
        elif "ERROR" in line or "FAIL" in line:
            color = (220, 80, 80)
        elif "OK" in line or "owner" in line:
            color = GREEN
        elif "deadline" in line or "summary" in line:
            color = YELLOW
        draw.text((PADDING, y), line, font=font, fill=color)
        y += line_h

    path = os.path.join(SCREENSHOTS_DIR, filename)
    img.save(path)
    print(f"[OK] Saved: {path}")


def run_cmd(args):
    result = subprocess.run(
        [sys.executable] + args,
        capture_output=True,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
    stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
    return (stdout + stderr).strip()


def main():
    print("Generating screenshots...\n")

    jobs = [
        ("simple_result_ollama.png",  "SIMPLE MEETING — Ollama (Mistral)",       ["make_screenshots.py", "simple_ollama"]),
        ("simple_result_openai.png",  "SIMPLE MEETING — OpenAI (GPT-4o-mini)",   ["make_screenshots.py", "simple_openai"]),
        ("chaotic_result_ollama.png", "CHAOTIC STANDUP — Ollama (Mistral)",      ["make_screenshots.py", "chaotic_ollama"]),
        ("chaotic_result_openai.png", "CHAOTIC STANDUP — OpenAI (GPT-4o-mini)",  ["make_screenshots.py", "chaotic_openai"]),
        ("eval_table.png",            "EVALUATION TABLE — v9.0 | All datasets",  ["make_screenshots.py", "eval_table"]),
    ]

    for filename, title, args in jobs:
        print(f"Running: {' '.join(args)} ...")
        output = run_cmd(args)
        text_to_png(title, output, filename)

    print("\nDone! Screenshots saved to ./screenshots/")
    print("\nFor setup.png — run 'ollama serve' in a separate terminal and take screenshot manually.")


if __name__ == "__main__":
    main()
