# -*- coding: utf-8 -*-
"""Decrit chaque groupe ISODATA : reflectances, indices, surface, presence dans le centre d'Antananarivo et masque d'eau QA."""
import os, sys, glob
import numpy as np, pandas as pd, rasterio
from pyproj import Transformer
from scipy.ndimage import uniform_filter
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = int(sys.argv[1]) if len(sys.argv) > 1 else 8; out = []
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91)      # centre-ville (Haute-Ville), rayon 3 km
for d, pre in (('1985-03-08', 'LT05*19850308*'), ('2006-05-21', 'LT05*20060521*'), ('2026-05-20', 'LC09*20260520*')):
    with rasterio.open(f'{P}/04_Preprocessing/01_Landsat_{d}_SR_6bands_30m.tif') as s: a = s.read(); T = s.transform
    with rasterio.open(f'{P}/10_Classifications/ISODATA/09_Landsat_{d}_ISODATA_target{K}.tif') as s: c = s.read(1)
    ix = {k: rasterio.open(f'{P}/08_Spectral_Indices/05_Landsat_{d}_{k}.tif').read(1) for k in ('NDVI', 'MNDWI', 'NDMI', 'BSI', 'UI')}
    with rasterio.open(glob.glob(f'{P}/03_Original_Data/Landsat/{pre}/*QA_PIXEL.TIF')[0]) as s:
        co, ro = round((T.c-s.transform.c)/30), round((s.transform.f+1e7-T.f)/30); q = s.read(1, window=((ro, ro+c.shape[0]), (co, co+c.shape[1])))
    rr, cc = np.indices(c.shape); city = ((T.c+(cc+.5)*30-cx)**2 + (T.f-(rr+.5)*30-cy)**2) < 3000**2; ok = c > 0
    for k in range(1, c.max()+1):
        m = c == k; sh = m.sum()/ok.sum(); same = uniform_filter(m.astype('float32'), 3)[m].mean()
        out.append({'Date': d, 'Cluster': k, 'Area_pct': 100*sh, **{b: a[i][m].mean() for i, b in enumerate(('BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2'))}, **{n: v[m].mean() for n, v in ix.items()},
                    'QA_Water_pct': 100*((q[m] & 128) > 0).mean(), 'City_Share_pct': 100*(m & city).sum()/(ok & city).sum(), 'City_Enrichment': (m & city).sum()/(ok & city).sum()/sh, 'Local_Homogeneity': same})
t = pd.DataFrame(out).round(4); t.to_csv(f'{P}/20_Statistics/09_ISODATA_Cluster_Description_target{K}.csv', sep=';', index=False); print(t.round(3).to_string(index=False))
