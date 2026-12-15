# Runs inside Ansys Fluent (tested on 2026 R1), through its built-in settings API (the `solver` object): sets up a
# steady conjugate heat-transfer case with natural convection and radiation, solves it in chunks until the monitored
# temperatures stop changing, and writes the results. Started by fluent_run.sh, whose one-line journal sets RUN_DIR
# and exec()s this file. Reads RUN_DIR/cfg.json; writes RUN_DIR/setup.log (ends with DONE), <name>_hist.json,
# <name>_cells.json (cell temperature and centroid per zone) and <name>.cas.h5.
#
# Every setting is wrapped and logged as ok or FAIL, and the children of objects whose names are not certain are
# logged, so a wrong name in another Fluent version is found from setup.log instead of by guessing.
#
# cfg.json, with the mesh zones named as fluent_msh.py names them:
# {"name": "base", "T0": 300.0, "radiation": true,
#  "materials": {"petg": [1270, 1200, 0.20]},                 # solid: density, specific heat, conductivity (SI)
#  "zone_material": {"petg": "petg", "pcb": "fr4"},           # every solid zone
#  "sources": {"soc": [0.75, 2.1e-7]},                        # zone: [W, zone volume m3]
#  "skin_h": 5.0, "skin_eps": 0.9, "bench_h": 10.0,           # outside: convection W/m2K, emissivity; bench contact
#  "eps": 0.9, "low_eps": {"floor_top": 0.05},                # inside emissivity; faces with foil (name contains)
#  "monitor": ["sensor", "soc", "air"],                        # zones whose mean temperature is the convergence test
#  "iters": 3000, "chunk": 50, "tol": 0.01}                   # K change over one chunk
import json, os, time, traceback
import numpy as np

D = RUN_DIR  # noqa: F821  (set by the journal)
cfg = json.load(open(os.path.join(D, 'cfg.json')))
LOG = open(os.path.join(D, 'setup.log'), 'w')


def log(*a):
    LOG.write(' '.join(str(x) for x in a) + '\n')
    LOG.flush()


def setp(label, fn):
    try:
        fn()
        log('ok  ', label)
        return True
    except Exception as e:
        log('FAIL', label, repr(e)[:400])
        return False


s = solver  # noqa: F821  (Fluent's settings root)
st = s.setup
T0 = cfg.get('T0', 300.0)
out_name = os.path.join(D, cfg['name'])
try:
    # models: energy, laminar natural convection, gravity along -z, Boussinesq air
    setp('energy', lambda: setattr(st.models.energy, 'enabled', True))
    setp('laminar', lambda: setattr(st.models.viscous, 'model', 'laminar'))
    og = st.general.operating_conditions
    setp('gravity', lambda: og.gravity.set_state({'enable': True, 'components': [0.0, 0.0, -9.81]}))
    setp('operating temperature', lambda: setattr(og, 'operating_temperature', T0))
    if cfg.get('radiation', True):
        setp('DO radiation', lambda: setattr(st.models.radiation, 'model', 'discrete-ordinates'))
        setp('radiation every 5 iterations', lambda: setattr(st.models.radiation.solve_frequency, 'iteration_interval', 5))
    air = st.materials.fluid['air']
    setp('air Boussinesq', lambda: air.density.set_state({'option': 'boussinesq', 'value': 1.177}))
    setp('air expansion 1/T0', lambda: air.therm_exp_coeff.set_state({'option': 'constant', 'value': 1.0 / T0}))
    # solid materials and zones
    for m, (rho, cp, k) in cfg['materials'].items():
        setp('create ' + m, lambda m=m: st.materials.solid.create(m))
        mm = st.materials.solid[m]
        setp('properties ' + m, lambda mm=mm, rho=rho, cp=cp, k=k: (
            mm.density.set_state({'option': 'constant', 'value': rho}),
            mm.specific_heat.set_state({'option': 'constant', 'value': cp}),
            mm.thermal_conductivity.set_state({'option': 'constant', 'value': k})))
    solids = list(st.cell_zone_conditions.solid.keys())
    fluids = list(st.cell_zone_conditions.fluid.keys())
    log('solids', solids, 'fluids', fluids)
    for z in solids:
        setp('material ' + z, lambda z=z: setattr(st.cell_zone_conditions.solid[z].general, 'material',
                                                  cfg['zone_material'][z]))
    # heat sources, W/m3
    for z, (watts, vol) in cfg.get('sources', {}).items():
        zs = st.cell_zone_conditions.solid[z]
        setp('source on ' + z, lambda zs=zs: setattr(zs.sources, 'enable', True))
        setp('source %s %.3g W' % (z, watts), lambda zs=zs, q=watts / vol:
             zs.sources.terms.set_state({'energy': [{'option': 'value', 'value': q}]}))
        setp('source read back ' + z, lambda zs=zs: log('  ', zs.sources.terms.get_state()))
    # walls: outer skin loses heat by convection and radiation to the room; bench is a contact coefficient
    walls = list(st.boundary_conditions.wall.keys())
    log('walls', walls)
    for w in walls:
        wb = st.boundary_conditions.wall[w]
        if w.startswith('skin_'):
            setp('skin ' + w, lambda wb=wb: wb.thermal.set_state({
                'thermal_condition': 'Mixed', 'heat_transfer_coeff': cfg.get('skin_h', 5.0), 'free_stream_temp': T0,
                'external_emissivity': cfg.get('skin_eps', 0.9), 'ext_rad_temperature': T0}))
        elif w.startswith('bench_'):
            setp('bench ' + w, lambda wb=wb: wb.thermal.set_state({
                'thermal_condition': 'Convection', 'heat_transfer_coeff': cfg.get('bench_h', 10.0),
                'free_stream_temp': T0}))
        if cfg.get('radiation', True):
            eps = cfg.get('eps', 0.9)
            for key, e in cfg.get('low_eps', {}).items():
                if key in w:
                    eps = e
            setp('emissivity %s %.2f' % (w, eps), lambda wb=wb, eps=eps: setattr(wb.radiation, 'internal_emissivity', eps))
    for p in st.boundary_conditions.pressure_outlet.keys():
        po = st.boundary_conditions.pressure_outlet[p]
        setp('vent backflow T ' + p, lambda po=po: setattr(po.thermal, 'backflow_total_temperature', T0))
    # solve: coupled, in chunks, until every monitored zone changes less than tol over one chunk
    sol = s.solution
    setp('coupled', lambda: setattr(sol.methods.p_v_coupling, 'flow_scheme', 'Coupled'))
    setp('initialize', lambda: sol.initialization.standard_initialize())
    svd = s.fields.solution_variable_data
    mon = [z for z in solids + fluids if any(k in z for k in cfg['monitor'])]

    def mean_rise(z):
        return float(np.mean(svd.get_data(variable_name='SV_T', zone_names=[z], domain_name='mixture')[z])) - T0

    t, hist, prev = time.time(), [], None
    for chunk in range(cfg['iters'] // cfg['chunk']):
        setp('iterate', lambda: sol.run_calculation.iterate(iter_count=cfg['chunk']))
        now = {z: mean_rise(z) for z in mon}
        hist.append(now)
        log('iter %d' % ((chunk + 1) * cfg['chunk']), ' '.join('%s %.3f' % kv for kv in now.items()))
        json.dump(hist, open(out_name + '_hist.json', 'w'))
        if prev and max(abs(now[k] - prev[k]) for k in now) < cfg['tol']:
            log('converged: change below', cfg['tol'], 'K over', cfg['chunk'], 'iterations')
            break
        prev = now
    log('solve seconds', round(time.time() - t))
    # results: every cell's temperature and centroid, per zone; velocities in the fluids
    res = {}
    for z in solids + fluids:
        try:
            g = lambda v: np.asarray(svd.get_data(variable_name=v, zone_names=[z], domain_name='mixture')[z]).tolist()
            res[z] = {'T': g('SV_T'), 'c': g('SV_CENTROID')}
            if z in fluids:
                for comp in ('SV_U', 'SV_V', 'SV_W'):
                    res[z][comp] = g(comp)
            log('data', z, len(res[z]['T']), 'mean rise %.3f' % (float(np.mean(res[z]['T'])) - T0))
        except Exception as e:
            log('FAIL data', z, repr(e)[:300])
    json.dump(res, open(out_name + '_cells.json', 'w'))
    setp('write case and data', lambda: s.file.write(file_type='case-data', file_name=out_name + '.cas.h5'))
except Exception:
    log('ERR', traceback.format_exc())
log('DONE')
LOG.close()
