"""Example: build a Cartesian CFD mesh of a printed housing from its STLs and the board positions read from the CAD,
and write it for Fluent. Copy it beside the study and edit the parts, the grid and the boxes.

    python cfd_build_example.py base.msh            # also writes base_grid.npz, for plotting and source volumes

Without STL files (--demo) it builds a closed box with one board and one heat source, to check the tool chain.
"""
import sys
import numpy as np
import voxel
import fluent_msh

out = sys.argv[1]
demo = '--demo' in sys.argv

# Grid edges in mm: finer across thin walls, gaps and boards. Size the grid to the RAM that is free (see SKILL.md).
xe = voxel.edges((-36, -32, 6), (-32, 32, 64), (32, 36, 6))
ye = voxel.edges((-22.5, -18.5, 6), (-18.5, 18.5, 37), (18.5, 22.5, 6))
ze = voxel.edges((-14, -12, 2), (-12, 18, 30), (18, 20, 2))
xc, yc, zc = (xe[1:] + xe[:-1]) / 2, (ye[1:] + ye[:-1]) / 2, (ze[1:] + ze[:-1]) / 2

NAMES = ['air', 'shell', 'board', 'chip']      # zone codes 0, 1, 2, ...
FLUID = {'air'}
Z = np.zeros((len(xc), len(yc), len(zc)), int)

if demo:
    outer = (abs(xc[:, None, None]) < 36) & (abs(yc[None, :, None]) < 22.5) & (zc[None, None, :] > -14)
    inner = (abs(xc[:, None, None]) < 34) & (abs(yc[None, :, None]) < 20.5) & (zc[None, None, :] > -12) & \
        (zc[None, None, :] < 18)
    Z[outer & ~inner] = 1
else:
    # Each printed part's STL, at its offset in the assembly (from the CAD: occurrence transforms), mm
    PARTS = [('PRX-0001_tray_rev_A.stl', (0, 0, -14.0)), ('PRX-0002_body_rev_A.stl', (0, 0, 0.0))]
    for path, offset in PARTS:
        Z[voxel.solid(voxel.load_stl(path, offset), xc, yc, zc)] = 1


def box(code, x0, x1, y0, y1, z0, z1):
    """A board or package as a box, from its CAD bounding box. A box thinner than one cell still gets one cell."""
    m = []
    for c, a, b in ((xc, x0, x1), (yc, y0, y1), (zc, z0, z1)):
        s = (c > a) & (c < b)
        if not s.any():
            s[np.argmin(abs(c - (a + b) / 2))] = True
        m.append(s)
    Z[np.ix_(*m)] = code


box(2, -32.5, 32.5, -13.5, 16.5, 6.0, 7.5)     # board (from the CAD bounding box)
box(3, -13.0, 2.0, -7.0, 8.0, 7.5, 8.5)        # the chip that dissipates the power

print('cells', Z.size, {n: int((Z == i).sum()) for i, n in enumerate(NAMES)})
fluent_msh.write(out, xe, ye, ze, Z, NAMES, FLUID, title='example housing')
np.savez(out.replace('.msh', '_grid.npz'), xe=xe, ye=ye, ze=ze, Z=Z)
vol = (np.diff(xe)[:, None, None] * np.diff(ye)[None, :, None] * np.diff(ze)[None, None, :])[Z == 3].sum() * 1e-9
print('chip volume m3 (for the source in cfg.json): %.3g' % vol)
