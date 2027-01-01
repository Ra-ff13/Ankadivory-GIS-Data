# -*- coding: utf-8 -*-
"""Etape 8 : plan d'echantillonnage (venv_ankadivory). Aucune classe n'est attribuee ici.
Validation : 300 points par date, aleatoires et stratifies (6 groupes spectraux x 50), espaces de 500 m au moins.
Les groupes (k-means) servent seulement a repartir les points ; ce n'est pas une classification du projet."""
import os, json
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree
from sklearn.cluster import KMeans
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.join(PRJ, '09_Training_Samples', 'Samples.gpkg')
if os.path.exists(G): raise SystemExit('Samples.gpkg existe deja : arret pour ne pas effacer vos saisies')
K, N, DMIN = 6, 50, 500; info = {}
for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
    y = d[:4]; rng = np.random.default_rng(int(y))
    with rasterio.open(os.path.join(PRJ, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as s: a = s.read(); T = s.transform; crs = s.crs
    ok = a[0] != -9999; inner = binary_erosion(ok, np.ones((3, 3)), iterations=3)      # 90 m au moins d'un pixel masque
    x = a[:, ok].T.astype('float64'); mu, sd = x.mean(0), x.std(0); km = KMeans(K, n_init=5, random_state=0).fit((x[rng.choice(len(x), 100000, replace=False)]-mu)/sd)
    lab = np.zeros(ok.shape, 'int8')
    lab[ok] = np.concatenate([km.predict((q-mu)/sd) for q in np.array_split(x, 20)]) + 1
    pts, rows = [], []
    for k in np.argsort([(lab == i+1).sum() for i in range(K)]) + 1:      # groupes rares d'abord
        r, c = np.nonzero((lab == k) & inner); n = 0
        for i in rng.permutation(len(r)):
            p = T * (c[i]+.5, r[i]+.5)
            if pts and np.min(np.hypot(*(np.array(pts)-p).T)) < DMIN: continue
            pts.append(p); rows.append({'Stratum': int(k)}); n += 1
            if n == N: break
        assert n == N, (d, k, n)
    o = rng.permutation(len(pts)); g = gpd.GeoDataFrame([rows[i] for i in o], geometry=gpd.points_from_xy(*np.array(pts)[o].T), crs=crs)
    g.insert(0, 'Point_ID', [f'V{y}_{i+1:03d}' for i in range(len(g))])
    g['Class_ID'] = pd.array([None]*len(g), dtype='Int32'); g['Confidence'] = pd.array([None]*len(g), dtype='Int32')
    for f in ('Interpreter', 'Reference_Image', 'Comments'): g[f] = pd.Series([None]*len(g), dtype='str')
    g.to_file(G, layer=f'Validation_Points_{y}', driver='GPKG')
    t = gpd.GeoDataFrame({'Class_ID': pd.array([], dtype='Int32'), 'Interpreter': pd.Series([], dtype='str'), 'Reference_Image': pd.Series([], dtype='str'), 'Comments': pd.Series([], dtype='str')}, geometry=gpd.GeoSeries([], crs=crs), crs=crs)
    t.to_file(G, layer=f'Training_Polygons_{y}', driver='GPKG', geometry_type='Polygon')
    w = {int(k): round(float((lab[ok] == k).mean()), 5) for k in range(1, K+1)}; dd = cKDTree(np.array(pts)).query(np.array(pts), k=2)[0][:, 1].min()
    info[y] = {'points': len(g), 'stratum_area_share': w, 'min_distance_m': round(float(dd), 1)}; print(y, info[y])
json.dump({'strata': K, 'points_per_stratum': N, 'min_distance_m': DMIN, 'dates': info, 'note': 'Strata shares are needed for area-weighted accuracy'}, open(os.path.join(PRJ, '24_Processing_Parameters', '08_sampling_design.json'), 'w'), indent=2)
