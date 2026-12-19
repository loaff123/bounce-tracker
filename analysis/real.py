"""Loo Kang Wee, Tracker Video Analysis: Bouncing Ball, CC BY 3.0.

https://www.compadre.org/Portal/items/detail.cfm?ID=11705
Only the movie was extracted. All indices are zero-based, top-left origin.
"""

import hashlib
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets/source/ball.mp4'
CALIBRATION = (4, 7, 9, 31, 32)
CONTACT = 17  # Provisional inspection point, not a measured time of impact.
COUNT = 34
GROUND_Y = 463  # Approximate wall/floor seam in frame 31, for display only.
LEFT, TOP, RIGHT, BOTTOM = 230, 130, 278, 473


def redness(image):
    """Signed R − G in a fixed strip, retaining dim red smears."""
    roi = image[TOP:BOTTOM, LEFT:RIGHT].astype(np.int16)
    return roi[:, :, 2] - roi[:, :, 1]


def observe(delta, previous=None):
    """Rank red foreground blobs and report the best raw candidate, if any.

    Confidence is a heuristic quality score, not a calibrated probability.
    previous is the last observed (x, y, number of frame intervals elapsed).
    """
    mask = cv2.morphologyEx((delta >= 14).astype('uint8'), cv2.MORPH_CLOSE,
                            np.ones((3, 3), dtype=np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    candidates = []
    for label, (left, top, w, h, area) in enumerate(stats[1:], 1):
        if not (8 <= w <= 22 and 8 <= h <= 54 and 64 <= area <= 630):
            continue
        region = labels == label
        peak = int(delta[region].max())
        if peak < 24:
            continue
        weights = np.where(region, np.maximum(delta, 0), 0).astype('float32')
        moments = cv2.moments(weights)
        mass = moments['m00']
        x = LEFT + moments['m10'] / mass
        y = TOP + moments['m01'] / mass
        # For a uniform disk the horizontal standard deviation is r/2.
        radius = 2 * np.sqrt(moments['mu20'] / mass)
        aspect = np.sqrt(moments['mu02'] / moments['mu20'])
        distance_score = 1.
        if previous is not None:
            px, py, elapsed = previous
            step = np.hypot(x - px, y - py) / elapsed
            if step > 58 or abs(x - px) > 8 * elapsed:
                continue
            distance_score = 1 - step / 58
        contour = max(cv2.findContours(region.astype('uint8'), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea)
        circularity = 4 * np.pi * cv2.contourArea(contour) / cv2.arcLength(contour, True)**2
        area_score = min(area / 180, 180 / area)
        score = (.30 * area_score + .25 * circularity + .20 * distance_score +
                 .25 * min(peak / 85, 1))
        clipped = (left == 0 or top == 0 or left + w == RIGHT - LEFT or
                   top + h == BOTTOM - TOP)
        if clipped:
            reason = 'edge'
        elif not 0.8 <= aspect <= 1.2 or peak < 65:
            reason = 'blur'
        elif score < .65:
            reason = 'weak'
        else:
            reason = None
        candidates.append(dict(x=x, y=y, r=float(radius), height=GROUND_Y - y,
                               reason=reason, confidence=float(score), reliable=reason is None))
    if candidates:
        return max(candidates, key=lambda d: d['confidence'])
    return dict(x=None, y=None, r=None, height=None, reason='missing',
                confidence=0., reliable=False)


def load_movie():
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'frame=best_effort_timestamp_time', '-of', 'json', str(SOURCE)])
    times = [float(row['best_effort_timestamp_time']) for row in json.loads(probe)['frames']]
    video = cv2.VideoCapture(str(SOURCE))
    images, hashes = [], set()
    try:
        while True:
            ok, image = video.read()
            if not ok:
                break
            hashes.add(hashlib.sha256(image).digest())
            if len(images) < COUNT:
                images.append(image)
    finally:
        decoded = int(video.get(cv2.CAP_PROP_POS_FRAMES))
        video.release()
    if decoded != len(times) or decoded < COUNT:
        raise ValueError('PTS count and decoded images do not match the intended movie')
    steps = np.diff(times)
    timing = dict(source_frames=decoded, distinct_frames=len(hashes),
                  duplicate_frames=decoded - len(hashes), first_pts=times[0],
                  last_pts=times[-1], median_step=round(float(np.median(steps)), 6),
                  consistent=bool(np.allclose(steps, .04, atol=1e-6, rtol=0)
                                  and len(hashes) == decoded),
                  physical_time_verified=False)
    return images, times, timing


def run(output=ROOT / 'public/real'):
    images, times, timing = load_movie()
    background = np.median([redness(images[i]) for i in CALIBRATION], axis=0)
    frames = []
    last = None
    output.mkdir(parents=True, exist_ok=True)
    for i, image in enumerate(images):
        path = output / f'{i:03}.webp'
        if not cv2.imwrite(str(path), image, [cv2.IMWRITE_WEBP_QUALITY, 87]):
            raise OSError(f'Could not write frame {i}')
        previous = None if last is None else (frames[last]['x'], frames[last]['y'], i - last)
        point = observe(redness(image) - background, previous)
        if point['x'] is not None:
            last = i
            if i == CONTACT:
                point.update(reliable=False, reason='contact')
        frames.append(dict(t=times[i], timing_ok=timing['consistent'], **point))
    height, width = images[0].shape[:2]
    return dict(width=width, height=height, contact=CONTACT, ground_y=GROUND_Y,
                timing=timing, frames=frames)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
