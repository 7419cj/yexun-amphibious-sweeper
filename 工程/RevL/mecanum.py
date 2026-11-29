"""Four fixed 45-degree roller wheels. Body axes +forward, +left, +yaw CCW.
Wheel speed is positive when the wheel would propel the chassis forward.
FL FR RL RR. Inputs in m/s and rad/s. Outputs in rad/s, not drive commands.
"""
from math import isfinite, isclose
from itertools import product
from argparse import ArgumentParser
RADIUS = 0.155
LEVER = (0.946 + 1.090) / 2

def wheel_speeds(forward, left, yaw, maximum=None):
    if not all(isfinite(v) for v in (forward, left, yaw)):
        raise ValueError('Body velocity must be finite')
    spin = LEVER * yaw
    values = tuple(v / RADIUS for v in (forward-left-spin, forward+left+spin,
                                         forward+left-spin, forward-left+spin))
    if maximum is None:
        return values
    if not isfinite(maximum) or maximum <= 0:
        raise ValueError('Wheel limit must be finite and positive')
    scale = max(1.0, max(map(abs, values)) / maximum)
    return tuple(v / scale for v in values)

def body_speed(fl, fr, rl, rr):
    return (RADIUS*(fl+fr+rl+rr)/4, RADIUS*(-fl+fr+rl-rr)/4,
            RADIUS*(-fl+fr-rl+rr)/(4*LEVER))

def self_test():
    checks = 0
    for velocity in product((-.4,0,.4), repeat=3):
        recovered = body_speed(*wheel_speeds(*velocity))
        assert all(isclose(x,y,abs_tol=1e-12) for x,y in zip(velocity,recovered))
        limited = wheel_speeds(*velocity,maximum=2)
        assert max(map(abs,limited)) <= 2+1e-12
        checks += 1
    print(f'{checks} forward/inverse round trips and {checks} saturation checks passed')

if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('--twist', type=float, nargs=3, metavar=('FORWARD','LEFT','YAW'))
    ap.add_argument('--limit', type=float, default=None)
    args = ap.parse_args()
    if args.twist is None:
        self_test()
    else:
        print(dict(zip(('FL','FR','RL','RR'),wheel_speeds(*args.twist, maximum=args.limit))))
