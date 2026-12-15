"""Voxelise closed STL meshes onto a rectilinear grid, for a Cartesian CFD mesh (fluent_msh.py).

    import numpy as np, voxel
    tri = voxel.load_stl('PRX-0001_base_rev_A.stl', offset=(0, 0, -14))   # place the part as in the assembly, mm
    inside = voxel.solid(tri, xc, yc, zc)                                    # bool [nx, ny, nz] at cell centres

A cell is solid when its centre is inside the mesh, found by ray parity along z. The STL must be closed (as exported
for printing). Binary STL only. Take each part's offset from the CAD assembly, not by eye.
"""
import numpy as np


def load_stl(path, offset=(0.0, 0.0, 0.0)):
    """Triangles [n, 3 vertices, xyz] in mm, moved by offset."""
    b = open(path, 'rb').read()
    n = int(np.frombuffer(b[80:84], np.uint32)[0])
    t = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return t['v'].astype(float) + np.asarray(offset, float)


def solid(tri, xc, yc, zc):
    """Boolean [nx, ny, nz]: True where the cell centre (xc[i], yc[j], zc[k]) is inside the closed mesh."""
    nx, ny, nz = len(xc), len(yc), len(zc)
    hits = [[[] for _ in range(ny)] for _ in range(nx)]
    X = np.asarray(xc) + 1.234e-4          # jitter the rays slightly so they do not run along edges
    Y = np.asarray(yc) + 2.345e-4
    for a, b, c in tri:
        i0, i1 = np.searchsorted(X, min(a[0], b[0], c[0])), np.searchsorted(X, max(a[0], b[0], c[0]))
        j0, j1 = np.searchsorted(Y, min(a[1], b[1], c[1])), np.searchsorted(Y, max(a[1], b[1], c[1]))
        if i0 >= i1 or j0 >= j1:
            continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue                        # triangle seen edge-on from above
        px, py = np.meshgrid(X[i0:i1], Y[j0:j1], indexing='ij')
        l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / d
        l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any():
            continue
        z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        for ii, jj in zip(*np.nonzero(m)):
            hits[i0 + ii][j0 + jj].append(z[ii, jj])
    zc = np.asarray(zc)
    out = np.zeros((nx, ny, nz), bool)
    for i in range(nx):
        for j in range(ny):
            h = np.sort(hits[i][j])
            if len(h) % 2:
                h = h[:-1]                  # odd count: a grazing hit; drop the last
            for k in range(0, len(h), 2):
                out[i, j, (zc > h[k]) & (zc < h[k + 1])] = True
    return out


def edges(*segments):
    """Grid edges from segments (start, end, cells): finer where the geometry is thin, e.g.
    edges((-36, -32, 6), (-32, 32, 64), (32, 36, 6))."""
    e = [segments[0][0]]
    for a, b, n in segments:
        e += list(np.linspace(a, b, n + 1)[1:])
    return np.array(e, float)
