# -*- coding: utf-8 -*-
"""Etape 20 : population WorldPop 2025 (R2025A v1, 100 m, contrainte aux zones baties) et liens avec bati et rizieres de 2026.
Chaque cellule WorldPop est affectee a la cellule de 480 m qui contient son centre : la somme des habitants est conservee."""
import os, ssl, certifi, urllib.request, hashlib, json, numpy as np, geopandas as gpd, rasterio
from rasterio.windows import from_bounds
from scipy.stats import spearmanr
from pyproj import Transformer
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); N = 'mdg_pop_2025_CN_100m_R2025A_v1.tif'; U = 'https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/MDG/v1/100m/constrained/'+N; F = j('03_Original_Data', 'WorldPop', N); os.makedirs(os.path.dirname(F), exist_ok=True)
if not os.path.exists(F):
    r = urllib.request.urlopen(urllib.request.Request(U, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300, context=ssl.create_default_context(cafile=certifi.where())); d = r.read(); print('recu', r.status, r.headers.get('Content-Type'), len(d)/1e6, 'Mo', flush=True); assert d[:2] in (b'II', b'MM'), d[:200]; open(F, 'wb').write(d)
s = rasterio.open(F); print(s.crs, s.res, s.shape, 'nodata', s.nodata, flush=True); tot = 0.
for _, w in s.block_windows(1): a = s.read(1, window=w, masked=True); tot += float(a.filled(0).clip(0).sum(dtype='float64'))
print('Madagascar, total', round(tot/1e6, 2), 'millions', flush=True)
json.dump({'url': U, 'sha256': hashlib.sha256(open(F, 'rb').read()).hexdigest(), 'national_total': tot}, open(j('24_Processing_Parameters', '20_worldpop_source.json'), 'w'), indent=1)
w = from_bounds(47.1, -19.35, 47.95, -18.45, s.transform).round_offsets().round_lengths(); a = s.read(1, window=w, masked=True).filled(0).clip(0).astype('float64'); T = s.window_transform(w); r, c = np.indices(a.shape); X, Y = Transformer.from_crs(s.crs, 32738, always_xy=True).transform(T.c+(c+.5)*T.a, T.f+(r+.5)*T.e)
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); SX, SY = float(__import__('os').environ['SITE_X']), float(__import__('os').environ['SITE_Y']); dc = np.hypot(X-cx, Y-cy); ds = np.hypot(X-SX, Y-SY)
def table(f, R): open(j('20_Statistics', f), 'w', encoding='utf-8-sig', newline='').write('\n'.join(';'.join(str(round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for v in q) for q in R)+'\n'); [print([round(float(v), 3) if isinstance(v, (float, np.floating)) else v for v in q]) for q in R]
L = rasterio.open(j('10_Classifications', 'Final', '15_Landsat_2026-05-20_LULC.tif')).read(1); rr, cc = np.indices(L.shape); xl, yl = 709245+(cc+.5)*30, 7961635-(rr+.5)*30; dl = np.hypot(xl-cx, yl-cy); dls = np.hypot(xl-SX, yl-SY); ok = L > 0
R = [['Zone', 'Population 2025', 'Zone area (km2)', 'Density (inhabitants/km2)', 'Built-up 2026 (km2)', 'Built-up share (%)', 'Rice 2026 (km2)', 'Rice share (%)', 'Inhabitants per km2 of built-up']]
for n, D, M, lo, hi in [(f'{q}-{k} km from the city centre', dc, dl, q*1e3, k*1e3) for q, k in ((0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (0, 30))]+[(f'Within {k} km of Ankadivory', ds, dls, -1, k*1e3) for k in (.5, 1, 2, 5)]:
    p = a[(D > lo if lo > 0 else D >= 0) & (D <= hi)].sum(); A = np.pi*(hi**2-max(lo, 0)**2)/1e6; z = (M >= max(lo, 0)) & (M <= hi) & ok; f = [(L[z] == k).mean() for k in (6, 2)]; R.append([n, p, A, p/A, f[0]*A, f[0]*100, f[1]*A, f[1]*100, p/(f[0]*A) if f[0] > 0 else ''])
table('20_Population_Zones.csv', R)
g = gpd.read_file(j('14_Spatial_Analysis', '22_Grid_480m.gpkg')); cen = g.geometry.centroid; K = lambda x, y: (np.floor((x-709245)/480).astype(int), np.floor((7961635-y)/480).astype(int)); gx, gy = K(cen.x.values, cen.y.values); S = {}; ix, iy = K(X, Y); G = np.zeros((iy.max()+2, ix.max()+2)); m = (ix >= 0) & (iy >= 0); np.add.at(G, (iy[m], ix[m]), a[m]); g['Population_2025'] = G[gy, gx].round(2); g['Density_2025'] = (g.Population_2025/.2304).round(1); print('grille : somme', g.Population_2025.sum(), 'points en 30 km', a[dc < 30000].sum(), 'cellules sans habitant (%)', (g.Population_2025 == 0).mean()*100)
B = [['Variable', 'Pearson r with density', 'Spearman rho with density', 'Spearman rho, cells beyond 10 km']]; far = g.Dist_City > 10000
rl = {}
for n, k in (('Rice_2026', 2), ('Crops_2026', 3)): q = (L == k).astype('float32'); h, wd = (v//16 for v in L.shape); q = q[:h*16, :wd*16].reshape(h, 16, wd, 16).mean((1, 3))*100; g[n] = q[gy, gx].round(3)
for v in ('Built_2026', 'Built_2006', 'Change_2006_2026', 'Rice_2026', 'Rice_2006', 'Dist_City', 'Dist_Roads', 'Slope'): B.append([v, np.corrcoef(g[v], g.Density_2025)[0, 1], spearmanr(g[v], g.Density_2025)[0], spearmanr(g[v][far], g.Density_2025[far])[0]])
table('20_Population_Correlations.csv', B)
q = np.digitize(g.Rice_2026, [.5, 10, 30, 60]); C = [['Rice share of the 480 m cell in 2026', 'Cells', 'Mean density (inhabitants/km2)', 'Median density', 'Mean built-up share (%)', 'Mean distance to centre (km)']]+[[t, int((q == i).sum()), g.Density_2025[q == i].mean(), g.Density_2025[q == i].median(), g.Built_2026[q == i].mean(), g.Dist_City[q == i].mean()/1e3] for i, t in enumerate(('0-0.5 %', '0.5-10 %', '10-30 %', '30-60 %', '> 60 %'))]; table('20_Population_By_Rice_Share.csv', C)
g = g[['Population_2025', 'Density_2025', 'Built_2026', 'Built_2006', 'Rice_2026', 'Rice_2006', 'Dist_City', 'geometry']]; g.to_file(j('14_Spatial_Analysis', '20_Population_Grid_480m.gpkg'), layer='Population_480m', driver='GPKG'); g.to_file(j('28_Final_Results', 'Ankadivory_GIS_Main_Vectors.gpkg'), layer='Population_Grid_480m', driver='GPKG'); print(np.percentile(g.Density_2025, [5, 25, 50, 75, 90, 95, 99, 100])); print('OK')
