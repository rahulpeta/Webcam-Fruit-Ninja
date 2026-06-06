"""Run the webcam-powered Fruit Ninja experience — upgraded edition."""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Tuple

import cv2
import numpy as np

from . import config
from .asset_utils import AssetManager
from .game_objects import Fruit, Splash, spawn_fruit
from .hand_tracker import HandLandmark, HandTracker
from .ui_overlay import (
    draw_centered_banner, draw_freeze_bar, draw_lives,
    draw_score_panel, draw_trail, overlay_sprite,
)


@dataclass
class FloatingText:
    text: str
    position: np.ndarray
    color: Tuple[int, int, int]
    born_at: float
    duration: float = 1.0
    scale: float = 1.1

    def alpha(self, now: float) -> float:
        progress = (now - self.born_at) / self.duration
        return max(0.0, 1.0 - progress)


class FruitNinjaApp:
    def __init__(self) -> None:
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS,          config.TARGET_FPS)

        self.hand_tracker = HandTracker()
        self.assets = AssetManager()
        self.rng = np.random.default_rng()

        self.fruits: List[Fruit] = []
        self.splashes: List[Splash] = []
        # Per-hand trail history: list of deques
        self.finger_histories: List[Deque[Tuple[int, int, float]]] = [
            deque(maxlen=config.TRAIL_HISTORY),
            deque(maxlen=config.TRAIL_HISTORY),
        ]

        self.last_frame_time = time.perf_counter()
        self.last_spawn_time = self.last_frame_time

        self.score = 0
        self.best_score = 0
        self.combo = 1.0
        self.combo_chain = 0
        self.last_slice_time = 0.0
        self.lives = config.STARTING_LIVES
        self.game_over = False
        self.popups: List[FloatingText] = []

        # Wave / difficulty
        self.wave = 1
        self.wave_spawned = 0
        self.in_wave_break = False
        self.wave_break_until = 0.0
        self.level_shown_for = -1

        # Freeze powerup
        self.freeze_active = False
        self.freeze_until = 0.0

        # Extra-life milestone tracking
        self._last_life_milestone = 0

    # ── main loop ────────────────────────────────────────────────────────────

    def run(self) -> None:
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            now = time.perf_counter()
            dt = min(now - self.last_frame_time, 1 / 30)
            self.last_frame_time = now

            landmarks = self.hand_tracker.locate_index_fingers(frame)
            self._update_finger_paths(landmarks, now)

            if not self.game_over:
                self._check_freeze(now)
                self._spawn_if_needed(now, frame.shape[1], frame.shape[0])
                self._update_fruits(dt, now, frame.shape[1], frame.shape[0])
                self._detect_slices(now)
                self._check_life_milestone(now)

            self._render_scene(frame, landmarks, now)
            cv2.imshow(config.WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("r") and self.game_over:
                self._reset_state()

        self._cleanup()

    # ── state management ─────────────────────────────────────────────────────

    def _reset_state(self) -> None:
        self.fruits.clear()
        self.splashes.clear()
        for h in self.finger_histories:
            h.clear()
        self.score = 0
        self.combo = 1.0
        self.combo_chain = 0
        self.last_slice_time = 0.0
        self.lives = config.STARTING_LIVES
        self.game_over = False
        now = time.perf_counter()
        self.last_spawn_time = now
        self.popups.clear()
        self.wave = 1
        self.wave_spawned = 0
        self.in_wave_break = False
        self.wave_break_until = now
        self.level_shown_for = -1
        self.freeze_active = False
        self._last_life_milestone = 0

    def _cleanup(self) -> None:
        self.cap.release()
        cv2.destroyAllWindows()
        self.hand_tracker.close()

    # ── update helpers ────────────────────────────────────────────────────────

    def _check_freeze(self, now: float) -> None:
        if self.freeze_active and now >= self.freeze_until:
            self.freeze_active = False

    def _check_life_milestone(self, now: float) -> None:
        milestone = (self.score // config.EXTRA_LIFE_SCORE)
        if milestone > self._last_life_milestone:
            self._last_life_milestone = milestone
            self.lives += 1
            self.popups.append(FloatingText(
                "+1 LIFE!", np.array([640, 360], dtype=np.float32),
                (100, 255, 100), now, duration=1.8, scale=1.5,
            ))

    def _spawn_if_needed(self, now: float, width: int, height: int) -> None:
        # Wave break
        if self.in_wave_break:
            if now >= self.wave_break_until:
                self.in_wave_break = False
                self.wave += 1
                self.wave_spawned = 0
                # Show wave banner
                self.popups.append(FloatingText(
                    f"WAVE {self.wave}!", np.array([640, 320], dtype=np.float32),
                    (255, 220, 50), now, duration=2.0, scale=1.8,
                ))
            return

        # How many fruits per wave scales with wave number
        fruits_this_wave = config.WAVE_FRUIT_COUNT + (self.wave - 1) * 2

        if self.wave_spawned >= fruits_this_wave:
            # Wait until all current fruits are gone before break
            if not self.fruits:
                self.in_wave_break = True
                self.wave_break_until = now + config.WAVE_BREAK_SECONDS
            return

        interval = max(
            config.MIN_SPAWN_INTERVAL,
            config.INITIAL_SPAWN_INTERVAL - self.score * config.SPAWN_ACCELERATION,
        )
        while now - self.last_spawn_time >= interval and self.wave_spawned < fruits_this_wave:
            self.fruits.append(spawn_fruit(width, height, self.score, self.rng, now))
            self.wave_spawned += 1
            self.last_spawn_time += interval
            # Occasionally launch a buddy fruit right after
            if self.rng.random() < config.WAVE_MULTI_SPAWN_CHANCE and self.wave_spawned < fruits_this_wave:
                self.fruits.append(spawn_fruit(width, height, self.score, self.rng, now))
                self.wave_spawned += 1

    def _update_fruits(self, dt: float, now: float,
                       width: int, height: int) -> None:
        speed_factor = config.FREEZE_SPEED_FACTOR if self.freeze_active else 1.0
        for fruit in self.fruits:
            if fruit.sliced_at is None:
                # Apply gravity & move
                fruit.velocity[1] += config.GRAVITY * dt * speed_factor
                fruit.position += fruit.velocity * dt * speed_factor
            else:
                # Animate halves
                for hf in fruit.halves:
                    hf["vel"][1] += config.GRAVITY * dt * speed_factor
                    hf["pos"] += hf["vel"] * dt * speed_factor
                    hf["angle"] += hf["spin"] * dt
            # Removal
            if fruit.sliced_at and now - fruit.sliced_at > 0.55:
                fruit.removed = True
            elif fruit.sliced_at is None and fruit.position[1] - fruit.radius > height + fruit.radius:
                fruit.removed = True
                if not fruit.is_bomb() and not fruit.is_freeze():
                    self._register_miss()
        self.fruits = [f for f in self.fruits if not f.removed]
        self._prune_splashes(now)
        self._prune_popups(now)

    def _register_miss(self) -> None:
        self.lives -= 1
        self.combo = 1.0
        self.combo_chain = 0
        if self.lives <= 0:
            self.game_over = True

    def _detect_slices(self, now: float) -> None:
        for history_dq in self.finger_histories:
            if len(history_dq) < 2:
                continue
            history = list(history_dq)
            for fruit in self.fruits:
                if fruit.sliced_at is not None:
                    continue
                for i in range(len(history) - 1):
                    x1, y1, t1 = history[i]
                    x2, y2, t2 = history[i + 1]
                    dt = t2 - t1
                    if dt <= 0:
                        continue
                    speed = np.linalg.norm([x2 - x1, y2 - y1]) / dt
                    if speed < config.SLICE_SPEED_THRESHOLD:
                        continue
                    distance = _distance_point_to_segment(
                        fruit.position,
                        np.array([x1, y1], dtype=np.float32),
                        np.array([x2, y2], dtype=np.float32),
                    )
                    if distance <= fruit.radius * 0.9:
                        self._slice_fruit(fruit, now)
                        break

    def _slice_fruit(self, fruit: Fruit, timestamp: float) -> None:
        fruit.mark_sliced(timestamp)

        if fruit.is_freeze():
            # Activate freeze powerup
            self.freeze_active = True
            self.freeze_until = timestamp + config.FREEZE_DURATION
            self.splashes.append(Splash(
                tuple(fruit.position.astype(int)), (255, 160, 0), timestamp, 0.6
            ))
            self.popups.append(FloatingText(
                "FREEZE!", fruit.position.copy(), (255, 200, 0), timestamp, 1.5, 1.4
            ))
            return

        color = (0, 255, 0) if not fruit.is_bomb() else (0, 0, 255)
        self.splashes.append(
            Splash(tuple(fruit.position.astype(int)), color, timestamp)
        )

        if fruit.is_bomb():
            self.popups.append(FloatingText(
                "BOMB! -1 LIFE", fruit.position.copy(), (0, 0, 255), timestamp, 1.3
            ))
            self.combo = 1.0
            self.combo_chain = 0
            self.lives = max(0, self.lives - 1)
            if self.lives <= 0:
                self.game_over = True
            return

        # Normal fruit
        if timestamp - self.last_slice_time < config.COMBO_WINDOW:
            self.combo = min(config.MAX_COMBO, self.combo + 0.35)
            self.combo_chain += 1
        else:
            self.combo = 1.0
            self.combo_chain = 1
        self.last_slice_time = timestamp

        multiplier = config.GOLDEN_FRUIT_MULTIPLIER if fruit.is_golden else 1.0
        points = int(fruit.value * self.combo * multiplier)
        self.score += points
        self.best_score = max(self.best_score, self.score)

        popup_color = (0, 215, 255) if fruit.is_golden else (255, 215, 0)
        label = f"+{points} GOLDEN!" if fruit.is_golden else f"+{points}"
        self.popups.append(FloatingText(
            label, fruit.position.copy(), popup_color, timestamp, 1.0,
            scale=1.5 if fruit.is_golden else 1.1,
        ))

        if self.combo_chain >= 3:
            self.popups.append(FloatingText(
                f"{self.combo_chain}x COMBO!",
                fruit.position.copy() - np.array([0, 60]),
                (255, 140, 30), timestamp, 1.3, scale=1.3,
            ))

    # ── finger path management ─────────────────────────────────────────────

    def _update_finger_paths(self, landmarks: list, timestamp: float) -> None:
        for i, history in enumerate(self.finger_histories):
            if i < len(landmarks):
                x, y = landmarks[i].point
                history.append((x, y, timestamp))
            else:
                history.clear()

    def _prune_splashes(self, now: float) -> None:
        self.splashes = [s for s in self.splashes if s.alpha(now) > 0.05]

    def _prune_popups(self, now: float) -> None:
        self.popups = [p for p in self.popups if p.alpha(now) > 0.05]

    # ── rendering ─────────────────────────────────────────────────────────

    def _render_scene(self, frame, landmarks: list, now: float) -> None:
        for fruit in self.fruits:
            sprite = self.assets.get(fruit.sprite_name)
            scale = (fruit.radius * 2) / sprite.shape[0]

            if fruit.sliced_at is None:
                # Normal render; golden gets yellow tint
                tint = (80, 255, 255) if fruit.is_golden else None
                overlay_sprite(frame, sprite, tuple(fruit.position.astype(int)), scale, tint)
                if fruit.is_bomb():
                    cv2.circle(frame, tuple(fruit.position.astype(int)),
                               int(fruit.radius * 1.1), (0, 0, 255), 2)
                elif fruit.is_freeze():
                    cv2.circle(frame, tuple(fruit.position.astype(int)),
                               int(fruit.radius * 1.1), (255, 180, 0), 2)
                    cv2.putText(frame, "FREEZE", (
                        int(fruit.position[0]) - 28, int(fruit.position[1]) - int(fruit.radius) - 8),
                        cv2.FONT_HERSHEY_DUPLEX, 0.45, (255, 200, 0), 1, cv2.LINE_AA)
                elif fruit.is_golden:
                    # Pulsing glow ring
                    pulse = int(4 + 3 * abs(np.sin(now * 6)))
                    cv2.circle(frame, tuple(fruit.position.astype(int)),
                               int(fruit.radius * 1.15), (0, 215, 255), pulse)
            else:
                # Draw two spinning halves
                half_sprite = sprite
                h_scale = scale * 0.55
                for hf in fruit.halves:
                    pos = tuple(hf["pos"].astype(int))
                    # Rotate sprite
                    cx_s, cy_s = half_sprite.shape[1] // 2, half_sprite.shape[0] // 2
                    M = cv2.getRotationMatrix2D((cx_s, cy_s), hf["angle"], h_scale)
                    rotated = cv2.warpAffine(
                        half_sprite, M,
                        (half_sprite.shape[1], half_sprite.shape[0]),
                        flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0),
                    )
                    overlay_sprite(frame, rotated, pos, 1.0)

        # Trails for each hand
        for history in self.finger_histories:
            points = [(x, y) for x, y, _ in history]
            draw_trail(frame, points)

        # Splashes
        for splash in self.splashes:
            alpha = splash.alpha(now)
            if alpha <= 0:
                continue
            radius = int(85 * alpha + 12)
            cv2.circle(frame, splash.position, radius, splash.color, thickness=6)

        self._render_popups(frame, now)

        level = 1 + self.score // 40
        draw_score_panel(frame, self.score, self.best_score, level,
                         self.combo, frozen=self.freeze_active)
        draw_lives(frame, self.lives, self.assets.get("life.png"))

        # Fingertip cursors
        cursor_colors = [(255, 255, 255), (255, 200, 50)]
        for i, lm in enumerate(landmarks):
            cv2.circle(frame, lm.point, 12, cursor_colors[i % 2], 2)
            cv2.circle(frame, lm.point, 4,  cursor_colors[i % 2], -1)

        # Freeze progress bar
        if self.freeze_active:
            remaining = self.freeze_until - now
            draw_freeze_bar(frame, remaining, config.FREEZE_DURATION)

        # Wave break countdown
        if self.in_wave_break:
            remaining = max(0.0, self.wave_break_until - now)
            draw_centered_banner(frame, f"WAVE {self.wave} CLEAR!",
                                 0.38, (100, 255, 100),
                                 sub=f"Next wave in {remaining:.1f}s...")

        if self.game_over:
            draw_centered_banner(frame, "GAME OVER", 0.38, (0, 0, 255),
                                 sub=f"Score: {self.score}   Best: {self.best_score}   Press R to restart")

    def _render_popups(self, frame: np.ndarray, now: float) -> None:
        font = cv2.FONT_HERSHEY_DUPLEX
        for popup in self.popups:
            alpha = popup.alpha(now)
            if alpha <= 0:
                continue
            color = tuple(int(c * alpha) for c in popup.color)
            # Float upward as it fades
            pos = (
                int(popup.position[0]),
                int(popup.position[1] - 70 * (1 - alpha)),
            )
            # Shadow
            cv2.putText(frame, popup.text, (pos[0]+2, pos[1]+2), font,
                        popup.scale, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(frame, popup.text, pos, font,
                        popup.scale, color, 2, cv2.LINE_AA)


# ── helpers ───────────────────────────────────────────────────────────────────

def _distance_point_to_segment(point: np.ndarray, a: np.ndarray,
                                b: np.ndarray) -> float:
    ab = b - a
    if np.allclose(ab, 0):
        return float(np.linalg.norm(point - a))
    t = np.clip(np.dot(point - a, ab) / np.dot(ab, ab), 0.0, 1.0)
    projection = a + t * ab
    return float(np.linalg.norm(point - projection))


def main() -> None:
    app = FruitNinjaApp()
    app.run()


if __name__ == "__main__":
    main()
