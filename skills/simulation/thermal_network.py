"""Steady-state thermal resistance network, solved for many random draws of the unknown coefficients at once.

The first, cheap model of a thermal question. Nodes are lumps at one temperature (a board, the air of a chamber, a
wall); links are conductances in W/K (conduction k*A/L, convection h*A, linearised radiation about 6*eps*A at room
temperature); node 'room' (-1) is held at 0, so every result is a rise above room.

    import numpy as np, thermal_network as tn
    d = tn.Draws(n=200_000, seed=1)
    q_pi, h_in, h_out = d.u(0.45, 1.1), d.u(1.5, 6.0), d.u(7.0, 14.0)
    T = tn.solve({(0, 1): h_in * 0.002, (1, -1): h_out * 0.01}, {0: q_pi}, n_nodes=2)
    keep = tn.calibrate(T[:, 1], 4.5, 6.0)     # keep the draws that reproduce a measurement in hand
    print(tn.band(T[:, 1], keep))               # (10 %, median, 90 %) of the kept draws

Run this file for a two-chamber example.
"""
import numpy as np


class Draws:
    """Uniform draws of the unknown coefficients; use one Draws for every design variant, so variants are compared
    on the same draws."""

    def __init__(self, n=200_000, seed=1):
        self.n = n
        self.rng = np.random.default_rng(seed)

    def u(self, lo, hi):
        return self.rng.uniform(lo, hi, self.n)


def solve(G, q, n_nodes):
    """G: {(i, j): conductance W/K, scalar or array of draws}, j = -1 is room. q: {node: W}. Returns [draws, nodes]."""
    arrays = [np.asarray(v) for v in list(G.values()) + list(q.values())]
    N = max((a.size for a in arrays), default=1)
    M = np.zeros((N, n_nodes, n_nodes))
    for (i, j), g in G.items():
        g = np.broadcast_to(np.asarray(g, float), (N,))
        M[:, i, i] += g
        if j >= 0:
            M[:, j, j] += g
            M[:, i, j] -= g
            M[:, j, i] -= g
    b = np.zeros((N, n_nodes))
    for i, w in q.items():
        b[:, i] += np.broadcast_to(np.asarray(w, float), (N,))
    return np.linalg.solve(M, b[..., None])[..., 0]


def calibrate(predicted, lo, hi):
    """Mask of the draws whose prediction for an already-measured design lies inside the measured range."""
    keep = (predicted >= lo) & (predicted <= hi)
    if keep.sum() < 1000:
        raise ValueError('only %d draws reproduce the measurement: widen the ranges or fix the model' % keep.sum())
    return keep


def band(x, keep=None, p=(10, 50, 90)):
    x = x if keep is None else x[keep]
    return tuple(round(float(np.percentile(x, v)), 2) for v in p)


def drivers(result, keep, coefficients):
    """Correlation of a result with each coefficient over the kept draws: which unknown matters most."""
    return {k: round(float(np.corrcoef(v[keep], result[keep])[0, 1]), 2) for k, v in coefficients.items()}


if __name__ == '__main__':
    # Example: a board dissipating q in a chamber, a sensor in a second chamber below. The old design (one chamber)
    # was measured at 4.5 to 6 degC above room; the new design is predicted with the draws that reproduce it.
    d = Draws()
    c = dict(q=d.u(0.45, 1.1), h_in=d.u(1.5, 6.0), h_out=d.u(7.0, 14.0), vent=d.u(0.003, 0.03))
    old = solve({(0, 1): c['h_in'] * 0.004, (1, -1): c['h_out'] * 0.03 + c['vent']}, {0: c['q']}, 2)[:, 1]
    keep = calibrate(old, 4.5, 6.0)
    for name, g_floor in (('as designed', 0.02), ('insulated floor', 0.005)):
        T = solve({(0, 1): c['h_in'] * 0.004, (1, -1): c['h_out'] * 0.02 + c['vent'], (1, 2): g_floor,
                   (2, -1): c['h_out'] * 0.01}, {0: c['q']}, 3)
        print('%-16s sensor chamber rise, degC (10 %%, median, 90 %%): %s' % (name, band(T[:, 2], keep)))
    print('kept %d of %d draws; drivers of the old design:' % (keep.sum(), d.n), drivers(old, keep, c))
