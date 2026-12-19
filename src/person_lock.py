"""Follow only the patient when several people are in view (Phase 5.3).

When a session starts, the lock takes the most prominent person (the widest shoulders: the
one closest to the camera). Afterwards it follows whoever is closest to the patient's last
position and size, and refuses anyone too far from it: someone walking behind is ignored,
and a stranger alone in front is not the patient. Willy then says he can't see the patient
(the usual lost-tracking line) until they come back to their place.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12
LEFT_HIP, RIGHT_HIP = 23, 24


def _torso(landmarks, min_visibility=.5):
    """(centre x, centre y, shoulder width) in image units, or None when the shoulders are unclear."""
    if not landmarks or len(landmarks) < 33:
        return None
    left, right = landmarks[LEFT_SHOULDER], landmarks[RIGHT_SHOULDER]
    if min(left.visibility or 0, right.visibility or 0) < min_visibility:
        return None
    return ((left.x + right.x) / 2, (left.y + right.y) / 2, math.hypot(left.x - right.x, left.y - right.y))


def _torso_side(landmarks, min_visibility=.5):
    """Side-on, the shoulders overlap and the far one hides: follow the trunk of the best-seen side.
    (centre x, centre y, trunk length) in image units, or None when no shoulder is clear. Without the
    hip the length is 0 (unknown: the size is then not compared)."""
    if not landmarks or len(landmarks) < 33:
        return None
    shoulder, hip = max(((landmarks[LEFT_SHOULDER], landmarks[LEFT_HIP]), (landmarks[RIGHT_SHOULDER], landmarks[RIGHT_HIP])),
                        key=lambda pair: pair[0].visibility or 0)
    if (shoulder.visibility or 0) < min_visibility:
        return None
    if (hip.visibility or 0) < min_visibility:
        return (shoulder.x, shoulder.y, 0.)
    return (shoulder.x, (shoulder.y + hip.y) / 2, math.hypot(shoulder.x - hip.x, shoulder.y - hip.y))


@dataclass
class PersonLock:
    max_jump: float = .25        # how far (image units) the patient's chest may be from their last place
    max_size_change: float = .4  # and how much their shoulder width may change (40%)
    center: tuple | None = None
    width: float = 0.
    side_on: object = None       # optional callable: True while the camera is beside the patient (arm forward)
    _mode: bool = False

    def reset(self):
        self.center, self.width = None, 0.

    def choose(self, poses):
        """Index of the patient among `poses` [(landmarks, world)], or None when they're not there."""
        side = bool(self.side_on()) if callable(self.side_on) else False
        if side != self._mode:  # the camera moved beside the patient (or back): sizes are not comparable
            self._mode = side
            self.reset()
        measure = _torso_side if side else _torso
        torsos = [(measure(landmarks), index) for index, (landmarks, _) in enumerate(poses)]
        torsos = [(t, i) for t, i in torsos if t is not None]
        if not torsos:
            return None
        if self.center is None:
            torso, index = max(torsos, key=lambda item: item[0][2])  # the closest person
        else:
            known = self.width > 0

            def distance(item):
                (x, y, width), _ = item
                return math.dist((x, y), self.center) + (abs(width - self.width) if known and width > 0 else 0.)
            torso, index = min(torsos, key=distance)
            x, y, width = torso
            if (math.dist((x, y), self.center) > self.max_jump
                    or (known and width > 0 and abs(width - self.width) > self.max_size_change * self.width)):
                return None
        self.center = torso[:2]
        if torso[2] > 0:
            self.width = torso[2]
        return index
