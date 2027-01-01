# -*- coding: utf-8 -*-
"""Le relief separe-t-il la ville des fonds de vallee dans le groupe ISODATA 5 ? Ville : moins de 5 km du centre. Ailleurs : plus de 15 km."""
import os
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from pyproj import Transformer
from sklearn.metrics import roc_auc_score
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rd = lambda f: rasterio.open(f'{P}/{f}').read(1)
V = {n: rd(f'14_Spatial_Analysis/{f}/21_{n}_30m.tif') for f, n in (('Topography', 'Slope'), ('Topography', 'Height_Above_Nearest_Stream'), ('Topography', 'Topographic_Position_Index_1km'), ('Distances', 'Distance_Water'), ('Distances', 'Distance_Main_Roads'), ('Distances', 'Distance_Urban_Centres'))}
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); r, c = np.indices(V['Slope'].shape); d = np.hypot(709245+(c+.5)*30-cx, 7961635-(r+.5)*30-cy); out = []
for y in ('1985-03-08', '2006-05-21', '2026-05-20'):
    g = rd(f'10_Classifications/ISODATA/09_Landsat_{y}_ISODATA_5groups.tif') == 5; a, b = g & (d < 5000), g & (d > 15000)
    for n, v in V.items():
        if n == 'Distance_Urban_Centres': continue
        q = roc_auc_score(np.r_[np.ones(a.sum()), np.zeros(b.sum())], np.r_[v[a], v[b]]); out.append({'Date': y, 'Variable': n, 'Median_City': np.median(v[a]), 'Median_Elsewhere': np.median(v[b]), 'AUC': q, 'Separability': max(q, 1-q)})
t = pd.DataFrame(out).round(3); t.to_csv(f'{P}/20_Statistics/21_Terrain_Separability_Test.csv', sep=';', index=False); print(t.to_string(index=False))
s = gpd.read_file(f'{P}/02_Study_Areas/Study_Areas.gpkg', layer='Archaeological_Site').geometry.iloc[0]; i, j = int((7961635-s.y)/30), int((s.x-709245)/30); w = {n: round(float(v[i, j]), 1) for n, v in V.items()}; print('Ankadivory', w)
pd.DataFrame([{'Site_ID': 'ANK_001', **w}]).to_csv(f'{P}/20_Statistics/21_Site_Terrain_Distances.csv', sep=';', index=False)
