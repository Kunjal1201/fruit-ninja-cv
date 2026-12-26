"""Text, panels, buttons and icons."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from fruits import blend

FONT_PATH = Path(__file__).resolve().parent / "assets" / "LuckiestGuy.ttf"

WHITE = (255, 255, 255)
CREAM = ((255, 250, 225), (255, 214, 140))     # top and bottom colours (RGB)
GOLD = ((255, 240, 90), (255, 140, 0))
RED = ((255, 120, 90), (205, 20, 30))
GREEN = ((190, 255, 110), (60, 170, 30))


@lru_cache(maxsize=256)
def _label(message, size, colors):
    """Render outlined gradient text with a drop shadow, and cache it."""
    font = ImageFont.truetype(str(FONT_PATH), size)
    edge = max(2, size // 14)
    drop = max(2, size // 12)
    box = font.getbbox(message, stroke_width=edge)
    w, h = box[2] - box[0] + drop, box[3] - box[1] + drop
    origin = (-box[0], -box[1])

    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.text((origin[0] + drop, origin[1] + drop), message, font=font, fill=(0, 0, 0, 120),
           stroke_width=edge, stroke_fill=(0, 0, 0, 120))
    d.text(origin, message, font=font, fill=(60, 25, 10, 255),
           stroke_width=edge, stroke_fill=(60, 25, 10, 255))

    letters = Image.new("L", (w, h), 0)
    ImageDraw.Draw(letters).text(origin, message, font=font, fill=255)
    top, bottom = np.array(colors[0], float), np.array(colors[1], float)
    mix = np.linspace(0, 1, h)[:, None, None]
    gradient = np.broadcast_to(top + (bottom - top) * mix, (h, w, 3)).astype(np.uint8)
    image.paste(Image.fromarray(np.ascontiguousarray(gradient)).convert("RGBA"), (0, 0), letters)

    a = np.asarray(image).astype(np.float32)[..., [2, 1, 0, 3]].copy()
    a[..., :3] *= a[..., 3:] / 255
    return a.astype(np.uint8)


def text(frame, message, x, y, size, colors=CREAM, anchor="centre"):
    """Draw text vertically centred on y. anchor: 'left', 'centre' or 'right'."""
    sprite = _label(message, size, colors)
    half_width = sprite.shape[1] / 2
    x += {"left": half_width, "centre": 0, "right": -half_width}[anchor]
    blend(frame, sprite, x, y)


def panel(frame, x1, y1, x2, y2, alpha=0.5, radius=24, color=(30, 18, 12)):
    """Translucent rounded rectangle."""
    roi = frame[y1:y2, x1:x2]
    h, w = roi.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    cv2.rectangle(mask, (radius, 0), (w - radius, h), 255, -1)
    cv2.rectangle(mask, (0, radius), (w, h - radius), 255, -1)
    for cx in (radius, w - radius - 1):
        for cy in (radius, h - radius - 1):
            cv2.circle(mask, (cx, cy), radius, 255, -1, cv2.LINE_AA)
    a = mask[..., None].astype(np.float32) / 255 * alpha
    roi[:] = (roi * (1 - a) + np.array(color, np.float32) * a).astype(np.uint8)


def dim(frame, amount=0.45):
    cv2.convertScaleAbs(frame, dst=frame, alpha=1 - amount)


class Button:
    def __init__(self, label, cx, cy, width=300, height=96):
        self.label = label
        self.x1, self.y1 = cx - width // 2, cy - height // 2
        self.x2, self.y2 = cx + width // 2, cy + height // 2

    def contains(self, point):
        x, y = point
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2

    def draw(self, frame, mouse):
        hover = self.contains(mouse)
        grow = 6 if hover else 0
        x1, y1, x2, y2 = self.x1 - grow, self.y1 - grow, self.x2 + grow, self.y2 + grow
        panel(frame, x1, y1 + 8, x2, y2 + 8, 0.6, 36)                      # shadow
        panel(frame, x1, y1, x2, y2, 1, 36, (210, 245, 255))               # border
        panel(frame, x1 + 5, y1 + 5, x2 - 5, y2 - 5, 1, 32,
              (60, 190, 70) if hover else (45, 160, 50))
        text(frame, self.label, (x1 + x2) // 2, (y1 + y2) // 2 + 4, 58)


def heart(frame, x, y, filled):
    t = np.linspace(0, 2 * np.pi, 60)
    px = x + 1.25 * 16 * np.sin(t) ** 3
    py = y - 1.25 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    shape = np.stack([px, py], axis=1).astype(np.int32)
    cv2.fillPoly(frame, [shape], (60, 50, 235) if filled else (80, 70, 70), cv2.LINE_AA)
    cv2.polylines(frame, [shape], True, WHITE, 2, cv2.LINE_AA)
