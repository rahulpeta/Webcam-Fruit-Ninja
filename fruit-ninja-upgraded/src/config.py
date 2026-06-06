"""Shared configuration flags for the Fruit Ninja style webcam game."""
from pathlib import Path

# Camera and window config
CAMERA_INDEX = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
WINDOW_NAME = "AI Fruit Ninja"
TARGET_FPS = 60

# Gameplay tuning - MID difficulty
INITIAL_SPAWN_INTERVAL = 1.6    # more time between fruit at the start
MIN_SPAWN_INTERVAL = 0.55       # never gets too hectic at high levels
SPAWN_ACCELERATION = 0.008      # very slow ramp-up
GRAVITY = 1350.0                # fruit floats up slower = easier to react
FRUIT_MIN_RADIUS = 48           # bigger fruit = easier to hit
FRUIT_MAX_RADIUS = 90           # bigger fruit = easier to hit
MIN_THROW_SPEED = 900           # slower throws
MAX_THROW_SPEED = 1200          # slower throws
SLICE_SPEED_THRESHOLD = 500     # much more forgiving slice detection
STARTING_LIVES = 5              # extra buffer to learn
BOMB_INSTANT_FAIL = False       # Bomb costs 1 life instead of instant death
COMBO_WINDOW = 1.5              # wider combo window
MAX_COMBO = 5.0
TRAIL_HISTORY = 26              # longer trail for easier tracking

# Wave system
WAVE_FRUIT_COUNT = 6            # fewer fruit per wave
WAVE_BREAK_SECONDS = 2.5        # longer rest between waves
WAVE_MULTI_SPAWN_CHANCE = 0.15  # less double-spawning

# Powerups
FREEZE_DURATION = 4.0           # longer freeze
FREEZE_SPEED_FACTOR = 0.20      # fruit slows down more
GOLDEN_FRUIT_CHANCE = 0.06      # more golden fruit
GOLDEN_FRUIT_MULTIPLIER = 3.0
EXTRA_LIFE_SCORE = 80           # earn +1 life more often

# Asset handling
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = PROJECT_ROOT / "assets"

# Fruit catalog: (sprite name, size scale, score value)
FRUIT_CATALOG = [
    ("apple.png",       0.85, 11),
    ("banana.png",      0.95, 10),
    ("grapes.png",      0.85, 12),
    ("watermelon.png",  1.25, 15),
    ("strawberry.png",  0.80, 13),
    ("pineapple.png",   1.35, 16),
    ("orange.png",      0.90,  9),
    ("peach.png",       0.95, 12),
    ("cherries.png",    0.75, 11),
    ("mango.png",       1.00, 14),
    ("kiwi.png",        0.80, 11),
    ("pear.png",        0.95, 10),
    ("lemon.png",       0.85,  9),
    ("melon.png",       1.15, 14),
    ("blueberries.png", 0.75, 13),
]

BOMB_PROBABILITY_BASE = 0.04
BOMB_PROBABILITY_GAIN = 0.0015
BOMB_PROBABILITY_CAP  = 0.18

# Slice animation colours (BGR)
FRUIT_SLICE_COLORS = {
    "apple.png":       (50, 60, 200),
    "banana.png":      (0, 200, 240),
    "grapes.png":      (180, 30, 120),
    "watermelon.png":  (30, 200, 80),
    "strawberry.png":  (40, 50, 220),
    "pineapple.png":   (0, 200, 220),
    "orange.png":      (0, 140, 255),
    "peach.png":       (130, 170, 255),
    "cherries.png":    (40, 30, 190),
    "mango.png":       (0, 190, 255),
    "kiwi.png":        (40, 180, 80),
    "pear.png":        (80, 200, 100),
    "lemon.png":       (0, 220, 240),
    "melon.png":       (60, 200, 120),
    "blueberries.png": (200, 60, 60),
}
