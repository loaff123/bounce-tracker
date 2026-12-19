"""Analytic fixtures with upward-positive heights and known contact speeds."""

import json
import unittest

from analysis.fit import fit_bounce


CONTACT = 15


def bounce(e=0.72, *, hz=60, offset=0):
    frames = []
    for i in range(2 * CONTACT + 1):
        t = (i - CONTACT) / hz
        v = -500 if t < 0 else 500 * e
        frames.append(dict(
            t=offset + i / hz,
            height=12.0 + v * t - 400 * t**2,
            reliable=i != CONTACT,
            reason='contact' if i == CONTACT else None,
        ))
    return frames


class TestBounce(unittest.TestCase):
    def check_refusal(self, frames, reason, contact=CONTACT, window=10):
        result = fit_bounce(frames, contact, window)
        self.assertFalse(result['ok'])
        self.assertEqual(result['reason'], reason)
        self.assertIsNone(result['ratio'])
        self.assertEqual(result['sensitivity'], [])
        json.dumps(result, allow_nan=False)

    def test_exact_bounce(self):
        frames = bounce(offset=23)
        frames[CONTACT]['height'] = -1000  # Deliberately distorted by contact.
        result = fit_bounce(frames, CONTACT)
        self.assertTrue(result['ok'])
        self.assertAlmostEqual(result['t0'], 23.25)
        self.assertAlmostEqual(result['ratio'], 0.72)
        for side, start, end, v in [('incoming', 5, 14, -500), ('outgoing', 16, 25, 360)]:
            arc = result[side]
            self.assertEqual((arc['start'], arc['end']), (start, end))
            self.assertAlmostEqual(arc['velocity'], v)
            for actual, expected in zip(arc['coeff'], [-400, v, 12]):
                self.assertAlmostEqual(actual, expected)
            self.assertAlmostEqual(arc['rmse'], 0)
        json.dumps(result, allow_nan=False)

    def test_constant_slow_motion_preserves_ratio(self):
        slow = fit_bounce(bounce(hz=30), CONTACT)
        normal = fit_bounce(bounce(), CONTACT)
        frames = bounce()
        for frame in frames:
            frame['t'] *= 2
        stretched = fit_bounce(frames, CONTACT)
        self.assertAlmostEqual(slow['ratio'], normal['ratio'])
        self.assertAlmostEqual(stretched['ratio'], normal['ratio'])
        self.assertAlmostEqual(stretched['incoming']['velocity'], -250)

    def test_contact_shifts_evaluate_fixed_flights(self):
        result = fit_bounce(bounce(), CONTACT)
        trials = result['sensitivity']
        self.assertEqual(len(trials), 9)
        self.assertEqual({row['window'] for row in trials}, {8, 10, 12})
        for row in trials:
            delta = row['shift'] / 60
            self.assertAlmostEqual(row['ratio'], (360 - 800 * delta) / (500 + 800 * delta))

    def test_source_time_jitter_is_retained(self):
        frames = bounce()
        for i, frame in enumerate(frames):
            if i % 2 == 0:
                frame['t'] += 0.0005
                dt = frame['t'] - frames[CONTACT]['t']
                frame['height'] = 12 + (-500 if dt < 0 else 360) * dt - 400 * dt**2
        result = fit_bounce(frames, CONTACT)
        self.assertAlmostEqual(result['ratio'], 0.72)
        later = next(row for row in result['sensitivity'] if row['shift'] == 1)
        delta = 1 / 60 + 0.0005
        self.assertAlmostEqual(later['ratio'], (360 - 800 * delta) / (500 + 800 * delta))

    def test_noisy_window_reports_pixel_residuals(self):
        frames = bounce()
        frames[7]['height'] += 1
        result = fit_bounce(frames, CONTACT)
        arc = result['incoming']
        a, b, c = arc['coeff']
        errors = []
        for frame in frames[arc['start']:arc['end'] + 1]:
            dt = frame['t'] - result['t0']
            errors.append(abs(frame['height'] - (a * dt**2 + b * dt + c)))
        self.assertGreater(arc['rmse'], 0)
        self.assertAlmostEqual(arc['rmse'], (sum(x**2 for x in errors) / len(errors))**0.5)
        self.assertAlmostEqual(arc['max_abs_error'], max(errors))

    def test_contact_deformation_and_adjacent_blur_excluded(self):
        frames = bounce()
        for i, why in [(14, 'blur'), (16, 'contact'), (17, 'blur')]:
            frames[i].update(reliable=False, reason=why, height=5000)
        result = fit_bounce(frames, CONTACT)
        self.assertEqual(result['incoming']['end'], 13)
        self.assertEqual(result['outgoing']['start'], 18)
        self.assertAlmostEqual(result['ratio'], 0.72)

    def test_no_bridging_over_occlusion(self):
        for i in [CONTACT - 1, CONTACT, CONTACT + 2]:
            with self.subTest(i=i):
                frames = bounce()
                frames[i].update(reliable=False, reason='occluded', height=None)
                self.check_refusal(frames, 'gap')

    def test_exclusions_cannot_skip_gaps_in_flight(self):
        frames = bounce()
        frames[20].update(reliable=False, reason='blur')
        self.check_refusal(frames, 'gap')

    def test_invalid_or_missing_heights(self):
        for height in [None, float('nan'), float('inf')]:
            frames = bounce()
            frames[12]['height'] = height
            self.check_refusal(frames, 'gap')

    def test_unordered_duplicate_or_irregular_timestamps(self):
        for t in [0.0, 8/60, 9.7/60, float('nan'), float('inf'), None, 'unknown']:
            frames = bounce()
            frames[9]['t'] = t
            self.check_refusal(frames, 'timing')
        frames = bounce()
        frames[9]['timing_ok'] = False
        self.check_refusal(frames, 'timing')

    def test_five_samples_required_on_both_sides(self):
        frames = bounce()
        self.check_refusal(frames[:20], 'insufficient', window=5)
        self.check_refusal(frames[11:], 'insufficient', contact=4, window=5)
        self.check_refusal(frames, 'insufficient', window=4)
        result = fit_bounce(frames[10:21], 5, 5)
        self.assertAlmostEqual(result['ratio'], 0.72)
        self.assertTrue(any(row['reason'] == 'insufficient' for row in result['sensitivity']))

    def test_no_impact(self):
        self.check_refusal([], 'contact')
        self.check_refusal(bounce(), 'contact', contact=-1)
        self.check_refusal(bounce(), 'contact', contact=31)

    def test_pass_through_is_not_a_bounce(self):
        # The ball continues downward. A naive absolute ratio would report 100%.
        self.check_refusal(bounce(e=-1), 'direction')

    def test_superelastic_fixture_is_not_clipped(self):
        self.assertAlmostEqual(fit_bounce(bounce(e=1.2), CONTACT)['ratio'], 1.2)


if __name__ == '__main__':
    unittest.main()
