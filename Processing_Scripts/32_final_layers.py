# -*- coding: utf-8 -*-
"""Couches pour les dernieres cartes : points d'apprentissage et de test par date, masques de validite ; ajout au GeoPackage de synthese."""
import os, geopandas as gpd, pandas as pd, rasterio, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); G = j('09_Training_Samples', 'Samples.gpkg'); O = j('09_Training_Samples', '08_Samples_For_Maps.gpkg'); F = j('28_Final_Results', 'Ankadivory_GIS_Main_Vectors.gpkg'); A = set(gpd.list_layers(G).name)
for y, d in (('1985', '1985-03-08'), ('2006', '2006-05-21'), ('2026', '2026-05-20')):
    g = pd.concat([gpd.read_file(G, layer=n)[['Point_ID', 'Class_ID', 'Use', 'Interpreter', 'geometry']] for n in (f'Training_Points_{y}', f'Validation_Points_{y}', f'Training_Water_{y}', f'Training_Built_{y}', f'Training_Bare_{y}') if n in A]); g = g[g.Class_ID.notna()]; g['Class_ID'] = g.Class_ID.astype(int); g['Role'] = np.where(g.Use == 'Training', 'Training', 'Test'); print(y, g.Role.value_counts().to_dict())
    g.to_file(O, layer=f'Samples_{y}', driver='GPKG'); g.to_file(F, layer=f'Samples_{y}', driver='GPKG')
    s = rasterio.open(j('04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')); a = np.where((s.read() != -9999).all(0), 1, 2).astype('uint8'); o = rasterio.open(j('04_Preprocessing', f'01_Landsat_{d}_Validity.tif'), 'w', **dict(s.profile, count=1, dtype='uint8', nodata=0)); o.write(a, 1); o.close(); print('valide %', (a == 1).mean()*100)
for l in ('Study_Extents', 'Archaeological_Site'): gpd.read_file(j('02_Study_Areas', 'Study_Areas.gpkg'), layer=l).to_file(F, layer=l, driver='GPKG')
print(list(gpd.list_layers(F).name)); print('OK')
