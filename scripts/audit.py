"""Recompute the cached speed ratio from raw observations, standard library only."""

import json
from math import fsum
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / 'public' / 'tracking.json'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def compare(label, actual, cached):
    check(abs(actual - cached) < 1e-6, f'{label} differs: {actual} vs {cached}')


def determinant(row1, row2, row3):
    a, b, c = row1
    d, e, f = row2
    g, h, i = row3
    return a * (e*i - f*h) - b * (d*i - f*g) + c * (d*h - e*g)


def velocity(case, side):
    fit = case['fit']
    arc = fit[side]
    frames, contact = case['frames'], case['contact']
    start, end = arc['start'], arc['end']
    check(0 <= start <= end < len(frames), 'Window outside the source sequence')
    check(end < contact if side == 'incoming' else start > contact, 'Window crosses impact')
    rows = frames[start:end + 1]
    check(len(rows) == fit['window'] >= 5 and all(row['reliable'] for row in rows),
          f'{side} requires a full window of consecutive reliable observations')
    t = [row['t'] - frames[contact]['t'] for row in rows]
    h = [case['ground_y'] - row['y'] for row in rows]

    # Normal equations for h = c + b*t + a*t². The velocity at t=0 is b.
    # Each entry of the Gram matrix is a sum of powers of the source times.
    sums = [fsum(x**n for x in t) for n in range(5)]
    gram = [sums[i:i+3] for i in range(3)]
    rhs = [fsum(x**n * y for x, y in zip(t, h)) for n in range(3)]
    # Cramer's rule replaces column 2 with rhs. The Gram matrix is symmetric.
    det = determinant(*gram)
    check(det > 0, 'Singular flight window')
    b = determinant(gram[0], rhs, gram[2]) / det
    compare(side, b, arc['velocity'])
    print(f'{side} [{start}..{end}] = {b:+.6f} px/source second')
    return b


def main():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    case = data['clean']
    fit = case['fit']
    check(fit['ok'] and fit['contact'] == case['contact'], 'No valid clean fit')
    compare('contact time', case['frames'][case['contact']]['t'], fit['t0'])
    incoming = velocity(case, 'incoming')
    outgoing = velocity(case, 'outgoing')
    check(incoming < 0 < outgoing, 'Expected descent followed by rebound')
    ratio = abs(outgoing / incoming)
    compare('ratio', ratio, fit['ratio'])
    print(f'Vertical speed retained = {ratio:.9f} ({ratio:.1%})')

    for name in ('gap', 'real'):
        case = data[name]
        fit = case['fit']
        impact = case['frames'][case['contact']]
        check(impact['y'] is None and not impact['reliable'], f'Unexpected {name} contact')
        check(not fit['ok'] and fit['reason'] == 'gap' and fit['ratio'] is None,
              f'{name} must withhold the speed ratio for a tracking gap')
        print(f"{name} withheld at frame {case['contact']} ({impact['reason']})")


if __name__ == '__main__':
    main()
