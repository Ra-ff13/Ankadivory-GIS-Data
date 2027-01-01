# -*- coding: utf-8 -*-
"""Etapes 23 et 24 : chaine de Markov et allocation spatiale CA-Markov (implementation Python documentee, differente du module CA_MARKOV de TerrSet).
Quantites : matrice observee sur T1 annees ramenee a T2 annees par P^(T2/T1) (generateur Q = log(P)/T1, termes negatifs hors diagonale mis a 0, lignes a somme nulle).
Potentiels de transition : gradient boosting (classe d'arrivee selon classe de depart et variables), calibre sur la periode PASSEE seulement.
Allocation : 10 iterations ; score = potentiel x (0.1 + 0.9 x part de la classe dans un voisinage 5x5) ; pour chaque classe de depart, les cellules de plus fort score changent.
Hypothese : le bati simule ne disparait pas ; seule la croissance NETTE donnee par Markov est allouee (les pertes observees sont surtout des erreurs de classification)."""
import os, json, csv, time
import numpy as np, rasterio
from scipy.linalg import logm, expm
from scipy.ndimage import distance_transform_edt, uniform_filter
from sklearn.ensemble import HistGradientBoostingClassifier
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); rd = lambda *f: rasterio.open(j(*f)).read(1); T0 = time.time()
N = ['Water', 'Rice Paddies', 'Other Croplands', 'Natural Vegetation', 'Bare Soil', 'Built-up Areas']; KM = .0009; J = json.load(open(j('13_Transition_Matrices', '18_Transition_Counts.json'))); Y = J['years']; C = {k: np.array(v, float) for k, v in J['counts'].items()}
prof = rasterio.open(j('10_Classifications', 'Final', '15_Landsat_2026-05-20_LULC.tif')).profile; L = {y: rd('10_Classifications', 'Final', f'15_Landsat_{d}_LULC.tif') for y, d in ((1985, '1985-03-08'), (2006, '2006-05-21'), (2026, '2026-05-20'))}; ok = (L[1985] > 0) & (L[2006] > 0) & (L[2026] > 0); from pyproj import Transformer; cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); _r, _c = np.indices(ok.shape); ok &= np.hypot(709245+(_c+.5)*30-cx, 7961635-(_r+.5)*30-cy) < 30000   # zone urbaine de 30 km

def table(f, R): open(j('20_Statistics', f), 'w', encoding='utf-8-sig', newline='').write('\n'.join(';'.join(str(round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for v in r) for r in R)+'\n')
def project(k, t):
    p = C[k]/C[k].sum(1, keepdims=True); Q = np.real(logm(p))/Y[k]; e = float(-np.minimum(Q-np.diag(np.diag(Q)), 0).sum()); Q = np.maximum(Q-np.diag(np.diag(Q)), 0); Q -= np.diag(Q.sum(1)); q = expm(Q*t); return q, e, float(abs(expm(Q*Y[k])-p).max())
now = {y: np.bincount(l[ok], minlength=7)[1:].astype(float) for y, l in L.items()}; H = 2046.38-2026.38
RUN = {'2026': ('1985-2006', 2006, Y['2006-2026']), '2046_S1_1985_2026': ('1985-2026', 2026, H), '2046_S2_2006_2026': ('2006-2026', 2026, H)}; Pm = {}; T = [['Simulation', 'Class', 'Start area (km2)', 'Expected area (km2)', 'Change (km2)', 'Observed area (km2)']]; info = {}
for n, (k, y0, t) in RUN.items():
    q, e, r = project(k, t); Pm[n] = q; ex = now[y0]@q; info[n] = {'calibration': k, 'start': y0, 'years_projected': t, 'negative_generator_mass_removed': e, 'max_abs_reconstruction_error': r}; table(f'23_Markov_Probability_{n}.csv', [['From / To']+N]+[[N[i]]+list(q[i]) for i in range(6)])
    for i in range(6): T.append([n, N[i], now[y0][i]*KM, ex[i]*KM, (ex[i]-now[y0][i])*KM, now[2026][i]*KM if n == '2026' else ''])
table('23_Markov_Expected_Areas.csv', T); [print(r) for r in T]; print(info, flush=True)
SL, EL, RO, UC, ST = (rd(*f).astype('float32') for f in (('14_Spatial_Analysis', 'Topography', '21_Slope_30m.tif'), ('14_Spatial_Analysis', 'Topography', '21_Elevation_30m.tif'), ('14_Spatial_Analysis', 'Distances', '21_Distance_Main_Roads_30m.tif'), ('14_Spatial_Analysis', 'Distances', '21_Distance_Urban_Centres_30m.tif'), ('14_Spatial_Analysis', 'Distances', '21_Distance_DEM_Streams_30m.tif')))
VN = ['Distance to existing built-up', 'Distance to water', 'Built-up share 11x11', 'Slope', 'Elevation', 'Distance to main roads (2026 network)', 'Distance to urban centres', 'Distance to streams', 'Initial class']; I = np.nonzero(ok.ravel())[0]
def feats(l): u = l == 6; return np.stack([distance_transform_edt(~u).astype('float32')*30, distance_transform_edt(l != 1).astype('float32')*30, uniform_filter(u.astype('float32'), 11), SL, EL, RO, UC, ST, l.astype('float32')], -1).reshape(-1, 9)[I]
def potential(y0, y1, X0, l0, tag):
    """apprend y0 -> y1, applique a l0 ; echantillon : au plus 25 000 cellules par couple de classes, poids = surface reelle"""
    a, b = L[y0].ravel()[I], L[y1].ravel()[I]; rng = np.random.default_rng(3); ids = []; w = []
    for i in range(1, 7):
        for k in range(1, 7):
            q = np.nonzero((a == i) & (b == k))[0]
            if len(q): s = rng.choice(q, min(len(q), 25000), replace=False); ids.append(s); w.append(np.full(len(s), len(q)/len(s)))
    ids, w = np.concatenate(ids), np.concatenate(w); m = HistGradientBoostingClassifier(max_iter=150, learning_rate=.1, max_leaf_nodes=31, min_samples_leaf=200, categorical_features=[8], random_state=3).fit(X0[ids], b[ids], sample_weight=w/w.mean())
    Xn = feats(l0); pr = np.zeros((len(I), 6), 'float32')
    for s in range(0, len(I), 1000000): pr[s:s+1000000][:, m.classes_.astype(int)-1] = m.predict_proba(Xn[s:s+1000000])
    f = np.full(ok.size, -9999, 'float32'); f[I] = pr[:, 5]; o = rasterio.open(j('16_CA_Markov', f'24_Urbanisation_Potential_{tag}.tif'), 'w', **dict(prof, dtype='float32', nodata=-9999)); o.write(f.reshape(ok.shape), 1); o.close(); print('potentiel', tag, int(time.time()-T0), 's', flush=True); return pr
def allocate(l0, q, pr, it=10, ban=None):
    s0 = l0.ravel()[I].astype(int); D = np.array([np.bincount(s0, minlength=7)[1:][i]*q[i] for i in range(6)]).round().astype(int); net = max(D[:, 5].sum()-D[5].sum(), 0); gross = D[:5, 5].sum(); D[:5, 5] = (D[:5, 5]*net/max(gross, 1)).astype(int); D[5, :5] = 0; cur = l0.copy(); moved = np.zeros(len(I), bool); order = [5, 0, 1, 4, 2, 3]; short = 0
    for t in range(it):
        c = cur.ravel()[I]; new = c.copy(); taken = moved.copy(); nb = {}
        for k in order: nb[k] = uniform_filter((cur == k+1).astype('float32'), 5).ravel()[I]
        for k in order:
            for i in range(6):
                if i == k or D[i, k] == 0: continue
                n = D[i, k]*(t+1)//it-D[i, k]*t//it; m = (s0 == i+1) & ~taken
                if ban is not None and k == 5: m &= ~ban
                z = np.nonzero(m)[0]; n = min(n, len(z))
                if n == 0: continue
                sc = pr[z, k]*(.1+.9*nb[k][z]); s = z[np.argpartition(-sc, n-1)[:n]]; new[s] = k+1; taken[s] = True
        moved = taken; cur.ravel()[I] = new
    return cur
def save(a, n): os.makedirs(j('16_CA_Markov'), exist_ok=True); o = rasterio.open(j('16_CA_Markov', n), 'w', **prof); o.write(np.where(ok, a, 0).astype('uint8'), 1); o.close()
def agree(sim, obs, st):
    s, o, i = (a[ok].astype(int) for a in (sim, obs, st)); M = np.bincount(o*7+s, minlength=49).reshape(7, 7)[1:, 1:]/len(s); qd = abs(M.sum(0)-M.sum(1)).sum()/2; td = 1-np.trace(M); u = lambda a: a == 6; nU = ~u(i); h = (nU & u(o) & u(s)).sum(); mi = (nU & u(o) & ~u(s)).sum(); fa = (nU & ~u(o) & u(s)).sum(); H_ = ((o != i) & (s == o)).sum(); W = ((o != i) & (s != i) & (s != o)).sum(); MI = ((o != i) & (s == i)).sum(); FA = ((o == i) & (s != i)).sum()
    return [1-td, td, qd, td-qd, H_/max(H_+W+MI+FA, 1), h*KM, mi*KM, fa*KM, h/max(h+mi+fa, 1), (u(s) & u(o)).sum()*2/max(u(s).sum()+u(o).sum(), 1)]
X85 = feats(L[1985]); p26 = potential(1985, 2006, X85, L[2006], '2026'); s26 = allocate(L[2006], Pm['2026'], p26); save(s26, '24_CA_Markov_Simulated_2026.tif'); print('simulation 2026', int(time.time()-T0), flush=True)
rng = np.random.default_rng(5); rnd = allocate(L[2006], Pm['2026'], rng.random((len(I), 6)).astype('float32'))
R = [['Model', 'Overall agreement', 'Total disagreement', 'Quantity disagreement', 'Allocation disagreement', 'Figure of Merit, all changes', 'New built-up: hits (km2)', 'misses (km2)', 'false alarms (km2)', 'Figure of Merit, new built-up', 'Built-up overlap (F1)']]+[[n]+agree(a, L[2026], L[2006]) for n, a in (('CA-Markov 2026', s26), ('Persistence (no change after 2006)', L[2006]), ('Markov quantities with random potential', rnd))]
table('24_Simulation_2026_Validation.csv', R); [print(r) for r in R]
u0, uo, us = L[2006] == 6, L[2026] == 6, s26 == 6; e = np.where(u0 & uo, 1, np.where(~u0 & uo & us, 2, np.where(~u0 & uo & ~us, 3, np.where(~u0 & ~uo & us, 4, 5)))); save(e, '24_Simulation_2026_Errors.tif')
del X85, rnd, p26
X06 = feats(L[2006]); p46 = potential(2006, 2026, X06, L[2026], '2046'); del X06
rr, cc = np.indices(ok.shape); ban = (np.hypot(709245+(cc+.5)*30-float(__import__('os').environ['SITE_X']), 7961635-(rr+.5)*30-float(__import__('os').environ['SITE_Y'])) < 1000).ravel()[I]
T = [['Scenario', 'Built-up 2046 (km2)', 'New built-up 2026-2046 (km2)', 'from Rice (km2)', 'from Other Croplands (km2)', 'from Natural Vegetation (km2)', 'from Bare Soil (km2)', 'from Water (km2)', 'Built-up within 1 km of the site (%)', 'within 5 km of the site (%)']]; ds = np.hypot(709245+(cc+.5)*30-float(__import__('os').environ['SITE_X']), 7961635-(rr+.5)*30-float(__import__('os').environ['SITE_Y'])); A = L[2026]
def row(n, a): nw = ok & (a == 6) & (A != 6); T.append([n, (ok & (a == 6)).sum()*KM, nw.sum()*KM]+[(nw & (A == k)).sum()*KM for k in (2, 3, 4, 5, 1)]+[(a[ok & (ds < r)] == 6).mean()*100 for r in (1000, 5000)])
row('Observed 2026', A); SC = {}
for n, q, b in (('S1_1985_2026', Pm['2046_S1_1985_2026'], None), ('S2_2006_2026', Pm['2046_S2_2006_2026'], None), ('S3_Heritage_Buffer', Pm['2046_S2_2006_2026'], ban)): a = allocate(A, q, p46, ban=b); save(a, f'24_CA_Markov_2046_{n}.tif'); SC[n] = a; row(n, a); print(n, int(time.time()-T0), flush=True)
table('24_Scenarios_2046.csv', T); [print(r) for r in T]
z = np.where(A == 6, 1, np.where((SC['S1_1985_2026'] == 6) & (SC['S2_2006_2026'] == 6), 2, np.where(SC['S2_2006_2026'] == 6, 3, np.where(SC['S1_1985_2026'] == 6, 4, 5)))); save(z, '24_Urban_2046_Scenario_Comparison.tif')
json.dump({'markov': info, 'drivers': VN, 'neighbourhood': '5x5', 'iterations': 10, 'allocation_order': [N[k] for k in (5, 0, 1, 4, 2, 3)], 'potential_model': 'HistGradientBoosting, 150 iterations, 31 leaves', 'calibration_2026': '1985 and 2006 only', 'built_up_rule': 'no loss of built-up, net Markov growth allocated', 'limitation': 'road network and urban centres are those of 2026'}, open(j('16_CA_Markov', '24_Parameters.json'), 'w'), indent=1); print('OK')
