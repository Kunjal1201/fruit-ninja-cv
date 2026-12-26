# Fruit Ninja CV – Hand Gesture Controlled Game

A computer vision-based Fruit Ninja game that lets you slice fruits using your **index finger as a virtual blade**! Built using Python, OpenCV, and MediaPipe, the game uses real-time hand tracking to detect finger movements and translate them into slicing actions.

No mouse or keyboard is needed to slice fruits – just your hand and a webcam!

## Features

- **Real-Time Hand Tracking:** Detects and tracks the index fingertip using MediaPipe.
- **Gesture-Based Slicing:** Slice fruits by moving your index finger quickly across the screen.
- **Interactive Gameplay:** Includes a start screen, pause screen, and game-over screen.
- **Multiple Fruits:** Six different fruits – Apple, Orange, Watermelon, Lemon, Kiwi, and Strawberry.
- **Fruit Slicing Animation:** Fruits split into two halves along the direction of your swipe.
- **Bomb Detection:** Avoid bombs! Slicing one immediately ends the game.
- **Combo Scoring:** Earn bonus points by slicing three or more fruits in quick succession.
- **Lives System:** Start with three lives. Missing fruits costs a life.
- **High Score Tracking:** Automatically saves your best score.
- **Sound Effects:** Audio feedback for slicing fruits and hitting bombs.
- **Increasing Difficulty:** Gameplay becomes progressively challenging as your score increases.
- **Pause and Mute:** Control the game experience using keyboard shortcuts.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language and game logic |
| OpenCV | Webcam access, image processing, and game rendering |
| MediaPipe | Real-time hand landmark detection and tracking |
| NumPy | Numerical operations and image processing |
| Pillow (PIL) | Drawing fruit graphics and custom text |
| Pytest | Testing game mechanics and functionality |

### File Description

- `game.py` – Main game logic, hand tracking, collision detection, scoring, and gameplay management.
- `ui.py` – Handles game screens, buttons, text, panels, and visual elements.
- `fruits.py` – Generates fruit and bomb graphics, slicing animations, and juice effects programmatically.
- `sound.py` – Generates and plays game sound effects.
- `hand_landmarker.task` – Pre-trained MediaPipe hand landmark detection model.
- `tests/test_game.py` – Contains automated tests for game mechanics.
- `requirements.txt` – Lists the Python dependencies required to run the project.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/fruit-ninja-cv.git
```

### 2. Navigate to the Project Directory

```bash
cd fruit-ninja-cv
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

**Windows:**
```bash
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Game

```bash
python game.py
```

Make sure your webcam is connected and accessible.

If your system has multiple cameras, specify the camera index:

```bash
python game.py --camera 1
```

## Game Controls

| Action | Control |
|---|---|
| Start Game | Click START or press `S` |
| Slice Fruits | Move your index finger quickly |
| Pause / Resume | `P` |
| Mute / Unmute | `M` |
| Show / Hide FPS | `F` |
| Restart Game | `R` |
| Quit Game | `ESC` |

## How It Works

The project combines computer vision, hand landmark detection, and game physics to create an interactive gaming experience.

**1. Webcam Capture**

OpenCV captures live video frames from the webcam and mirrors them for a natural interaction experience.

**2. Hand Detection**

MediaPipe Hand Landmarker detects hand landmarks and identifies the index fingertip (landmark 8).

**3. Finger Movement Tracking**

The application tracks the fingertip position across consecutive frames and calculates its movement speed.

**4. Gesture Recognition**

When the index finger moves faster than the minimum slicing speed, the movement is treated as a slicing gesture.

**5. Collision Detection**

The game checks whether the finger's movement path intersects with any fruit using point-to-line-segment distance calculations.

**6. Game Mechanics**

- Fruits split into two animated halves when sliced.
- Juice particles appear as visual effects.
- Successful slices increase the score.
- Consecutive slices generate combo bonuses.
- Bomb collisions trigger a game-over state.
- Missing fruits reduces the available lives.

## Running Tests

The project includes automated tests using Pytest to verify important game mechanics.

Install Pytest:

```bash
pip install pytest
```

Run the test suite:

```bash
pytest
```

Tests cover:
- Distance calculation between a point and a line segment.
- Fruit slicing through fast finger movements.
- Prevention of slicing through slow movements.
- Tracking-gap handling.
- Bomb collision and game-over conditions.
- Life reduction when fruits are missed.
- Frame-rate-independent physics.
- High-score saving and loading.

## Future Enhancements

Some possible improvements for future versions:

- Multiplayer gameplay.
- Multiple difficulty modes.
- Leaderboard with player profiles.
- Additional fruit types and special power-ups.
- Improved gesture recognition.
- More interactive game environments.

## Disclaimer

This is an independent, fan-made learning project inspired by the Fruit Ninja gameplay concept. It is not affiliated with or endorsed by the official Fruit Ninja game or its creators.

---
