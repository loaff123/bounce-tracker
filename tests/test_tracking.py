import csv
import json
from pathlib import Path
import unittest

import cv2
import numpy as np

from analysis import scene
from analysis.detect import detect, track
from analysis.fit import fit_bounce

ROOT = Path(__file__).resolve().parents[1]


class PixelTracking(unittest.TestCase):
    def test_empty_and_impossible_displacement(self):
        empty = np.zeros((600, 960, 3), dtype='uint8')
        self.assertIsNone(detect(empty)['x'])
        cv2.circle(empty, (200, 320), 36, (10, 220, 205), -1)
        self.assertEqual(detect(empty, (320, 50, 1))['reason'], 'displacement')
        cv2.circle(empty, (330, 55), 36, (10, 220, 205), -1)
        self.assertAlmostEqual(detect(empty, (320, 50, 1))['x'], 330)

    def test_exported_pixels_reproduce_both_tracks(self):
        cache = json.loads((ROOT/'public/tracking.json').read_text())
        images = [cv2.imread(str(ROOT/'public/court'/f'{i:03}.webp')) for i in range(scene.COUNT)]
        times = [i/scene.FPS for i in range(scene.COUNT)]
        frames = track(images, times, scene.GROUND, scene.CONTACT)
        self.assertFalse(frames[scene.CONTACT]['reliable'])
        self.assertEqual(frames[scene.CONTACT]['reason'], 'contact')
        for i, f in enumerate(frames):
            x, y = scene.state(i)
            self.assertLess(np.hypot(x-f['x'], y-f['y']), 1.)
            self.assertAlmostEqual(f['height'], cache['clean']['frames'][i]['height'], places=4)
        fit = fit_bounce(frames, scene.CONTACT, 14)
        self.assertAlmostEqual(fit['ratio'], scene.RETENTION, delta=.004)
        self.assertEqual(len(fit['sensitivity']), 9)
        post = cv2.imread(str(ROOT/'public/post.webp'))
        left, right = scene.BLOCK
        for img in images:
            img[:,left:right] = post
        gap = track(images, times, scene.GROUND, scene.CONTACT, obstruction=scene.BLOCK)
        self.assertIsNone(fit_bounce(gap, scene.CONTACT, 5)['ratio'])
        for i, f in enumerate(gap):
            self.assertEqual(f['x'] is None, 23 <= i <= 48)
            self.assertEqual(f['reason'], cache['gap']['frames'][i]['reason'])

    def test_held_out_frames_have_no_calibration_overlap(self):
        from analysis.real import CALIBRATION
        from analysis.export import visual_labels
        rows = list(visual_labels(ROOT/'data/visual-estimates.csv'))
        indices = {r[0] for r in rows}
        self.assertFalse(indices.intersection(CALIBRATION))
        self.assertTrue(17 in indices and len(indices) >= 12)
        with (ROOT/'data/human-labels.csv').open() as stream:
            self.assertEqual(indices, {int(row['frame']) for row in csv.DictReader(stream)})
