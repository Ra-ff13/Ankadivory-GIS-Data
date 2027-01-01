# -*- coding: utf-8 -*-
"""Distance aux cours d'eau derives du relief (bassin minimal 0.9 km2), et mesure de l'inegalite de saisie d'OpenStreetMap."""
import os
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt as edt, zoom
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = 300
with rasterio.open(f'{P}/04_Preprocessing/DEM_padded/streams.tif') as s: st = s.read(1); T = s.transform
sm = (st > 0) & (st < 65535); d = edt(~sm, sampling=30)[M:-M, M:-M].astype('float32')
with rasterio.open(f'{P}/14_Spatial_Analysis/Topography/21_Slope_30m.tif') as s: ok = s.read(1) != -9999; pr = s.profile
d[~ok] = -9999
with rasterio.open(f'{P}/14_Spatial_Analysis/Distances/21_Distance_DEM_Streams_30m.tif', 'w', **pr) as w: w.write(d, 1); w.set_band_description(1, 'Distance_DEM_Streams'); w.update_tags(UNIT='m')
v = d[ok]; q = np.percentile(v, [2, 50, 98]); f = f'{P}/20_Statistics/21_Terrain_Distance_Statistics.csv'; t = pd.read_csv(f, sep=';'); t = t[t.Variable != 'Distance_DEM_Streams']
pd.concat([t, pd.DataFrame([{'Variable': 'Distance_DEM_Streams', 'Unit': 'm', 'Min': v.min(), 'P2': q[0], 'Median': q[1], 'Mean': v.mean(), 'P98': q[2], 'Max': v.max(), 'Valid_Pixels': v.size}]).round(3)]).to_csv(f, sep=';', index=False)
osm = rasterize(gpd.read_file(f'{P}/14_Spatial_Analysis/OSM_2026.gpkg', layer='waterways').geometry, st.shape, transform=T, fill=0, all_touched=True).astype(bool)
def cells(m, k=333): m = m[M:-M, M:-M]; return np.array([m[i:i+k, j:j+k].mean()*100 for i in range(0, 2997, k) for j in range(0, 2997, k)])      # carres de 10 km
a, b = cells(osm), cells(sm); print('part de pixels en cours d eau par carre de 10 km (en pourcent) : OSM min %.2f mediane %.2f max %.2f | relief min %.2f mediane %.2f max %.2f' % (a.min(), np.median(a), a.max(), b.min(), np.median(b), b.max())); print('mediane distance', q[1])
s = gpd.read_file(f'{P}/02_Study_Areas/Study_Areas.gpkg', layer='Archaeological_Site').geometry.iloc[0]; x = float(d[int((7961635-s.y)/30), int((s.x-709245)/30)]); print('site', x)
g = f'{P}/20_Statistics/21_Site_Terrain_Distances.csv'; z = pd.read_csv(g, sep=';'); z['Distance_DEM_Streams'] = round(x, 1); z.to_csv(g, sep=';', index=False)
