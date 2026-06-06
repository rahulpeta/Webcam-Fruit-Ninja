"""Game entities and physics helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple

import numpy as np

from . import config


@dataclass
class Fruit:
    kind: str
    position: np.ndarray
    velocity: np.ndarray
    radius: float
    sprite_name: str
    born_at: float
    value: int
    is_golden: bool = False
    sliced_at: float | None = None
    removed: bool = False
    # slice halves: list of dicts with pos/vel/angle/spin
    halves: list = field(default_factory=list)

    def is_bomb(self) -> bool:
        return self.kind == "bomb"

    def is_freeze(self) -> bool:
        return self.kind == "freeze"

    def time_alive(self, now: float) -> float:
        return now - self.born_at

    def mark_sliced(self, timestamp: float) -> None:
        self.sliced_at = timestamp
        # spawn two halves flying apart
        angle = np.random.uniform(0, np.pi)
        speed = np.random.uniform(180, 320)
        for sign in (-1, 1):
            offset = np.array([np.cos(angle) * self.radius * 0.4,
                               np.sin(angle) * self.radius * 0.4])
            vel = np.array([np.cos(angle) * speed * sign + self.velocity[0] * 0.3,
                            -abs(np.sin(angle) * speed) + self.velocity[1] * 0.25])
            self.halves.append({
                "pos": self.position.copy() + offset,
                "vel": vel,
                "angle": np.degrees(angle),
                "spin": np.random.uniform(180, 400) * sign,
            })


@dataclass
class Splash:
    position: Tuple[int, int]
    color: Tuple[int, int, int]
    born_at: float
    duration: float = 0.45

    def alpha(self, now: float) -> float:
        progress = (now - self.born_at) / self.duration
        return max(0.0, 1.0 - progress)


def spawn_fruit(width: int, height: int, score: int,
                rng: np.random.Generator, now: float) -> Fruit:
    """Spawn a single fruit or special item."""
    bomb_chance = min(
        config.BOMB_PROBABILITY_CAP,
        config.BOMB_PROBABILITY_BASE + score * config.BOMB_PROBABILITY_GAIN,
    )

    roll = rng.random()
    if roll < bomb_chance:
        sprite_name = "bomb.png"
        size_scale = 1.1
        value = 0
        kind = "bomb"
        is_golden = False
    elif roll < bomb_chance + 0.035:
        # Freeze powerup – reuse splash.png tinted in blue at render time
        sprite_name = "splash.png"
        size_scale = 0.9
        value = 0
        kind = "freeze"
        is_golden = False
    else:
        sprite_name, size_scale, value = config.FRUIT_CATALOG[
            rng.integers(len(config.FRUIT_CATALOG))
        ]
        kind = "fruit"
        is_golden = rng.random() < config.GOLDEN_FRUIT_CHANCE

    radius = rng.uniform(config.FRUIT_MIN_RADIUS, config.FRUIT_MAX_RADIUS) * size_scale

    x = rng.uniform(radius, width - radius)
    y = height + radius + rng.uniform(5, 30)
    apex = rng.uniform(height * 0.12, height * 0.42)
    vertical_distance = max(90.0, y - apex)
    vy = -np.sqrt(2 * config.GRAVITY * vertical_distance) * rng.uniform(0.92, 1.05)
    vx = rng.uniform(-300, 300) * (1 + score * 0.002)

    return Fruit(
        kind=kind,
        position=np.array([x, y], dtype=np.float32),
        velocity=np.array([vx, vy], dtype=np.float32),
        radius=radius,
        sprite_name=sprite_name,
        born_at=now,
        value=int(value),
        is_golden=is_golden,
    )
