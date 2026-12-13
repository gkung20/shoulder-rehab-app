"""Transparent 3D guide silhouette drawn over the camera view.

A 3D body (pre-rendered by tools/silhouette_frames/render_frames.py) is blended see-through
over the video. The frames in assets/silhouette/ come from body-1/Male-low.OBJ (the default,
"classic"); Phase 11 adds CC0 MakeHuman bodies, a woman and a man, in sub-folders of the same
format, chosen in the physio settings until Marwane approves one as the default. The silhouette shows where to stand (a fixed,
well-framed position) and performs the abduction at a slow, steady rhythm the patient can
follow. When the pose model sees the patient, its outline turns green once the shoulders line
up with the silhouette's. It is a visual aid only: nothing here feeds counting or scoring.

Half body: the abduction needs the head, shoulders, elbows and hips, not the legs, so the
silhouette stops at the hands' reach and fills the picture from there to the head. The patient
stands about a quarter closer to the screen than with the whole body (Marwane, 27 Nov).
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import time

import cv2
import numpy as np

from src.geometry import PoseLandmarkIndex as I
from src.user_profile import SILHOUETTE_BODIES
from src.willy import exercise_screen_side

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "silhouette"
DEFAULT_BODY = "classic"

# Body proportions, in shoulder widths (distance between the shoulder joints), measured on the frames.
HEAD_ABOVE_SHOULDERS = .89    # top of the head, above the shoulder joints
REACH_BELOW_SHOULDERS = 1.65  # fingertips of a hanging arm: where the half body stops
FADE = .15                    # the cut fades out over this height
ARM_REACH_SIDE = 2.0          # hand of the raised arm (90-100 deg), from the middle of the body
OTHER_SIDE = .75              # the hanging arm, on the other side
# Ideal framing: the head 5% below the top of the picture, the hands' reach at 98%.
TOP, BOTTOM, EDGE = .05, .98, .02     # x frame height, x frame height, x frame width
SHOULDER_WIDTH = (BOTTOM - TOP) / (HEAD_ABOVE_SHOULDERS + REACH_BELOW_SHOULDERS)  # x frame height (.37)
SHOULDER_Y = TOP + HEAD_ABOVE_SHOULDERS * SHOULDER_WIDTH                           # x frame height (.38)
# The hips (1.14 shoulder widths below the shoulders) must stay well inside the picture: the app
# measures the arm against the shoulder-hip line, and without the hips falls back to a rougher
# angle. Closer than 1.15x the ideal size, or shoulders more than .3 shoulder width too high or
# too low, the patient is asked to step back or to move the camera.
HIPS_BELOW_SHOULDERS = 1.14
TOO_CLOSE = 1.15
HEIGHT_TOLERANCE = .3


@dataclass(frozen=True)
class Proportions:
    """A body's proportions in shoulder widths, measured on its frames (silhouette.json).

    The defaults are the classic body's. Bodies rendered with tools/silhouette_frames
    --body store theirs under "proportions"; the framing follows them, so a body with narrower
    shoulders for its height is shown a little smaller and still fits the picture.
    """
    head: float = HEAD_ABOVE_SHOULDERS
    reach: float = REACH_BELOW_SHOULDERS
    hips: float = HIPS_BELOW_SHOULDERS
    arm_side: float = ARM_REACH_SIDE
    other_side: float = OTHER_SIDE

    @classmethod
    def from_meta(cls, meta):
        values = meta.get("proportions") or {}
        return cls(**{name: float(values[name]) for name in cls.__dataclass_fields__ if name in values})

    @property
    def shoulder_width(self):
        """Shoulder width in frame heights: head to hands' reach between TOP and BOTTOM."""
        return (BOTTOM - TOP) / (self.head + self.reach)

    @property
    def shoulder_y(self):
        return TOP + self.head * self.shoulder_width


FILL = (176, 98, 10)      # BGR: deep blue body
OUTLINE_IDLE = (255, 215, 120)   # light blue rim
OUTLINE_GOOD = (90, 190, 60)     # green
OUTLINE_ADJUST = (40, 160, 245)  # orange


class SilhouetteGuide:
    def __init__(self):
        self.elapsed = 0.
        self._last = None

    def advance(self, mode, now=None):
        """The demo runs before and during the session, freezes in pause, restarts from rest after a break."""
        now = time.monotonic() if now is None else now
        if self._last is None or now - self._last > .75:
            self.elapsed = 0.  # just switched on: start from the resting position
        elif mode in ("ready", "running"):
            self.elapsed += now - self._last
        self._last = now
        return self.elapsed

    def step(self, target=90., hold=1.):
        """Current angle and the matching instruction."""
        hold = max(.5, hold)
        t = self.elapsed % (6.5 + hold)
        angle = demonstration_angle(self.elapsed, target, hold)
        label = "Repos" if t < 1.5 else "Levez" if t < 4. else "Maintenez" if t < 4. + hold else "Redescendez"
        return angle, label



def demonstration_angle(elapsed, target=90., hold=1.):
    """A slow rest / raise / hold / lower cycle, in degrees: 1.5 s at rest, a 2.5 s raise, the
    hold, then a 2.5 s return (moved here from the 3D coach, removed on 13 Dec)."""
    hold = max(.5, hold)
    t = max(0., elapsed) % (6.5 + hold)
    if t < 1.5:
        return 0.
    if t < 4.:
        return target * (.5 - .5 * math.cos(math.pi * (t - 1.5) / 2.5))
    if t < 4. + hold:
        return target
    return target * (.5 + .5 * math.cos(math.pi * (t - 4. - hold) / 2.5))


def layout(width, height, side=None, body=None):
    """Pixel anchors of the ideal position in the displayed (possibly mirrored) frame.

    `side` is the screen side of the raised arm ("R" or "L"). The body is centred, unless the
    raised hand would leave a narrow (4:3) picture: then it moves to the other side, just enough.
    "both" (both arms raised, Phase 10.1): centred, and smaller when both hands would not fit
    across the picture, so the patient stands a little further back.
    `body` holds the proportions (default: the body on screen, see `use_body`).
    """
    body = body or _frames().proportions
    sw = body.shoulder_width * height
    cx = width / 2
    if side == "both":
        sw = min(sw, width * (1 - 2 * EDGE) / (2 * body.arm_side))
        return {"cx": cx, "sy": TOP * height + body.head * sw, "sw": sw}
    arm_limit, other_limit = width * (1 - EDGE) - body.arm_side * sw, width * EDGE + body.other_side * sw
    if side == "R":
        cx = max(min(cx, arm_limit), other_limit)
    elif side == "L":
        cx = min(max(cx, width - arm_limit), width - other_limit)
    return {"cx": cx, "sy": body.shoulder_y * height, "sw": sw}


def half_body(channels, shoulders, reach_below=REACH_BELOW_SHOULDERS):
    """Coverage faded out below the hands' reach, and the rows under it dropped."""
    (lx, ly), (rx, ry) = shoulders
    width = float(np.hypot(rx - lx, ry - ly))
    reach = (ly + ry) / 2 + reach_below * width
    rows = np.arange(channels.shape[0], dtype=np.float32)
    t = np.clip((reach - rows) / (FADE * width), 0., 1.)
    keep = t * t * (3 - 2 * t)  # smoothstep: a soft edge, not a hard cut
    out = channels[:int(np.ceil(reach)) + 1].copy()
    out[..., 2] = (out[..., 2] * keep[:len(out), None]).astype(np.uint8)
    return out


def patient_alignment(landmarks, width, height, mirror=True, min_visibility=.5, side=None):
    """Compare the patient's shoulders with the silhouette's; None when they are not both visible.

    Returns (is_aligned, advice) with advice phrased from the patient's own point of view.
    `side` is the screen side of the exercising arm, as for `layout`.
    """
    if not landmarks or len(landmarks) <= max(I.LEFT_SHOULDER, I.RIGHT_SHOULDER):
        return None
    left, right = landmarks[I.LEFT_SHOULDER], landmarks[I.RIGHT_SHOULDER]
    if min(getattr(left, "visibility", 1.), getattr(right, "visibility", 1.)) < min_visibility:
        return None
    xs = [p.x * width for p in (left, right)]
    if mirror:
        xs = [width - x for x in xs]
    mid_x, mid_y = sum(xs) / 2, (left.y + right.y) / 2 * height
    span = math.hypot(xs[0] - xs[1], (left.y - right.y) * height)
    ideal = layout(width, height, side)
    sw = ideal["sw"]
    scale, dx, dy = span / sw, (mid_x - ideal["cx"]) / sw, (mid_y - ideal["sy"]) / sw
    if scale < .78:
        return False, "Approchez-vous un peu"
    if scale > TOO_CLOSE:
        return False, "Reculez un peu"
    if abs(dx) > .3:
        # In a mirror view, the image follows the patient's own left/right.
        toward_screen_right = dx < 0
        patient_right = toward_screen_right if mirror else not toward_screen_right
        return False, "Décalez-vous vers la " + ("droite" if patient_right else "gauche")
    if dy > HEIGHT_TOLERANCE:
        return False, "Baissez un peu la caméra"
    if dy < -HEIGHT_TOLERANCE:
        return False, "Montez un peu la caméra"
    return True, "Bonne position"  # no word that changes with the patient's gender


class _Frames:
    """3D body frames (assets/silhouette/), scaled once per video size and blended between 5° steps."""

    def __init__(self, asset_dir=ASSET_DIR):
        meta = json.loads((asset_dir / "silhouette.json").read_text(encoding="utf-8"))
        self.angles = meta["angles"]
        self.shoulders = np.asarray(meta["shoulders"], np.float32)
        self.dir = asset_dir
        self.size = tuple(meta["size"])
        self.proportions = Proportions.from_meta(meta)
        self._cache = {}

    def _frame(self, index, width, height, side):
        key = (index, width, height, side)
        if key not in self._cache:
            if len(self._cache) > 80:
                self._cache.clear()
            rgba = cv2.imread(str(self.dir / f"arm_{self.angles[index]:03d}.png"), cv2.IMREAD_UNCHANGED)
            if rgba is None:
                raise FileNotFoundError(f"Silhouette introuvable : arm_{self.angles[index]:03d}.png")
            # Stored channels (BGRA on disk): R = shading, G = rim, A = coverage.
            channels = half_body(np.dstack([rgba[..., 2], rgba[..., 1], rgba[..., 3]]), self.shoulders,
                                 self.proportions.reach)
            left, right = self.shoulders
            if side == "L":  # the frames raise the screen-right arm: mirror them
                channels = channels[:, ::-1]
                left, right = (self.size[0] - right[0], right[1]), (self.size[0] - left[0], left[1])
            elif side == "both":  # the raised half of the body, and its mirror image for the other arm
                mid = int(round((left[0] + right[0]) / 2))
                half = channels[:, mid:]
                channels = np.ascontiguousarray(np.concatenate([half[:, ::-1], half], axis=1))
                centre, reach = half.shape[1], right[0] - mid
                left, right = (centre - reach, right[1]), (centre + reach, right[1])
            ideal = layout(width, height, side, self.proportions)
            scale = ideal["sw"] / max(1., float(np.hypot(*(np.subtract(right, left)))))
            mid = (np.add(left, right)) / 2 * scale
            ox, oy = ideal["cx"] - mid[0], ideal["sy"] - mid[1]
            scaled = cv2.resize(channels, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
            # Keep only the part that lands inside the video.
            x0, y0 = int(round(ox)), int(round(oy))
            fx0, fy0 = max(0, -x0), max(0, -y0)
            fx1, fy1 = min(scaled.shape[1], width - x0), min(scaled.shape[0], height - y0)
            crop = scaled[fy0:fy1, fx0:fx1] if fx1 > fx0 and fy1 > fy0 else scaled[:0, :0]
            self._cache[key] = (crop, (x0 + fx0, y0 + fy0))
        return self._cache[key]

    def channels(self, width, height, side, angle):
        """Blend the two nearest frames: (shading, rim, coverage) uint8 crop and its placement."""
        angle = float(np.clip(angle, self.angles[0], self.angles[-1]))
        pos = float(np.interp(angle, self.angles, np.arange(len(self.angles))))
        i0 = int(pos); i1 = min(i0 + 1, len(self.angles) - 1); t = pos - i0
        a, at = self._frame(i0, width, height, side)
        if t < .04 or i1 == i0:
            return a, at
        b, _ = self._frame(i1, width, height, side)
        if a.shape != b.shape:
            return a, at
        return cv2.addWeighted(a, 1 - t, b, t, 0), at


_FRAMES = None
_BODY = DEFAULT_BODY


def body_dir(name):
    """Frames of a body: the classic one in assets/silhouette/, the others in a sub-folder."""
    return ASSET_DIR if name == DEFAULT_BODY else ASSET_DIR / name


def use_body(name):
    """Show this body from now on (physio setting); an unknown or missing body falls back to the classic one."""
    global _BODY, _FRAMES
    if name not in SILHOUETTE_BODIES or not (body_dir(name) / "silhouette.json").is_file():
        name = DEFAULT_BODY
    if name != _BODY:
        _BODY, _FRAMES = name, None
    return _BODY


def current_body():
    return _BODY


def _frames():
    global _FRAMES
    if _FRAMES is None:
        _FRAMES = _Frames(body_dir(_BODY))
    return _FRAMES


def silhouette_coverage(width, height, active_side, angle):
    """Coverage (0..1, float32, full video size) of the 3D body at the ideal position."""
    data, (x, y) = _frames().channels(width, height, active_side, angle)
    out = np.zeros((height, width), np.float32)
    out[y:y + data.shape[0], x:x + data.shape[1]] = data[..., 2] / 255.
    return out


def draw_silhouette(frame, angle, active_side, alignment=None, opacity=.30):
    """Blend the translucent 3D body into a BGR frame in place.

    Its body stays see-through (about 30%); the fresnel rim glows brighter in the
    placement colour so the outline reads clearly over any background.
    """
    h, w = frame.shape[:2]
    data, (x, y) = _frames().channels(w, h, active_side, max(5., angle))
    if data.size == 0:
        return frame
    full = (data.shape[1], data.shape[0])
    # The body is soft and smooth: colour it at half resolution, blend at full resolution.
    small = cv2.resize(data, (max(1, full[0] // 2), max(1, full[1] // 2)), interpolation=cv2.INTER_AREA)
    shade, rim, cover = cv2.split(small.astype(np.float32) * (1 / 255.))
    edge = OUTLINE_IDLE if alignment is None else OUTLINE_GOOD if alignment[0] else OUTLINE_ADJUST
    alpha = cv2.multiply(cover, np.clip(rim * .6 + opacity, 0, .92))
    base = cv2.multiply(shade * .6 + .55, 1 - rim)
    premultiplied = cv2.merge([(base * fill + rim * glow) * alpha for fill, glow in zip(FILL, edge)])
    premultiplied = cv2.resize(premultiplied, full, interpolation=cv2.INTER_LINEAR)
    keep = cv2.resize(1 - alpha, full, interpolation=cv2.INTER_LINEAR)
    region = frame[y:y + data.shape[0], x:x + data.shape[1]]
    blended = region.astype(np.float32) * keep[..., None] + premultiplied
    region[:] = np.clip(blended, 0, 255).astype(np.uint8)
    return frame


def silhouette_frame(video, analysis, mode, processor, mirror, guide, now=None):
    """Draw the guide on the displayed camera frame; returns (instruction, placement text, alignment)."""
    guide.advance(mode, now)
    abduction = processor.config.abduction
    target = (abduction.target_min_deg + abduction.target_max_deg) / 2
    angle, instruction = guide.step(target, processor.config.timing.min_hold_time_sec)
    h, w = video.shape[:2]
    side = exercise_screen_side(processor.arm, mirror)
    alignment = patient_alignment(getattr(analysis, "landmarks", None), w, h, mirror, side=side)
    draw_silhouette(video, angle, side, alignment)
    placement = "Placez-vous dans la silhouette" if alignment is None else alignment[1]
    return instruction, placement, alignment
