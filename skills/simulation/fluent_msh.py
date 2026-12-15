"""Write a rectilinear grid with cell zones as an Ansys Fluent ASCII mesh (.msh), read with /file/read-case.

    import fluent_msh
    zones = fluent_msh.write('base.msh', xe, ye, ze, Z, names, fluid={'air'}, tag=None)

xe, ye, ze: grid edges in mm (written in metres). Z: int array [nx, ny, nz], the zone code of each cell, an index
into names. fluid: the names that are fluid; every other zone is solid. One cell zone per name.
Faces: between two cells of one zone, or two fluid zones, 'int_...' interior; between two different zones where one
is solid, a wall '<lower>_<higher>' (Fluent adds the shadow side), so each zone pair has its own face zone and its
own boundary condition. Domain boundary: the z- face is 'bench_<zone>' (wall); the other sides are 'vent_<zone>'
(pressure-outlet) for a fluid and 'skin_<zone>' (wall) for a solid. tag(lo, hi, axis, coord) may return another
name for a wall face, to give one face its own zone (e.g. a face that gets foil).
On every face c0 is the cell of the lower zone code. FLIP reverses the node order of every face; with True, Fluent
2026 R1 read the mesh without handedness errors.
Mesh size: a 20 MB file for about 135,000 cells."""
import numpy as np

FLIP = True


def write(path, xe, ye, ze, Z, names, fluid, tag=None, title='Cartesian grid'):
    nx, ny, nz = Z.shape
    flat = Z.ravel(order='F')
    order = np.argsort(flat, kind='stable')
    cid = np.empty(flat.size, np.int64)
    cid[order] = np.arange(1, flat.size + 1)
    cid = cid.reshape(Z.shape, order='F')
    fl = np.array([n in fluid for n in names])

    def nid(i, j, k):
        return 1 + i + (nx + 1) * (j + (ny + 1) * k)

    groups = {}

    def put(key, n0, n1, n2, n3, c0, c1):
        groups.setdefault(key, []).append(np.stack([n0, n1, n2, n3, c0, c1], 1))

    for axis in range(3):
        n = Z.shape[axis]
        a1, a2 = [(1, 2), (0, 2), (0, 1)][axis]
        u, v = np.meshgrid(np.arange(Z.shape[a1]), np.arange(Z.shape[a2]), indexing='ij')
        u, v = u.ravel(), v.ravel()
        for f in range(n + 1):
            w = np.full_like(u, f)
            if axis == 0:
                q = [nid(w, u, v), nid(w, u + 1, v), nid(w, u + 1, v + 1), nid(w, u, v + 1)]       # normal +x
            elif axis == 1:
                q = [nid(u, w, v), nid(u, w, v + 1), nid(u + 1, w, v + 1), nid(u + 1, w, v)]       # normal +y
            else:
                q = [nid(u, v, w), nid(u + 1, v, w), nid(u + 1, v + 1, w), nid(u, v + 1, w)]       # normal +z

            def cells(ff):
                idx = [None] * 3
                idx[axis] = np.full_like(u, ff); idx[a1] = u; idx[a2] = v
                return cid[tuple(idx)], Z[tuple(idx)]
            if f == 0 or f == n:
                c, z = cells(0 if f == 0 else n - 1)
                # normal must point out of the domain: reverse at the low side
                qq = [q[0], q[3], q[2], q[1]] if f == 0 else q
                for zz in np.unique(z):
                    s = z == zz
                    nm = names[zz]
                    if axis == 2 and f == 0:
                        key = ('bench_' + nm, 'wall')
                    elif fl[zz]:
                        key = ('vent_' + nm, 'pressure-outlet')
                    else:
                        key = ('skin_' + nm, 'wall')
                    put(key, qq[0][s], qq[1][s], qq[2][s], qq[3][s], c[s], np.zeros(s.sum(), np.int64))
                continue
            ca, za = cells(f - 1)
            cb, zb = cells(f)
            # orient so that c0 has the lower zone code; the +axis normal points from a to b
            sw = za > zb
            c0 = np.where(sw, cb, ca); c1 = np.where(sw, ca, cb)
            m1 = np.where(sw, q[3], q[1]); m3 = np.where(sw, q[1], q[3])
            lo = np.minimum(za, zb); hi = np.maximum(za, zb)
            coord = (xe, ye, ze)[axis][f]
            for l, h in set(zip(lo.tolist(), hi.tolist())):
                s = (lo == l) & (hi == h)
                if l == h:
                    key = ('int_' + names[l], 'interior')
                elif fl[l] and fl[h]:
                    key = ('int_%s_%s' % (names[l], names[h]), 'interior')
                else:
                    t = tag(l, h, axis, coord) if tag else None
                    key = (t or '%s_%s' % (names[l], names[h]), 'wall')
                put(key, q[0][s], m1[s], q[2][s], m3[s], c0[s], c1[s])

    final = [(k[0], k[1], np.concatenate(r)) for k, r in groups.items()]
    final.sort(key=lambda r: (r[1] != 'interior', r[0]))
    BC = {'interior': 2, 'wall': 3, 'pressure-outlet': 5}
    nn = (nx + 1) * (ny + 1) * (nz + 1)
    nface = sum(len(r[2]) for r in final)
    X, Y, ZZ = np.meshgrid(xe / 1000, ye / 1000, ze / 1000, indexing='ij')
    xyz = np.stack([X.ravel(order='F'), Y.ravel(order='F'), ZZ.ravel(order='F')], 1)
    zones = []
    with open(path, 'w') as fh:
        fh.write('(0 "%s")\n(2 3)\n' % title)
        fh.write('(10 (0 1 %x 0 3))\n(12 (0 1 %x 0))\n(13 (0 1 %x 0))\n' % (nn, Z.size, nface))
        fh.write('(10 (1 1 %x 1 3)(\n' % nn)
        np.savetxt(fh, xyz, fmt='%.8e')
        fh.write('))\n')
        zid, first = 2, 1
        for zz, nm in enumerate(names):
            cnt = int((Z == zz).sum())
            if cnt == 0:
                continue
            fh.write('(12 (%x %x %x 1 4))\n' % (zid, first, first + cnt - 1))
            zones.append((zid, 'fluid' if fl[zz] else 'solid', nm))
            zid += 1; first += cnt
        first = 1
        for nm, typ, rows in final:
            if FLIP:
                rows = rows[:, [0, 3, 2, 1, 4, 5]]
            fh.write('(13 (%x %x %x %x 4)(\n' % (zid, first, first + len(rows) - 1, BC[typ]))
            np.savetxt(fh, rows, fmt='%x')
            fh.write('))\n')
            zones.append((zid, typ, nm))
            zid += 1; first += len(rows)
        for z in zones:
            fh.write('(45 (%d %s %s)())\n' % z)
    print('wrote', path, 'nodes', nn, 'faces', nface, 'cells', Z.size, 'zones', len(zones))
    return zones
