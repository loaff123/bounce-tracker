"""Tennis-ball foreground segmentation. No access to simulated positions."""
import math

import cv2
import numpy as np

# Fixed ROI and thresholds checked on clean frames 0, 27, 36 and 68.
ROI = (40, 8, 930, 523)
R = 36


def detect(image, previous=None):
    """Return a raw candidate or an explicit gap, never a predicted point."""
    x0, y0, x1, y1 = ROI
    hsv = cv2.cvtColor(image[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (20, 65, 48), (53, 255, 255))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    candidates = []
    reason = 'missing'
    for contour in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        area = cv2.contourArea(contour)
        if area < 20:
            continue
        reason = 'partial'
        radius = math.sqrt(area / math.pi)
        circularity = 4 * math.pi * area / cv2.arcLength(contour, True)**2
        coverage = min((radius / R)**2, (R / radius)**2)
        if coverage < .94 or circularity < .77:
            continue
        (u, v), (a, b), _ = cv2.fitEllipse(contour)
        x, y = u+x0, v+y0
        proximity = 1.
        if previous:
            last_x, last_y, elapsed = previous
            step = math.hypot(x-last_x, y-last_y)/elapsed
            if step > 32:
                reason = 'displacement'
                continue
            proximity = 1-step/32
        score = .45*coverage + .35*circularity + .2*proximity
        candidates.append(dict(x=x, y=y, r=radius, confidence=score,
                               reliable=a/b > .91, reason='deformed' if a/b <= .91 else None))
    if candidates:
        return max(candidates, key=lambda c: c['confidence'])
    return dict(x=None, y=None, r=None, confidence=0, reliable=False, reason=reason)


def track(images, times, ground_y, contact, obstruction=None):
    frames = []
    last = None
    for i, (image, t) in enumerate(zip(images, times, strict=True)):
        prev = None if last is None else (frames[last]['x'], frames[last]['y'], i-last)
        point = detect(image, prev)
        if point['x'] is not None:
            last = i
            if i == contact:
                point.update(reliable=False, reason='contact')
        elif obstruction is not None and point['reason'] == 'missing':
            point['reason'] = 'occlusion'
        height = ground_y-point['y'] if point['y'] is not None else None
        frames.append(dict(t=t, height=height, **point))
    return frames
