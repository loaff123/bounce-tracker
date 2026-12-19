"""Render the two fixtures, track actual pixels and cache the fitted windows."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

import cv2
import numpy as np

from . import real, scene
from .detect import track
from .fit import fit_bounce

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'
DATA = ROOT / 'data'


def compare(frames, labels):
    rows = []
    for i, x, y, r in labels:
        f = frames[i]
        error = math.hypot(x-f['x'], y-f['y']) if f['x'] is not None else None
        rows.append(dict(frame=i, px=error, radii=None if error is None else error/r))
    matches = [row for row in rows if row['px'] is not None]
    summary = dict(total=len(rows), detected=len(matches), coverage=len(matches)/len(rows))
    for key in ['px', 'radii']:
        errors = [row[key] for row in matches]
        summary['median_'+key] = median(errors) if errors else None
        summary['max_'+key] = max(errors, default=None)
    return dict(summary=summary, errors=rows)


def visual_labels(path):
    with path.open() as stream:
        for row in csv.DictReader(stream):
            i = int(row['frame'])
            assert i not in real.CALIBRATION
            if row['x'] and row['y'] and row['radius']:
                yield i, float(row['x']), float(row['y']), float(row['radius'])


def save(path, img, quality):
    if not cv2.imwrite(str(path), img, [cv2.IMWRITE_WEBP_QUALITY, quality]):
        raise OSError(path)
    return cv2.imread(str(path))


def simulation():
    folder = PUBLIC / 'court'
    folder.mkdir(exist_ok=True, parents=True)
    bg = scene.court()
    # Redecode exactly what the viewer gets, including WebP compression.
    images = [save(folder / f'{i:03}.webp', scene.render(bg, i), 81)
              for i in range(scene.COUNT)]
    left, right = scene.BLOCK
    post = save(PUBLIC / 'post.webp', scene.obstruct(images[0])[:, left:right], 90)
    times = [i/scene.FPS for i in range(len(images))]
    distinct = len({hashlib.sha256(img).digest() for img in images})
    timing = dict(source_frames=len(times), distinct_frames=distinct,
                  duplicate_frames=len(times)-distinct, first_pts=0, last_pts=times[-1],
                  median_step=1/scene.FPS, consistent=distinct == len(images),
                  physical_time_verified=False)
    base = dict(width=scene.WIDTH, height=scene.HEIGHT, contact=scene.CONTACT,
                ground_y=scene.GROUND, timing=timing, simulated=True)
    clean = track(images, times, scene.GROUND, scene.CONTACT)
    for img in images:
        img[:,left:right] = post
    gap = track(images, times, scene.GROUND, scene.CONTACT, obstruction=scene.BLOCK)
    return dict(clean=dict(**base, frames=clean),
                gap=dict(**base, frames=gap, post=[left,right]))


def main():
    cases = simulation()
    cases['real'] = dict(**real.run(), simulated=False)
    truth = [(i,*scene.state(i),scene.RADIUS) for i in range(scene.COUNT)]
    with (DATA/'simulation.csv').open('w') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['frame','x','y','radius'])
        writer.writerows(truth)
    report = {}
    for key, case in cases.items():
        frames = case['frames']
        for f in frames:
            f['timing_ok'] = case['timing']['consistent']
        case['fit'] = fit_bounce(frames, case['contact'], window=14)
        case['detected'] = sum(f['x'] is not None for f in frames)
        case['reliable'] = sum(f['reliable'] for f in frames)
        labels = truth if case['simulated'] else list(visual_labels(DATA/'visual-estimates.csv'))
        report[key] = compare(frames, labels)
        case['comparison'] = report[key]['summary']
        print(key, case['detected'], case['reliable'], case['fit']['reason'],
              case['fit']['ratio'], case['comparison'])
    for path, obj in [(PUBLIC / 'tracking.json', cases), (DATA / 'errors.json', report)]:
        path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
