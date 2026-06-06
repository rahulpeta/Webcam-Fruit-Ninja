"""Hand tracking helper — tracks BOTH hands for dual-hand slicing."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp


@dataclass
class HandLandmark:
    point: Tuple[int, int]
    confidence: float


class HandTracker:
    """Detects index fingertip positions for up to 2 hands."""

    def __init__(
        self,
        max_num_hands: int = 2,
        detection_confidence: float = 0.6,
        tracking_confidence: float = 0.6,
    ) -> None:
        self._hands = mp.solutions.hands.Hands(
            max_num_hands=max_num_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )

    def locate_index_fingers(self, frame) -> List[HandLandmark]:
        """Returns fingertip coordinates for all detected hands (up to 2)."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self._hands.process(rgb_frame)
        if not results.multi_hand_landmarks:
            return []
        h, w = frame.shape[:2]
        out = []
        for hand_lm in results.multi_hand_landmarks:
            land = hand_lm.landmark[8]  # index tip
            cx, cy = int(land.x * w), int(land.y * h)
            out.append(HandLandmark(point=(cx, cy), confidence=land.visibility))
        return out

    # Back-compat: single-hand callers
    def locate_index_finger(self, frame) -> Optional[HandLandmark]:
        results = self.locate_index_fingers(frame)
        return results[0] if results else None

    def close(self) -> None:
        self._hands.close()
