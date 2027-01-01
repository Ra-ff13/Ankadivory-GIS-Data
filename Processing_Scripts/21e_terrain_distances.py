# -*- coding: utf-8 -*-
"""Decoupe le relief sur la grille Landsat, prepare OSM et calcule les distances (venv_ankadivory)."""
import os, json
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt as edt, uniform_filter
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); I = os.path.join(P, '04_Preprocessing', 'DEM_padded'); OS_ = os.path.join(P, '03_Original_Data', 'OpenStreetMap'); ND = -9999.
M = 300; ext = gpd.read_file(f'{P}/02_Study_Areas/Study_Areas.gpkg', layer='Study_Extents'); ext = ext[ext.Name == 'Landsat extent'].geometry.iloc[0]
rd = lambda n: rasterio.open(f'{I}/{n}.tif').read(1).astype('float32')
with rasterio.open(f'{I}/elevation.tif') as s: T = s.transform; sh = s.shape; crs = s.crs
T0 = from_origin(709245, 7961635, 30, 30); inside = rasterize([ext], (3080, 3066), transform=T0, fill=0).astype(bool); stats = []
def save(a, folder, name, unit, nd=ND):
    c = a[M:-M, M:-M].astype('float32'); c[~inside | ~np.isfinite(c)] = nd; v = c[c != nd]
    with rasterio.open(f'{P}/14_Spatial_Analysis/{folder}/21_{name}_30m.tif', 'w', driver='GTiff', height=3080, width=3066, count=1, dtype='float32', crs=crs, transform=T0, nodata=nd, compress='deflate', tiled=True) as w: w.write(c, 1); w.set_band_description(1, name); w.update_tags(UNIT=unit)
    q = np.percentile(v, [2, 50, 98]); stats.append({'Variable': name, 'Unit': unit, 'Min': v.min(), 'P2': q[0], 'Median': q[1], 'Mean': v.mean(), 'P98': q[2], 'Max': v.max(), 'Valid_Pixels': v.size}); return c
# --- OpenStreetMap vers GeoPackage EPSG:32738
G = os.path.join(P, '14_Spatial_Analysis', 'OSM_2026.gpkg'); L = {}
j = lambda n: json.load(open(f'{OS_}/osm_{n}.json', encoding='utf-8'))['elements']; ln = lambda g: [(p['lon'], p['lat']) for p in g if p]
def out(n, r): g = gpd.GeoDataFrame(r, geometry='geometry', crs=4326).to_crs(32738); g.to_file(G, layer=n, driver='GPKG'); L[n] = g; print(n, len(g))
for n, k in (('roads', 'highway'), ('waterways', 'waterway')): out(n, [{'osm_id': e['id'], 'osm_type': e['tags'][k], 'name': e['tags'].get('name'), 'geometry': LineString(ln(e['geometry']))} for e in j(n) if len(e.get('geometry', [])) > 1])
r = []
for e in j('water_areas'):
    if e['type'] == 'way': c = ln(e['geometry']); g = Polygon(c) if len(c) > 3 and c[0] == c[-1] else None
    else:
        ring = lambda role: unary_union(list(polygonize(unary_union([LineString(ln(m['geometry'])) for m in e['members'] if m.get('role') == role and len(m.get('geometry') or []) > 1])))) if any(m.get('role') == role and m.get('geometry') for m in e['members']) else None
        g = ring('outer'); h = ring('inner'); g = g.difference(h) if g is not None and h is not None else g
    if g is not None and not g.is_empty: r.append({'osm_id': e['id'], 'osm_type': e['tags'].get('water', 'unspecified'), 'name': e['tags'].get('name'), 'geometry': g.buffer(0)})
out('water_areas', r); out('places', [{'osm_id': e['id'], 'osm_type': e['tags']['place'], 'name': e['tags'].get('name'), 'population': e['tags'].get('population'), 'geometry': Point(e['lon'], e['lat'])} for e in j('places')])
# --- Relief
z = rd('elevation'); sl = rd('slope'); st = rd('streams'); E = save(z, 'Topography', 'Elevation', 'm'); SL = save(sl, 'Topography', 'Slope', 'degree')
for f, n, u in (('aspect', 'Aspect', 'degree, counter-clockwise from east'), ('profile_curvature', 'Profile_Curvature', '1/m'), ('tangential_curvature', 'Tangential_Curvature', '1/m'), ('flow_direction', 'Flow_Direction', 'GRASS code'), ('hillshade', 'Hillshade', '0-255')): save(rd(f), 'Topography', n, u)
acc = rd('flow_accumulation'); save(np.log10(np.abs(acc)+1), 'Topography', 'Log10_Flow_Accumulation', 'log10 cells')
save(z - uniform_filter(z, 33), 'Topography', 'Topographic_Position_Index_1km', 'm')
stream = np.isfinite(st) & (st > 0) & (st < 65535);   # 65535 = NoData GRASS
d, ix = edt(~stream, sampling=30, return_indices=True); H = save(z - z[tuple(ix)], 'Topography', 'Height_Above_Nearest_Stream', 'm')
# --- Distances
ras = lambda g, touched=True: rasterize(list(g.geometry), sh, transform=T, fill=0, all_touched=touched).astype(bool)
D = lambda m: edt(~m, sampling=30); MAIN = ['motorway', 'trunk', 'primary', 'secondary', 'tertiary']
ro = L['roads']; main = ro[ro.osm_type.str.replace('_link', '').isin(MAIN)]; ww, wa, pl = L['waterways'], L['water_areas'], L['places']; riv = ras(ww); assert len(main) and pl.osm_type.isin(['city', 'town']).any(), 'classes OSM non reconnues'
save(D(ras(main)), 'Distances', 'Distance_Main_Roads', 'm'); save(D(ras(ro)), 'Distances', 'Distance_All_Roads', 'm'); save(D(riv | ras(wa, False)), 'Distances', 'Distance_Water', 'm'); save(D(ras(pl[pl.osm_type.isin(['city', 'town'])])), 'Distances', 'Distance_Urban_Centres', 'm')
pd.DataFrame(stats).round(3).to_csv(f'{P}/20_Statistics/21_Terrain_Distance_Statistics.csv', sep=';', index=False); print(pd.DataFrame(stats).round(2).to_string(index=False))
# --- Controles
s = gpd.read_file(f'{P}/02_Study_Areas/Study_Areas.gpkg', layer='Archaeological_Site').geometry.iloc[0]; c, r_ = int((s.x-709245)/30), int((7961635-s.y)/30)
print('Ankadivory : altitude', E[r_, c], 'voisinage 3x3', E[r_-1:r_+2, c-1:c+2].mean(), 'pente', SL[r_, c], 'hauteur sur cours d eau', H[r_, c])
dr = edt(~riv, sampling=30)[M:-M, M:-M]; sm = stream[M:-M, M:-M] & inside; ds = edt(~stream, sampling=30)[M:-M, M:-M]; rm = ras(ww[ww.osm_type == 'river'])[M:-M, M:-M] & inside; rng = np.random.default_rng(0); y, x = np.nonzero(inside); k = rng.choice(len(y), 100000)
print('rivieres OSM a moins de 90 m d un cours d eau du relief : %.1f %% ; pixels au hasard : %.1f %%' % (100*(ds[rm] <= 90).mean(), 100*(ds[y[k], x[k]] <= 90).mean()))
print('pente mediane rivieres OSM', np.median(SL[rm]), 'ailleurs', np.median(SL[inside])); print('routes principales km', round(main.clip(ext).length.sum()/1000), 'toutes', round(ro.clip(ext).length.sum()/1000)); print(pl.osm_type.value_counts().to_dict(), pl[pl.osm_type.isin(['city', 'town'])].name.tolist())
