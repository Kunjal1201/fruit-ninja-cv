"""Fruit and bomb artwork, drawn in code so the project needs no image files.

Every sprite is a BGRA image with premultiplied alpha, drawn once at startup.
In sprite units the fruit's radius is 100 and the centre is (0, 0).
"""
import math
import random
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

SIZE = 320            # sprite width and height, in units
SS = 2                # supersampling, for smooth edges
RADIUS = 100

FRUITS = {            # name: juice colour (BGR)
    "apple": (60, 40, 220),
    "orange": (0, 150, 255),
    "watermelon": (60, 50, 230),
    "lemon": (40, 225, 255),
    "kiwi": (50, 190, 130),
    "strawberry": (60, 30, 225),
}


def _blank():
    return Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))


def _p(x, y):
    return ((x + SIZE / 2) * SS, (y + SIZE / 2) * SS)


def _oval(d, x, y, rx, ry, fill):
    d.ellipse([*_p(x - rx, y - ry), *_p(x + rx, y + ry)], fill=fill)


def _poly(d, points, fill):
    d.polygon([_p(x, y) for x, y in points], fill=fill)


def _line(d, points, fill, width):
    d.line([_p(x, y) for x, y in points], fill=fill, width=int(width * SS), joint="curve")


def _outline(name):
    """Points around the edge of a fruit."""
    points = []
    for i in range(120):
        a = 2 * math.pi * i / 120
        c, s = math.cos(a), math.sin(a)
        if name == "apple":
            dip = 0.17 * max(0, -s) ** 12 + 0.07 * max(0, s) ** 12
            r = 104 * (1 - dip)
            points.append((r * c * 1.03, r * s))
        elif name == "lemon":
            tip = 1 + 0.16 * abs(c) ** 14
            points.append((108 * c * tip, 86 * s))
        elif name == "watermelon":
            points.append((116 * c, 98 * s))
        elif name == "strawberry":
            width = 104 * (1 - 0.34 * max(0, s) ** 1.5)
            points.append((width * c, 108 * s + 4))
        else:
            points.append((101 * c, 101 * s))
    return points


def _mask(name, scale=1.0):
    mask = Image.new("L", (SIZE * SS, SIZE * SS), 0)
    _poly(ImageDraw.Draw(mask), [(x * scale, y * scale) for x, y in _outline(name)], 255)
    return mask


def _shade(image, mask):
    """Light from the top left, darker towards the bottom right."""
    a = np.asarray(image).astype(np.float32)
    axis = (np.arange(SIZE * SS) / SS - SIZE / 2) / RADIUS
    x, y = np.meshgrid(axis, axis)
    light = np.clip(1.25 - 0.36 * np.hypot(x + 0.35, y + 0.4), 0.55, 1.2)
    shine = 0.55 * np.exp(-(((x + 0.42) / 0.24) ** 2 + ((y + 0.45) / 0.17) ** 2))
    rgb = a[..., :3] * light[..., None]
    rgb += (255 - rgb) * shine[..., None]
    a[..., :3] = np.where(np.asarray(mask)[..., None] > 0, np.clip(rgb, 0, 255), a[..., :3])
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def _body(name, color):
    image = _blank()
    mask = _mask(name)
    image.paste(Image.new("RGBA", image.size, color), (0, 0), mask)
    return image, mask


def _leaf(d, x, y, length, angle):
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    side = [(t * length, math.sin(math.pi * t) * length * 0.28) for t in np.linspace(0, 1, 16)]
    shape = side + [(u, -v) for u, v in side[::-1]]
    _poly(d, [(x + u * ux - v * uy, y + u * uy + v * ux) for u, v in shape], (70, 165, 50, 255))
    _line(d, [(x, y), (x + ux * length * 0.8, y + uy * length * 0.8)], (40, 110, 30, 255), 3)


def _whole(name):
    rng = random.Random(name)

    def inside(limit):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()) * limit
        return r * math.cos(a), r * math.sin(a)

    colors = {"apple": (214, 32, 42), "orange": (255, 146, 12), "watermelon": (52, 148, 52),
              "lemon": (255, 221, 30), "kiwi": (137, 101, 52), "strawberry": (226, 28, 52)}
    image, mask = _body(name, colors[name])
    d = ImageDraw.Draw(image)

    if name == "watermelon":
        stripes = _blank()
        sd = ImageDraw.Draw(stripes)
        for offset in (-80, -40, 0, 40, 80):
            points = []
            for y in range(-105, 106, 7):
                bulge = math.sqrt(max(0.0, 1 - (y / 100) ** 2))
                points.append((offset * bulge * 1.2 + rng.uniform(-6, 6), y))
            _line(sd, points, (20, 86, 30, 255), 13)
        image.paste(stripes, (0, 0), Image.fromarray(
            np.minimum(np.asarray(mask), np.asarray(stripes)[..., 3])))
    elif name in ("orange", "lemon"):
        dot = (222, 112, 0, 255) if name == "orange" else (225, 180, 0, 255)
        for _ in range(170):
            _oval(d, *inside(80), 1.8, 1.8, dot)
    elif name == "kiwi":
        for _ in range(450):
            x, y = inside(94)
            tone = rng.choice([(96, 68, 34, 255), (180, 145, 88, 255)])
            _line(d, [(x, y), (x + rng.uniform(-4, 4), y + rng.uniform(2, 7))], tone, 1.6)
    elif name == "strawberry":
        for row, y in enumerate(range(-55, 90, 27)):
            for x in range(-84 + (row % 2) * 14, 90, 29):
                if abs(x) < 82 - max(0, y) * 0.55:
                    _oval(d, x, y, 3.5, 5, (255, 222, 90, 255))

    image = _shade(image, mask)
    d = ImageDraw.Draw(image)
    stem = (105, 70, 30, 255)
    if name == "apple":
        _line(d, [(0, -78), (2, -100), (12, -122)], stem, 9)
        _leaf(d, 6, -103, 62, -18)
    elif name == "orange":
        _oval(d, 0, -88, 9, 6, (90, 120, 30, 255))
        _leaf(d, 0, -92, 56, -28)
    elif name == "lemon":
        _leaf(d, -4, -78, 55, -52)
    elif name == "watermelon":
        _line(d, [(0, -94), (6, -110), (18, -116)], (90, 120, 40, 255), 8)
    elif name == "strawberry":
        for angle in (-175, -140, -110, -75, -40, -5):
            _leaf(d, 0, -96, 52, angle)
        _line(d, [(0, -96), (4, -126)], (60, 130, 40, 255), 8)
    return image


def _inside(name):
    """The cut face of a fruit."""
    rings = {
        "apple": [((188, 24, 36), 1.0), ((255, 243, 205), 0.9)],
        "orange": [((255, 140, 8), 1.0), ((255, 232, 190), 0.9), ((255, 168, 28), 0.82)],
        "watermelon": [((40, 120, 44), 1.0), ((226, 245, 196), 0.9), ((236, 46, 66), 0.8)],
        "lemon": [((250, 205, 10), 1.0), ((255, 250, 212), 0.9), ((255, 232, 70), 0.8)],
        "kiwi": [((128, 94, 48), 1.0), ((134, 190, 46), 0.92), ((186, 220, 90), 0.62)],
        "strawberry": [((214, 24, 48), 1.0), ((244, 92, 100), 0.82), ((255, 196, 196), 0.45)],
    }[name]
    image = _blank()
    for color, scale in rings:
        image.paste(Image.new("RGBA", image.size, color), (0, 0), _mask(name, scale))
    d = ImageDraw.Draw(image)

    def around(count, radius, start=0.0):
        for i in range(count):
            a = start + 2 * math.pi * i / count
            yield radius * math.cos(a), radius * math.sin(a), a

    if name in ("orange", "lemon"):
        pale = (255, 238, 200, 255) if name == "orange" else (255, 251, 220, 255)
        for x, y, _ in around(10, 82, 0.15):
            _line(d, [(0, 0), (x, y * (0.85 if name == "lemon" else 1))], pale, 6)
        _oval(d, 0, 0, 13, 13, pale)
    elif name == "apple":
        _oval(d, 0, 0, 22, 40, (240, 216, 160, 255))
        for side in (-1, 1):
            _oval(d, side * 13, 4, 7, 13, (92, 48, 20, 255))
    elif name == "watermelon":
        for x, y, a in around(11, 54, 0.3):
            _oval(d, x * 1.15, y, 6, 8, (40, 20, 20, 255))
        for x, y, _ in around(5, 24, 0.1):
            _oval(d, x, y, 5, 7, (40, 20, 20, 255))
    elif name == "kiwi":
        _oval(d, 0, 0, 26, 26, (244, 244, 208, 255))
        for x, y, a in around(22, 42):
            _line(d, [(x * 0.62, y * 0.62), (x * 0.9, y * 0.9)], (238, 244, 190, 255), 3)
            _oval(d, x, y, 4.5, 4.5, (30, 28, 20, 255))
    elif name == "strawberry":
        for x, y, _ in around(12, 62, 0.2):
            _line(d, [(x * 0.35, y * 0.35), (x, y)], (255, 170, 172, 255), 5)
    return image


def _bomb():
    image = _blank()
    d = ImageDraw.Draw(image)
    mask = Image.new("L", image.size, 0)
    _oval(ImageDraw.Draw(mask), 0, 6, 96, 96, 255)
    image.paste(Image.new("RGBA", image.size, (52, 54, 66)), (0, 0), mask)
    image = _shade(image, mask)
    d = ImageDraw.Draw(image)
    _poly(d, [(14, -100), (52, -86), (40, -62), (2, -76)], (98, 100, 114, 255))
    _line(d, [(32, -88), (48, -116), (76, -124)], (190, 150, 95, 255), 9)
    for i in range(12):
        a = 2 * math.pi * i / 12
        r = 34 if i % 2 else 22
        _line(d, [(78, -122), (78 + r * math.cos(a), -122 + r * math.sin(a))],
              (255, 170, 20, 255), 6)
    _oval(d, 78, -122, 13, 13, (255, 240, 130, 255))
    for angle in (45, -45):                      # red warning cross
        a = math.radians(angle)
        dx, dy = 36 * math.cos(a), 36 * math.sin(a)
        _line(d, [(-dx, 14 - dy), (dx, 14 + dy)], (230, 40, 40, 255), 15)
    return image


def _to_array(image):
    """PIL RGBA to premultiplied BGRA at 1 pixel per unit."""
    a = np.asarray(image).astype(np.float32)[..., [2, 1, 0, 3]].copy()
    a[..., :3] *= a[..., 3:] / 255
    a = cv2.resize(a, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


@lru_cache(maxsize=None)
def whole(name):
    return _to_array(_bomb() if name == "bomb" else _whole(name))


@lru_cache(maxsize=None)
def half(name, side):
    """Bottom (side=0) or top (side=1) half of the cut face."""
    sprite = _to_array(_inside(name))
    if side == 0:
        sprite[: SIZE // 2] = 0
    else:
        sprite[SIZE // 2:] = 0
    return sprite


def preload():
    """Draw everything up front so there is no stutter during play."""
    whole("bomb")
    for name in FRUITS:
        whole(name)
        half(name, 0)
        half(name, 1)


def blend(frame, sprite, x, y):
    """Paste a premultiplied BGRA sprite centred on (x, y), clipped to the frame."""
    h, w = sprite.shape[:2]
    left, top = int(x - w / 2), int(y - h / 2)
    x1, y1 = max(left, 0), max(top, 0)
    x2, y2 = min(left + w, frame.shape[1]), min(top + h, frame.shape[0])
    if x1 >= x2 or y1 >= y2:
        return
    part = sprite[y1 - top:y2 - top, x1 - left:x2 - left]
    roi = frame[y1:y2, x1:x2]
    keep = 1 - part[..., 3:].astype(np.float32) / 255
    roi[:] = np.clip(roi * keep + part[..., :3], 0, 255).astype(np.uint8)


def draw(frame, sprite, x, y, radius, angle=0.0):
    """Draw a sprite at the given size, rotated clockwise by angle degrees."""
    scale = radius / RADIUS
    out = int(SIZE * scale) + 2
    matrix = cv2.getRotationMatrix2D((SIZE / 2, SIZE / 2), -angle, scale)
    matrix[:, 2] += out / 2 - SIZE / 2
    blend(frame, cv2.warpAffine(sprite, matrix, (out, out), flags=cv2.INTER_LINEAR), x, y)
