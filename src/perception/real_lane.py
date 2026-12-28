"""Lane detection for the REAL track: black lines on white paper.

The lane has two solid black borders and a dashed black center line.
Idea (one frame):
  1. Find the white paper, and the black marks on it.
  2. Convert every mark from image pixels to positions on the floor.
  3. Short marks are dashes, long marks are solid borders.
  4. Start at the dash closest to the car and hop from dash to dash.
     That chain is the center of the lane.
  5. No dashes? Use a solid border, moved half a lane width sideways.
  6. Nothing at all? Keep the last answer for a short time.

Floor units: 1.0 = half a lane width. X = right, Z = forward from the camera.
"""
import cv2
import numpy as np

class LaneDetector:
    """Call detect(frame) on each frame. It remembers the previous frame."""

    # ---- camera (measured from the course videos, as a fraction of the image) ---
    HORIZON = 0.495         # row where parallel lines meet
    CAM_HEIGHT = 0.592      # camera height in floor units
    FOCAL = 0.40            # focal length / image width
    # ---- marks ------------------------------------------------------------------
    ROI_TOP = 0.54          # ignore everything above this row
    DARK = 0.62             # a mark is darker than 62% of the paper around it
    DASH_LEN = (0.07, 0.55) # allowed dash length (floor units)
    DASH_WID = 0.22         # maximum dash width
    SOLID_LEN = 0.9         # a longer mark is a solid border
    MAX_HOP = 1.0           # maximum distance between neighbouring dashes
    MIN_AREA = 12           # smaller marks (in pixels) are noise
    MAX_BEND = 60           # maximum turn (degrees) between two hops
    MIN_PAPER = 0.4         # less white than this = the car is not on the track
    BORDER_GAP = 0.6        # a border must give a center this close to the last one
    HOLD_FRAMES = 8         # how long to keep the last answer

    def __init__(self):
        self.path = None        # last center line, floor points (N x 2)
        self.missing = 0

    # ---- image <-> floor ----------------------------------------------------
    def to_floor(self, x, y):
        dy = np.maximum(np.asarray(y, float) - self.HORIZON * self.h, 1)
        scale = self.CAM_HEIGHT / dy
        return np.stack([(np.asarray(x, float) - self.w / 2) * scale,
                         self.FOCAL * self.w * scale], axis=-1)

    def to_image(self, pts):
        z = np.maximum(pts[:, 1], 0.05)
        x = pts[:, 0] / z * self.FOCAL * self.w + self.w / 2
        y = self.FOCAL * self.w * self.CAM_HEIGHT / z + self.HORIZON * self.h
        return np.stack([x, y], axis=1)

    def on_track(self, frame):
        """Is the floor in front of the car mostly white paper?"""
        hsv = cv2.cvtColor(frame[int(self.h * 0.62)::2, ::2], cv2.COLOR_BGR2HSV)
        return ((hsv[..., 2] > 110) & (hsv[..., 1] < 90)).mean() > self.MIN_PAPER

    # ---- step 1: black marks on white paper ---------------------------------
    def marks_mask(self, frame):
        top = int(self.h * self.ROI_TOP)
        gray = cv2.cvtColor(frame[top:], cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        level, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_OTSU)
        paper = (gray > level).astype(np.uint8)
        k = max(3, self.w // 20)
        paper = cv2.copyMakeBorder(paper, k, k, k, k, cv2.BORDER_REPLICATE)
        paper = cv2.morphologyEx(paper, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
        paper = paper[k:-k, k:-k]
        # brightness of the paper around each pixel
        light = cv2.blur(cv2.dilate(gray, np.ones((k, k), np.uint8)), (k, k))
        dark = (gray < self.DARK * light).astype(np.uint8)
        return dark & paper, top

    # ---- steps 2 + 3: dashes and borders ------------------------------------
    def split_marks(self, mask, top):
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        dashes, solids = [], []
        for i in range(1, n):
            x, y, bw, bh, area = stats[i]
            if area < self.MIN_AREA:
                continue
            ys, xs = np.nonzero(labels[y:y + bh, x:x + bw] == i)
            pts = self.to_floor(xs + x, ys + y + top)
            mid = pts.mean(axis=0)
            _, vecs = np.linalg.eigh(np.cov((pts - mid).T) + 1e-9 * np.eye(2))
            along = (pts - mid) @ vecs[:, 1]
            across = (pts - mid) @ vecs[:, 0]
            length, width = np.ptp(along), np.ptp(across)
            if length > self.SOLID_LEN:
                solids.append(pts)
            elif self.DASH_LEN[0] < length < self.DASH_LEN[1] and width < self.DASH_WID:
                dashes.append((mid, vecs[:, 1]))
        # a small mark that touches a border is a broken piece of that border
        dashes = [d for d in dashes
                  if all(np.linalg.norm(s - d[0], axis=1).min() > 0.25 for s in solids)]
        return dashes, solids

    # ---- step 4: hop from dash to dash --------------------------------------
    def hop(self, dashes, start, direction):
        used, cur, d = [start], start, direction
        while len(used) < 12:
            best, best_cost = None, 1e9
            for j, (mid, _) in enumerate(dashes):
                if j in used:
                    continue
                step = mid - dashes[cur][0]
                dist = np.linalg.norm(step)
                if not 0.1 < dist < self.MAX_HOP:
                    continue
                bend = np.degrees(np.arccos(np.clip(step @ d / dist, -1, 1)))
                cost = dist * (1 + bend / 30)
                if bend < self.MAX_BEND and cost < best_cost:
                    best, best_cost = j, cost
            if best is None:
                break
            step = dashes[best][0] - dashes[cur][0]
            d = step / np.linalg.norm(step)
            used.append(best)
            cur = best
        return np.array([dashes[j][0] for j in used])

    def distance_to_last(self, pts):
        """Mean distance between a new center line and the previous one."""
        if self.path is None:
            return 0.0
        gap = np.linalg.norm(pts[:, None] - self.path[None], axis=2)
        return float(gap.min(axis=1).mean())

    def from_dashes(self, dashes):
        best, best_score = None, -1e9
        for i, (mid, axis) in enumerate(dashes):
            if np.linalg.norm(mid) > 2.2:       # too far to be our lane
                continue
            for sign in (1, -1):
                chain = self.hop(dashes, i, sign * axis)
                if len(chain) < 2:
                    continue
                if np.linalg.norm(chain[-1]) < np.linalg.norm(chain[0]):
                    continue                    # it must lead away from the car
                score = (min(len(chain), 5) * 0.4 - 1.5 * np.linalg.norm(chain[0])
                         - 1.5 * min(self.distance_to_last(chain), 1.5))
                if score > best_score:
                    best, best_score = chain, score
        return best

    def may_be_center(self, center):
        """Another detector can refuse a wrong center here."""
        return True

    # ---- step 5: only a solid border is visible -----------------------------
    def from_border(self, solids):
        if self.path is None or not solids:
            return None
        best, best_gap = None, self.BORDER_GAP
        for pts in solids:
            pts = pts[np.linalg.norm(pts, axis=1) < 3]
            if len(pts) < 50:
                continue
            mid = pts.mean(axis=0)
            _, vecs = np.linalg.eigh(np.cov((pts - mid).T))
            along = (pts - mid) @ vecs[:, 1]
            edges = np.linspace(along.min(), along.max(), 9)
            line = np.array([pts[(along >= a) & (along <= b)].mean(axis=0)
                             for a, b in zip(edges, edges[1:])
                             if ((along >= a) & (along <= b)).any()])
            if len(line) < 3:
                continue
            t = np.gradient(line, axis=0)
            t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
            normal = np.stack([-t[:, 1], t[:, 0]], axis=1)
            for side in (1, -1):
                center = line + side * normal
                center = center[center[:, 1] > 0.4]
                if len(center) < 3 or not self.may_be_center(center):
                    continue
                gap = self.distance_to_last(center)
                if gap < best_gap:
                    best, best_gap = center, gap
        if best is not None and np.linalg.norm(best[0]) > np.linalg.norm(best[-1]):
            best = best[::-1]
        return best

    # ---- everything together ------------------------------------------------
    def detect(self, frame):
        """Return (center line on the floor or None, source of the answer)."""
        self.h, self.w = frame.shape[:2]
        if not self.on_track(frame):
            self.path = None
            return None, "lost"
        mask, top = self.marks_mask(frame)
        dashes, solids = self.split_marks(mask, top)
        path, source = self.from_dashes(dashes), "dashes"
        if path is None:
            path, source = self.from_border(solids), "border"
        if path is not None:
            self.path, self.missing = path, 0
            return path, source
        self.missing += 1
        if self.path is not None and self.missing <= self.HOLD_FRAMES:
            return self.path, "hold"
        self.path = None
        return None, "lost"
