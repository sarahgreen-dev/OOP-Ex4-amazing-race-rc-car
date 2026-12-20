"""First lane detection + overlay test (single image).

Idea: find the left and right lane boundaries, take their midpoint as the
lane center, draw it in yellow and print the required Wheel / Speed.

Usage: python lane_overlay.py input.png output.png
"""
import sys
import cv2
import numpy as np

# ---- parameters (tune per track) -------------------------------------------
ROI_TOP = 0.46          # ignore the top part of the image (above the track)
ORANGE_LO = (8, 110, 110)    # HSV range of the boundary lines in this simulator
ORANGE_HI = (28, 255, 255)
ROWS = 24               # number of scan lines used to find the center
GAIN = 1.0              # steering gain
MAX_SPEED, MIN_SPEED = 70, 35


def boundary_mask(img):
    """Binary mask of the lane boundary lines (here: orange)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, ORANGE_LO, ORANGE_HI)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return mask


def find_center(mask, h, w):
    """Midpoints between the nearest left and right boundary on each row."""
    cx = w // 2
    top = int(h * ROI_TOP)
    pts = []
    for y in np.linspace(h - 6, top + 10, ROWS).astype(int):
        xs = np.flatnonzero(mask[y])
        left = xs[xs < cx]
        right = xs[xs >= cx]
        if len(left) and len(right):
            pts.append(((left.max() + right.min()) / 2.0, y))
    return pts


def fit_center_line(pts):
    """Fit x = a*y^2 + b*y + c through the midpoints."""
    if len(pts) < 4:
        return None
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    return np.polyfit(ys, xs, 2)


def controls(coef, h, w):
    """Wheel % (50 = straight) and speed % from the fitted center line."""
    if coef is None:
        return 50, MIN_SPEED, 0.0
    look_y = int(h * 0.72)                    # look-ahead row
    x_at = np.polyval(coef, look_y)
    offset = (x_at - w / 2) / (w / 2)         # -1 (left) .. +1 (right)
    wheel = float(np.clip(50 + GAIN * offset * 50, 0, 100))
    speed = float(np.clip(MAX_SPEED - 60 * abs(offset), MIN_SPEED, MAX_SPEED))
    return round(wheel), round(speed), offset


def draw(img, coef, wheel, speed):
    out = img.copy()
    h, w = out.shape[:2]
    if coef is not None:
        ys = np.arange(int(h * ROI_TOP) + 10, h - 4)
        xs = np.polyval(coef, ys)
        line = np.stack([xs, ys], axis=1).astype(np.int32)
        cv2.polylines(out, [line], False, (0, 255, 255), 4)   # yellow (BGR)
    cv2.putText(out, f"Wheel: {wheel}%", (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0, 200, 0), 2, cv2.LINE_AA)
    cv2.putText(out, f"Speed: {speed}%", (10, 58), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0, 200, 0), 2, cv2.LINE_AA)
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    img = cv2.imread(src)
    h, w = img.shape[:2]
    mask = boundary_mask(img)
    mask[: int(h * ROI_TOP)] = 0              # drop everything above the track
    pts = find_center(mask, h, w)
    coef = fit_center_line(pts)
    wheel, speed, offset = controls(coef, h, w)
    cv2.imwrite(dst, draw(img, coef, wheel, speed))
    cv2.imwrite(dst.replace(".png", "_mask.png"), mask)
    print(f"points used: {len(pts)}, offset: {offset:+.2f}, "
          f"wheel: {wheel}%, speed: {speed}%")
