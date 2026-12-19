"""Exercise the distributed movie as a failure case, plus small foreground masks."""

import json
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from analysis.fit import fit_bounce
from analysis.real import CALIBRATION, LEFT, TOP, observe, run


class RealTrackTest(unittest.TestCase):
    def test_empty_and_distant_candidates_are_missing(self):
        delta = np.zeros((343, 48), dtype=np.int16)
        self.assertEqual(observe(delta)['reason'], 'missing')
        cv2.circle(delta, (20, 200), 7, 92, -1)
        self.assertIsNone(observe(delta, (LEFT + 20, TOP + 10, 1))['x'])

    def test_circular_high_contrast_candidate_wins(self):
        delta = np.zeros((343, 48), dtype=np.int16)
        cv2.ellipse(delta, (24, 50), (6, 14), 0, 0, 360, 48, -1)
        blur = observe(delta)
        self.assertFalse(blur['reliable'])
        self.assertEqual(blur['reason'], 'blur')
        cv2.circle(delta, (18, 190), 7, 98, -1)
        ball = observe(delta)
        self.assertTrue(ball['reliable'])
        self.assertAlmostEqual(ball['x'], LEFT + 18)
        self.assertAlmostEqual(ball['y'], TOP + 190)
        self.assertGreater(ball['confidence'], blur['confidence'])

    def test_original_pts_and_missing_first_impact(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            clip = run(output)
            self.assertEqual(len(list(output.glob('*.webp'))), 34)
            image = cv2.imread(str(output / '017.webp'))
            self.assertEqual(image.shape[:2], (576, 720))
        self.assertFalse(set(CALIBRATION).intersection([6, 8, *range(10, 31)]))
        self.assertEqual(clip['timing']['distinct_frames'], 70)
        self.assertEqual(clip['timing']['duplicate_frames'], 0)
        self.assertTrue(clip['timing']['consistent'])
        self.assertFalse(clip['timing']['physical_time_verified'])
        frames = clip['frames']
        self.assertEqual([frame['t'] for frame in frames], [i / 25 for i in range(34)])
        self.assertTrue(any(f['reliable'] for f in frames))
        self.assertTrue(any(f['reason'] == 'blur' for f in frames))
        self.assertIsNone(frames[17]['height'])
        self.assertEqual(frames[17]['reason'], 'missing')
        for frame in frames:
            self.assertTrue(0 <= frame['confidence'] <= 1)
            self.assertEqual(frame['reliable'], frame['reason'] is None)
            if frame['x'] is not None:
                self.assertAlmostEqual(frame['height'], clip['ground_y'] - frame['y'])
        for window in (5, 8, 10, 12):
            fit = fit_bounce(frames, clip['contact'], window)
            self.assertFalse(fit['ok'])
            self.assertIsNone(fit['ratio'])
            self.assertEqual(fit['reason'], 'gap')
        json.dumps(clip, allow_nan=False)
