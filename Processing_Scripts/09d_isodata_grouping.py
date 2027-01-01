# -*- coding: utf-8 -*-
"""Reunit les groupes ISODATA (8 vises) en 5 ensembles spectraux, avec les memes regles pour les trois dates.
Ces ensembles ne sont PAS les 6 classes du projet : rizieres, cultures et sols nus ne s'y separent pas."""
import os, json
import numpy as np, pandas as pd, rasterio
from pyproj import Transformer
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = pd.read_csv(f'{P}/20_Statistics/09_ISODATA_Cluster_Description_target8.csv', sep=';')
NAMES = {1: 'Water, wet and shaded surfaces', 2: 'Dense green vegetation', 3: 'Intermediate vegetation and crops', 4: 'Dry soil and sparse vegetation', 5: 'Built-up areas, valley floors and similar soils'}
def rule(r):                       # ordre des regles : la premiere vraie l'emporte
    if r.City_Enrichment > 10: return 5
    if r.SWIR1 < .11 and r.NDVI < .5: return 1
    if r.NDVI >= .65: return 2
    if r.BSI >= .13: return 4
    return 3
t['Group'] = t.apply(rule, axis=1); t['Group_Name'] = t.Group.map(NAMES); t.to_csv(f'{P}/20_Statistics/09_ISODATA_Cluster_Groups.csv', sep=';', index=False); rows = []
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91)
for d, g in t.groupby('Date'):
    with rasterio.open(f'{P}/10_Classifications/ISODATA/09_Landsat_{d}_ISODATA_target8.tif') as s: c = s.read(1); prof = s.profile; T = s.transform
    lut = np.zeros(256, 'uint8'); lut[g.Cluster] = g.Group; o = lut[c]
    with rasterio.open(f'{P}/10_Classifications/ISODATA/09_Landsat_{d}_ISODATA_5groups.tif', 'w', **prof) as w: w.write(o, 1); w.update_tags(DATE=d, METHOD='ISODATA, spectral groups', **{f'G{k}': v for k, v in NAMES.items()})
    rr, cc = np.nonzero(o == 5); dist = np.hypot(T.c+(cc+.5)*30-cx, T.f-(rr+.5)*30-cy); n = (o > 0).sum()
    rows += [{'Date': d, 'Group': k, 'Name': v, 'Clusters': ','.join(map(str, g[g.Group == k].Cluster)), 'Share_of_valid_pct': 100*(o == k).sum()/n, 'Beyond_15km_of_centre_pct': 100*(dist > 15000).mean() if k == 5 else np.nan} for k, v in NAMES.items()]
r = pd.DataFrame(rows).round(2); r.to_csv(f'{P}/20_Statistics/09_ISODATA_Groups_Summary.csv', sep=';', index=False); print(r.to_string(index=False))
json.dump({'target': 8, 'rules_in_order': ['City_Enrichment > 10 : group 5', 'SWIR1 < 0.11 and NDVI < 0.5 : group 1', 'NDVI >= 0.65 : group 2', 'BSI >= 0.13 : group 4', 'otherwise : group 3'], 'note': 'thresholds chosen after examining cluster means'}, open(f'{P}/24_Processing_Parameters/09d_isodata_grouping.json', 'w'), indent=2)
