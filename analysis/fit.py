"""Estimate vertical speed retention from two local free-flight arcs."""

import math
from numbers import Integral, Real

import numpy as np


MIN_FLIGHT = 5
MAX_EDGE_EXCLUSIONS = 2
EDGE_REASONS = {'contact', 'blur'}
CADENCE_TOLERANCE = 0.05  # Relative to the median frame interval of this clip.


def _column(frames, key):
    values = [frame.get(key) for frame in frames]
    if not all(isinstance(x, Real) and math.isfinite(x) for x in values):
        return None
    return np.asarray(values, dtype=float)


def _arc(frames, times, contact, side, window):
    """Return the nearest complete flight window, without crossing lost tracks."""
    first = contact + side
    for _ in range(MAX_EDGE_EXCLUSIONS):
        if not 0 <= first < len(frames):
            break
        frame = frames[first]
        if frame.get('reliable') or frame.get('reason') not in EDGE_REASONS:
            break
        first += side

    start, end = sorted((first, first + side * (window - 1)))
    if start < 0 or end >= len(frames):
        return None, 'insufficient'
    samples = frames[start:end + 1]
    heights = _column(samples, 'height')
    if heights is None or not all(frame.get('reliable') for frame in samples):
        return None, 'gap'

    # Solve in scaled time for conditioning, then report coefficients in
    # source seconds relative to contact. Each side has its own intercept.
    dt = times[start:end + 1] - times[contact]
    scale = np.max(np.abs(dt))
    basis = np.vander(dt / scale, 3)
    coeff, _, rank, _ = np.linalg.lstsq(basis, heights, rcond=None)
    residual = basis @ coeff - heights
    abc = coeff / np.array([scale**2, scale, 1])
    if rank != 3 or not np.isfinite(abc).all():
        return None, 'fit'
    return {
        'start': start, 'end': end, 'coeff': abc.tolist(),
        'velocity': float(abc[1]),
        'rmse': float(np.sqrt(np.mean(residual**2))),
        'max_abs_error': float(np.max(np.abs(residual))),
    }, None


def _ratio(incoming, outgoing, dt):
    """Evaluate both signed derivatives at the same candidate contact time."""
    vin = incoming['velocity'] + 2 * incoming['coeff'][0] * dt
    vout = outgoing['velocity'] + 2 * outgoing['coeff'][0] * dt
    # A zero slope may acquire a tiny numerical sign during least squares.
    if vin >= -1e-9 or vout <= 1e-9:
        return None, 'direction'
    ratio = abs(vout / vin)
    if not math.isfinite(ratio):
        return None, 'fit'
    return ratio, None


def fit_bounce(frames, contact, window=10):
    """Fit two independent quadratics to reliable, upward-positive pixel data.

    Frame numbers are zero-based, endpoints inclusive. Each frame supplies t
    (source seconds), height, reliable and reason. Set timing_ok=False if
    acquisition or duplicate checks invalidate the source clock. Report speeds
    in px/source second, never SI units. The contact observation is excluded.
    """
    contact = int(contact) if isinstance(contact, Integral) else None
    window = int(window) if isinstance(window, Integral) else None
    result = dict(ok=False, reason=None, contact=contact, t0=None, window=window,
                  ratio=None, incoming=None, outgoing=None, sensitivity=[])
    if contact is None or not 0 <= contact < len(frames):
        return {**result, 'reason': 'contact'}
    if window is None or window < MIN_FLIGHT:
        return {**result, 'reason': 'insufficient'}
    times = _column(frames, 't')
    if times is None or not all(f.get('timing_ok', True) for f in frames):
        return {**result, 'reason': 'timing'}
    result['t0'] = float(times[contact])
    intervals = np.diff(times)
    if len(intervals) < 2 * window:
        return {**result, 'reason': 'insufficient'}
    if np.any(intervals <= 0) or not np.allclose(
        intervals, np.median(intervals), rtol=CADENCE_TOLERANCE, atol=0
    ):
        return {**result, 'reason': 'timing'}

    impact = frames[contact]
    if not impact.get('reliable') and impact.get('reason') not in EDGE_REASONS:
        return {**result, 'reason': 'gap'}

    # Changing the assumed impact instant must never add a deformed contact
    # point to a flight fit. Keep the data fixed for the three evaluations.
    sizes = [window, window + 2]
    if window > MIN_FLIGHT:
        sizes.insert(1, max(MIN_FLIGHT, window - 2))
    for size in sizes:
        incoming, left_error = _arc(frames, times, contact, -1, size)
        outgoing, right_error = _arc(frames, times, contact, 1, size)
        error = left_error or right_error
        if size == window:
            if not error:
                ratio, error = _ratio(incoming, outgoing, 0)
            if error:
                return {**result, 'reason': error}
            result.update(ok=True, ratio=ratio, incoming=incoming, outgoing=outgoing)
        for shift in (-1, 0, 1):
            dt = float(times[contact + shift] - times[contact])
            ratio, reason = (None, error) if error else _ratio(incoming, outgoing, dt)
            result['sensitivity'].append(dict(window=size, shift=shift, ratio=ratio, reason=reason))
    return result
