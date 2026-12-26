"""Fruit Ninja controlled by your index finger, using OpenCV and MediaPipe."""
import argparse
import math
import random
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

import fruits
import ui
from sound import Sounds

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "hand_landmarker.task"
HIGHSCORE_PATH = BASE_DIR / "highscore.txt"

WIDTH, HEIGHT = 1280, 720
WINDOW = "Fruit Ninja CV"

# Physics values are "per tick". Ticks are tied to the clock, so the game
# runs at the same speed on fast and slow computers.
TICKS_PER_SECOND = 30      # raise for a faster game, lower for a slower one
GRAVITY = 0.8
SLICE_SPEED = 500          # minimum finger speed to cut, in pixels per second
TRAIL_SECONDS = 0.2        # how long the blade trail lasts
COMBO_WINDOW = 0.35        # max gap between cuts in one combo, in seconds
MAX_FRUITS = 6
START_LIVES = 3

class GameObject:
    def __init__(self, is_bomb=False):
        self.radius = random.randint(45, 60)
        self.x = random.randint(self.radius + 100, WIDTH - self.radius - 100)
        self.y = HEIGHT + self.radius
        # Arc towards the centre of the screen
        self.vx = (1 if self.x < WIDTH / 2 else -1) * random.uniform(2, 8)
        self.vy = random.uniform(-35, -27)
        self.is_bomb = is_bomb
        self.kind = "bomb" if is_bomb else random.choice(list(fruits.FRUITS))
        self.color = fruits.FRUITS.get(self.kind)    # juice colour
        self.angle = random.uniform(-25, 25)
        self.spin = random.uniform(-4, 4)            # degrees per tick
        self.is_cut = False
        self.cut_angle = 0.0
        self.pieces = []

    def update(self, ticks):
        self.angle += self.spin * ticks
        for body in self.pieces if self.is_cut else [self]:
            body.x += body.vx * ticks
            body.y += body.vy * ticks + 0.5 * GRAVITY * ticks * ticks
            body.vy += GRAVITY * ticks

    def cut(self, dx, dy):
        """Split into two halves that fly apart at right angles to the swipe."""
        self.is_cut = True
        self.cut_angle = math.degrees(math.atan2(dy, dx))
        self.angle = self.cut_angle
        self.spin = random.uniform(2, 5)
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length, dx / length
        self.pieces = [
            Piece(self.x + side * nx * 8, self.y + side * ny * 8,
                  self.vx + side * nx * 5, self.vy + side * ny * 5)
            for side in (1, -1)
        ]

    def is_offscreen(self):
        bodies = self.pieces if self.is_cut else [self]
        return all(b.y > HEIGHT + self.radius + 100 and b.vy > 0 for b in bodies)

    def draw(self, frame):
        if not self.is_cut:
            fruits.draw(frame, fruits.whole(self.kind), self.x, self.y,
                        self.radius, self.angle)
        elif self.kind != "bomb":
            swing = self.angle - self.cut_angle      # halves tumble apart
            for side, piece in enumerate(self.pieces):
                turn = self.cut_angle + (swing if side == 0 else -swing)
                fruits.draw(frame, fruits.half(self.kind, side), piece.x, piece.y,
                            self.radius, turn)
        else:
            centre = (int(self.x), int(self.y))      # explosion
            cv2.circle(frame, centre, self.radius * 2, (0, 140, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, centre, self.radius, (120, 240, 255), -1, cv2.LINE_AA)


class Piece:
    """Anything that moves freely: a fruit half or a drop of juice."""

    def __init__(self, x, y, vx, vy, color=None, life=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.color, self.life = color, life


def point_to_segment_distance(px, py, x1, y1, x2, y2):
    """Shortest distance from point (px, py) to segment (x1, y1)-(x2, y2)."""
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def load_high_score(path=HIGHSCORE_PATH):
    try:
        return int(path.read_text())
    except (OSError, ValueError):
        return 0


def save_high_score(score, path=HIGHSCORE_PATH):
    try:
        path.write_text(str(score))
    except OSError as e:
        print(f"Could not save high score: {e}")


class Game:
    """All game rules and state. Knows nothing about the camera."""

    def __init__(self, sounds, high_score=0):
        self.sounds = sounds
        self.high_score = high_score
        self.reset()

    def reset(self):
        self.score = 0
        self.lives = START_LIVES
        self.objects = []
        self.juice = []
        self.trail = deque()        # (x, y, time)
        self.clock = 0.0            # game time; stops while paused
        self.next_spawn = 1.0
        self.combo = 0
        self.last_cut = -10.0
        self.over = False
        self.new_best = False

    def step(self, dt, finger):
        """Advance the game by dt seconds. finger is (x, y) or None."""
        if self.over:
            return
        self.clock += dt
        ticks = dt * TICKS_PER_SECOND

        while self.trail and self.clock - self.trail[0][2] > TRAIL_SECONDS:
            self.trail.popleft()
        if finger:
            self.trail.append((*finger, self.clock))

        if self.clock >= self.next_spawn:
            self._spawn()

        for obj in self.objects:
            obj.update(ticks)
        for drop in self.juice:
            drop.x += drop.vx * ticks
            drop.y += drop.vy * ticks
            drop.vy += GRAVITY * ticks
            drop.life -= dt
        self.juice = [d for d in self.juice if d.life > 0]

        if finger:
            self._check_slices()

        remaining = []
        for obj in self.objects:
            if not obj.is_offscreen():
                remaining.append(obj)
            elif not obj.is_cut and not obj.is_bomb:
                self.lives = max(0, self.lives - 1)
                if self.lives == 0:
                    self._end()
        self.objects = remaining

    def _spawn(self):
        # Gets harder as the score grows
        level = min(self.score / 60, 1.0)
        whole = sum(not o.is_cut for o in self.objects)
        count = random.randint(1, 3) if random.random() > 0.5 else 1
        for _ in range(min(count, MAX_FRUITS - whole)):
            self.objects.append(GameObject(random.random() < 0.12 + 0.10 * level))
        self.next_spawn = self.clock + random.uniform(0.5, 2.0 - level)

    def _check_slices(self):
        """Test only the newest movement, so an old trail can't cut anything."""
        if len(self.trail) < 2:
            return
        (x1, y1, t1), (x2, y2, t2) = self.trail[-2], self.trail[-1]
        if t2 <= t1 or math.hypot(x2 - x1, y2 - y1) / (t2 - t1) < SLICE_SPEED:
            return
        for obj in self.objects:
            if obj.is_cut:
                continue
            if point_to_segment_distance(obj.x, obj.y, x1, y1, x2, y2) >= obj.radius:
                continue
            obj.cut(x2 - x1, y2 - y1)
            if obj.is_bomb:
                self.sounds.play("bomb")
                self._end()
                return
            self.sounds.play("slice")
            self._score_cut()
            self._splash(obj)

    def _score_cut(self):
        self.combo = self.combo + 1 if self.clock - self.last_cut <= COMBO_WINDOW else 1
        self.last_cut = self.clock
        # From the third fruit in a row, each one is worth double
        self.score += 2 if self.combo >= 3 else 1

    def _splash(self, obj):
        for _ in range(18):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(3, 14)
            self.juice.append(Piece(obj.x, obj.y, speed * math.cos(angle),
                                    speed * math.sin(angle), obj.color,
                                    random.uniform(0.2, 0.6)))

    def _end(self):
        if self.over:
            return
        self.over = True
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_best = True
            save_high_score(self.score)


START_BUTTON = ui.Button("START", WIDTH // 2, 470)
AGAIN_BUTTON = ui.Button("PLAY AGAIN", WIDTH // 2, 520, width=380)


def render_scene(frame, game, finger):
    """Juice, fruit and blade."""
    for drop in game.juice:
        cv2.circle(frame, (int(drop.x), int(drop.y)), 2 + int(drop.life * 9),
                   drop.color, -1, cv2.LINE_AA)
    for obj in game.objects:
        obj.draw(frame)

    points = [(x, y) for x, y, _ in game.trail]
    for i in range(1, len(points)):
        thickness = max(1, int(16 * i / len(points)))
        cv2.line(frame, points[i - 1], points[i], (255, 220, 190), thickness, cv2.LINE_AA)
        cv2.line(frame, points[i - 1], points[i], (255, 255, 255), max(1, thickness - 5),
                 cv2.LINE_AA)
    if finger:
        cv2.circle(frame, finger, 8, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(frame, finger, 15, (0, 255, 255), 2, cv2.LINE_AA)


def render_start(frame, game, mouse, finger):
    ui.dim(frame)
    for name, x, y, angle in (("watermelon", 190, 200, -15), ("apple", 1090, 190, 14),
                              ("orange", 170, 520, 10), ("strawberry", 1110, 510, -18),
                              ("kiwi", 330, 430, 20), ("lemon", 950, 425, -25)):
        bob = 8 * math.sin(time.monotonic() * 2 + x)
        fruits.draw(frame, fruits.whole(name), x, y + bob, 68, angle)
    ui.text(frame, "FRUIT NINJA", WIDTH // 2, 180, 124, ui.GOLD)
    ui.text(frame, "Slice with your finger. Dodge the bombs!", WIDTH // 2, 300, 38)
    START_BUTTON.draw(frame, mouse)
    ui.text(frame, "Click START or press S", WIDTH // 2, 575, 32)
    if game.high_score:
        ui.text(frame, f"Best score: {game.high_score}", WIDTH // 2, 632, 34, ui.GOLD)
    status = ("Hand detected - ready!", ui.GREEN) if finger else (
        "Show your hand to the camera", ui.CREAM)
    ui.text(frame, status[0], WIDTH // 2, 685, 28, status[1])
    if finger:
        cv2.circle(frame, finger, 15, (0, 255, 255), 3, cv2.LINE_AA)


def render_hud(frame, game):
    ui.panel(frame, 20, 18, 270, 142)
    fruits.draw(frame, fruits.whole("watermelon"), 72, 66, 30)
    ui.text(frame, str(game.score), 118, 68, 62, ui.GOLD, "left")
    ui.text(frame, f"BEST {max(game.score, game.high_score)}", 40, 118, 28, anchor="left")
    ui.panel(frame, WIDTH - 200, 18, WIDTH - 20, 88)
    for i in range(START_LIVES):
        ui.heart(frame, WIDTH - 160 + i * 50, 52, i < game.lives)


def render(frame, game, finger, state, mouse=(-1, -1), fps=None):
    """state is 'start', 'playing' or 'paused'."""
    if state == "start":
        render_start(frame, game, mouse, finger)
        return
    render_scene(frame, game, finger)

    if game.over:
        ui.dim(frame)
        ui.panel(frame, 340, 110, WIDTH - 340, 640, 0.7, 40)
        ui.text(frame, "GAME OVER", WIDTH // 2, 200, 100, ui.RED)
        ui.text(frame, "YOUR SCORE", WIDTH // 2, 285, 34)
        ui.text(frame, str(game.score), WIDTH // 2, 360, 100, ui.GOLD)
        best = "NEW BEST!" if game.new_best else f"Best: {game.high_score}"
        ui.text(frame, best, WIDTH // 2, 435, 36, ui.GREEN if game.new_best else ui.CREAM)
        AGAIN_BUTTON.draw(frame, mouse)
        ui.text(frame, "R to play again   ESC to quit", WIDTH // 2, 610, 26)
        return

    render_hud(frame, game)
    if state == "paused":
        ui.dim(frame)
        ui.text(frame, "PAUSED", WIDTH // 2, HEIGHT // 2 - 30, 100, ui.GOLD)
        ui.text(frame, "Press P to continue", WIDTH // 2, HEIGHT // 2 + 60, 36)
    else:
        if game.combo >= 3 and game.clock - game.last_cut < 0.8:
            ui.text(frame, f"COMBO x{game.combo}!", WIDTH // 2, 130, 76, ui.GOLD)
        if not finger:
            ui.text(frame, "Show your hand to the camera", WIDTH // 2, HEIGHT - 50, 34)
    if fps is not None:
        ui.text(frame, f"FPS {fps:.0f}", WIDTH - 30, HEIGHT - 30, 22, anchor="right")


def fit_to_window(frame):
    """Crop to 16:9 before resizing, so 4:3 webcams don't look stretched."""
    h, w = frame.shape[:2]
    target = WIDTH / HEIGHT
    if w / h > target:
        new_w = int(h * target)
        x = (w - new_w) // 2
        frame = frame[:, x:x + new_w]
    else:
        new_h = int(w / target)
        y = (h - new_h) // 2
        frame = frame[y:y + new_h]
    return cv2.resize(np.ascontiguousarray(frame), (WIDTH, HEIGHT))


def create_detector():
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.VIDEO,   # tracks between frames
        num_hands=1,
        min_hand_detection_confidence=0.4,
        min_hand_presence_confidence=0.4,
    )
    return mp, vision.HandLandmarker.create_from_options(options)


def find_index_tip(mp, detector, frame, timestamp_ms):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect_for_video(image, timestamp_ms)
    if not result.hand_landmarks:
        return None
    tip = result.hand_landmarks[0][8]            # landmark 8 = index fingertip
    return int(tip.x * WIDTH), int(tip.y * HEIGHT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="webcam index")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(f"Could not open camera {args.camera}. Try --camera 1.")

    mp, detector = create_detector()
    fruits.preload()
    sounds = Sounds()
    game = Game(sounds, load_high_score())
    state = "start"
    show_fps = False
    mouse, click = (-1, -1), None
    start = last = time.monotonic()
    last_ms = -1

    def on_mouse(event, x, y, flags, param):
        nonlocal mouse, click
        mouse = (x, y)
        if event == cv2.EVENT_LBUTTONDOWN:
            click = (x, y)

    cv2.namedWindow(WINDOW)
    cv2.setMouseCallback(WINDOW, on_mouse)
    print("S: start | P: pause | M: mute | F: show FPS | R: restart | ESC: quit")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Failed to grab a frame. Is the webcam still connected?")
                break
            frame = fit_to_window(cv2.flip(frame, 1))

            now = time.monotonic()
            dt, last = now - last, now

            finger = None
            if state != "paused" and not game.over:
                # MediaPipe needs timestamps that always increase
                last_ms = max(last_ms + 1, int((now - start) * 1000))
                finger = find_index_tip(mp, detector, frame, last_ms)
                if state == "playing":
                    game.step(min(dt, 0.1), finger)   # cap dt after a stall

            fps = 1 / dt if show_fps and dt > 0 else None
            render(frame, game, finger, state, mouse, fps)
            cv2.imshow(WINDOW, frame)

            key = cv2.waitKey(1) & 0xFF
            key = ord(chr(key).lower())
            if key == 27:
                break

            if state == "start":
                if key == ord("s") or (click and START_BUTTON.contains(click)):
                    game.reset()
                    state = "playing"
            elif game.over:
                if key in (ord("r"), ord("s")) or (click and AGAIN_BUTTON.contains(click)):
                    game.reset()
                    state = "playing"
            elif key == ord("p"):
                state = "paused" if state == "playing" else "playing"
                game.trail.clear()
            click = None

            if key == ord("m"):
                sounds.muted = not sounds.muted
            elif key == ord("f"):
                show_fps = not show_fps
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break                              # window closed with the X button
    finally:
        detector.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
