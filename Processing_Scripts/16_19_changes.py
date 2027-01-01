# -*- coding: utf-8 -*-
"""Etapes 15 (cartes finales) a 19 : superficies, urbanisation, matrices de transition, rizieres.
Usage : python 16_19_changes.py ALGORITHME. Le meme algorithme est garde aux trois dates. Taches de moins de 4 pixels absorbees par leur voisinage."""
import os, sys, json, datetime
import numpy as np, geopandas as gpd, rasterio
from rasterio.features import sieve
from scipy.ndimage import distance_transform_edt, label
from pyproj import Transformer
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); ALG = sys.argv[1] if len(sys.argv) > 1 else 'MLP'
D = ['1985-03-08', '2006-05-21', '2026-05-20']; N = ['Water', 'Rice Paddies', 'Other Croplands', 'Natural Vegetation', 'Bare Soil', 'Built-up Areas']; COL = ['#1f78ff', '#a6e06f', '#ffe600', '#006400', '#8b5a2b', '#e31a1c']; X0, Y1 = 709245, 7961635; KM = .0009
yr = [datetime.date.fromisoformat(d) for d in D]; per = [(0, 1), (1, 2), (0, 2)]; ny = {p: (yr[p[1]]-yr[p[0]]).days/365.25 for p in per}; nm = {p: f'{D[p[0]][:4]}-{D[p[1]][:4]}' for p in per}
def table(f, R): open(j('20_Statistics', f), 'w', encoding='utf-8-sig', newline='').write('\n'.join(';'.join(str(round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for v in r) for r in R)+'\n')
L = []
for d in D:
    s = rasterio.open(j('10_Classifications', ALG, f'10_Landsat_{d}_{ALG}.tif')); prof = s.profile; a = s.read(1); b = sieve(a, 4, connectivity=8, mask=a > 0); b[a == 0] = 0; L.append(b)
    os.makedirs(j('10_Classifications', 'Final'), exist_ok=True); o = rasterio.open(j('10_Classifications', 'Final', f'15_Landsat_{d}_LULC.tif'), 'w', **prof); o.write(b, 1); o.update_tags(algorithm=ALG, sieve='4 pixels, 8-connected'); o.close()
def write(folder, f, a, dt='uint8', nod=0): os.makedirs(j(folder), exist_ok=True); a = a if a.ndim == 3 else a[None]; o = rasterio.open(j(folder, f), 'w', **dict(prof, count=len(a), dtype=dt, nodata=nod)); o.write(a.astype(dt)); o.close()
ok = (L[0] > 0) & (L[1] > 0) & (L[2] > 0); tot = ok.sum()*KM; print('algorithme', ALG, 'surface commune', round(tot, 1), 'km2', 'intervalles', {nm[p]: round(ny[p], 2) for p in per})
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); rr, cc = np.indices(ok.shape); dx = X0+(cc+.5)*30-cx; dy = Y1-(rr+.5)*30-cy; dist = np.hypot(dx, dy); site = np.hypot(X0+(cc+.5)*30-float(__import__('os').environ['SITE_X']), Y1-(rr+.5)*30-float(__import__('os').environ['SITE_Y']))
# --- 16 superficies cartographiees et estimees par l'echantillon aleatoire (avec erreur-type)
G = j('09_Training_Samples', 'Samples.gpkg'); D8 = json.load(open(j('24_Processing_Parameters', '08_sampling_design.json')))['dates']; T = [['Date', 'Class', 'Mapped area (km2)', 'Mapped area (ha)', 'Mapped share (%)', 'Sample-estimated share (%)', 'Standard error (points of %)', 'Reference points']]; ar = np.zeros((3, 6))
for i, d in enumerate(D):
    ar[i] = np.bincount(L[i][ok], minlength=7)[1:]*KM; g = gpd.read_file(G, layer=f'Validation_Points_{d[:4]}'); g = g[g.Class_ID.notna()]; W = {int(k): v for k, v in D8[d[:4]]['stratum_area_share'].items()}
    for k in range(6):
        e = v = 0
        for h, w in W.items(): q = (g.Class_ID[g.Stratum == h] == k+1).values; e += w*q.mean(); v += w*w*q.mean()*(1-q.mean())/max(len(q)-1, 1)
        T.append([d, N[k], ar[i, k], ar[i, k]*100, ar[i, k]/tot*100, e*100, np.sqrt(v)*100, int((g.Class_ID == k+1).sum())])
table('16_Land_Cover_Areas.csv', T)
for r in T: print(r)
ok &= dist < 30000; tot = ok.sum()*KM; print('ZONE URBAINE : 30 km autour du centre,', round(tot, 1), 'km2 ; hors de cette zone, trop de faux bati isole en 2006 pour comparer')
ar = np.array([np.bincount(l[ok], minlength=7)[1:]*KM for l in L]); table('16_Land_Cover_Areas_30km_zone.csv', [['Date', 'Class', 'Area (km2)', 'Area (ha)', 'Share (%)']]+[[D[i], N[k], ar[i, k], ar[i, k]*100, ar[i, k]/tot*100] for i in range(3) for k in range(6)]); print(ar.round(1))
# --- 17 gains, pertes, persistance, taux
T = [['Period', 'Years', 'Class', 'Start (km2)', 'End (km2)', 'Persistence (km2)', 'Gain (km2)', 'Loss (km2)', 'Net change (km2)', 'Net change (%)', 'Annual rate (%/year, compound)']]
for p in per:
    A, B = L[p[0]][ok], L[p[1]][ok]
    for k in range(1, 7):
        s, e, q = (A == k).sum()*KM, (B == k).sum()*KM, ((A == k) & (B == k)).sum()*KM; T.append([nm[p], ny[p], N[k-1], s, e, q, e-q, s-q, e-s, (e/s-1)*100, ((e/s)**(1/ny[p])-1)*100])
table('17_Change_Gains_Losses.csv', T)
for r in T:
    if r[2] in ('Built-up Areas', 'Rice Paddies'): print(r)
U = [l == 6 for l in L]; code = np.where(U[0] & U[1] & U[2], 1, np.where(~U[0] & U[1] & U[2], 2, np.where(~U[0] & ~U[1] & U[2], 3, np.where((U[0] | U[1]) & ~U[2], 4, 5)))); code[~ok] = 0; write('12_Change_Detection', '17_Urban_Expansion_1985_2026.tif', code); print('expansion km2', (np.bincount(code.ravel(), minlength=6)*KM).round(2))
write('12_Change_Detection', '17_Urban_Temporal_RGB_1985_2006_2026.tif', np.stack([np.where(ok, np.where(u, 255, 1), 0) for u in U]))
T = [['Date', 'Built-up (km2)', 'Patches', 'Mean patch (ha)', 'Largest patch share (%)', 'Edge density (m/ha of built-up)', 'Built-up within 10 km of centre (%)', 'Built-up share of the 0-5 km ring (%)', '5-10 km (%)', '10-20 km (%)', '20-30 km (%)', 'Built-up within 1 km of the site (%)', 'within 5 km of the site (%)']]
def frag(u): lb, n = label(u, np.ones((3, 3))); z = np.bincount(lb.ravel())[1:]; e = ((u[:, 1:] != u[:, :-1]).sum()+(u[1:] != u[:-1]).sum())*30; return n, z.mean()*.09, z.max()/z.sum()*100, e/(u.sum()*.09)
for i, d in enumerate(D):
    u = U[i] & ok; n, m, lp, ed = frag(u); T.append([d, u.sum()*KM, n, m, lp, ed, (u & (dist < 10000)).sum()/u.sum()*100]+[u[ok & (dist >= a) & (dist < b)].mean()*100 for a, b in ((0, 5e3), (5e3, 1e4), (1e4, 2e4), (2e4, 3e4))]+[u[ok & (site < q)].mean()*100 for q in (1000, 5000)])
table('17_Urban_Form.csv', T); [print(r) for r in T]
S = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']; sec = (((np.degrees(np.arctan2(dx, dy)) % 360)+22.5)//45).astype(int) % 8; T = [['Sector from the city centre (within 30 km)', 'Built-up 1985 (km2)', 'Built-up 2006 (km2)', 'Built-up 2026 (km2)', 'New 1985-2006 (km2)', 'New 2006-2026 (km2)']]
for k in range(8): q = ok & (sec == k) & (dist < 30000); T.append([S[k]]+[(U[i] & q).sum()*KM for i in range(3)]+[(q & ~U[0] & U[1]).sum()*KM, (q & ~U[1] & U[2]).sum()*KM])
table('17_Urban_Directions.csv', T); [print(r) for r in T]
# --- 18 matrices
MT = {}
for p in per:
    A, B = L[p[0]][ok], L[p[1]][ok]; M = np.bincount(A.astype(int)*7+B, minlength=49).reshape(7, 7)[1:, 1:]; MT[nm[p]] = M.tolist(); K = M*KM
    table(f'18_Transition_Area_km2_{nm[p]}.csv', [['From / To (km2)']+N+['Total']]+[[N[i]]+list(K[i])+[K[i].sum()] for i in range(6)]); table(f'18_Transition_Probability_{nm[p]}.csv', [['From / To (probability over the period)']+N]+[[N[i]]+list(M[i]/M[i].sum()) for i in range(6)]); print(nm[p], '\n', K.round(1))
json.dump({'classes': N, 'years': {nm[p]: ny[p] for p in per}, 'counts': MT}, open(j('13_Transition_Matrices', '18_Transition_Counts.json'), 'w'))
A, C = L[1], L[2]; tr = np.full(ok.shape, 7); 
for k, q in ((1, (A == 2) & (C == 6)), (2, (A == 3) & (C == 6)), (3, (A == 4) & (C == 6)), (4, (A == 5) & (C == 6)), (5, (A == 2) & (C == 5)), (6, (A == 1) & (C != 1))): tr[q] = k
tr[~ok] = 0; write('12_Change_Detection', '18_Major_Transitions_2006_2026.tif', tr)
r = [l == 2 for l in L]; rc = np.where(r[0] & r[1] & r[2], 1, np.where(r[2] & ~r[0], 2, np.where((r[0] | r[1]) & U[2], 3, np.where((r[0] | r[1]) & ~r[2], 4, 5)))); rc[~ok] = 0; write('12_Change_Detection', '19_Rice_Change_1985_2026.tif', rc); print('riz km2', (np.bincount(rc.ravel(), minlength=6)*KM).round(2))
# --- 19 rizieres et bati
T = [['Period', 'Distance to start-date built-up', 'Rice at start (km2)', 'Rice converted to built-up (km2)', 'Conversion rate (%)', 'All land converted to built-up in this ring (%)', 'Rice lost to all other classes (%)']]
for p in per[:2]:
    e = distance_transform_edt(~U[p[0]])*30; lo = 0
    for hi in (100, 250, 500, 1000, 5000, 1e9): q = ok & (e > lo) & (e <= hi); a = q & (L[p[0]] == 2); T.append([nm[p], f'{lo}-{hi} m' if hi < 1e9 else '> 5000 m', a.sum()*KM, (a & U[p[1]]).sum()*KM, U[p[1]][a].mean()*100, U[p[1]][q].mean()*100, (L[p[1]][a] != 2).mean()*100]); lo = hi
table('19_Rice_Conversion_By_Distance.csv', T); [print(x) for x in T]
T = [['Date', 'Rice (km2)', 'Patches', 'Mean patch (ha)', 'Largest patch share (%)', 'Edge density (m/ha)', 'Rice within 100 m of built-up (%)', '250 m', '500 m', '1000 m', 'Built-up within 250 m of rice (%)', 'All land within 250 m of rice (%)']]
for i, d in enumerate(D): q = r[i] & ok; e = distance_transform_edt(~U[i])*30; e2 = distance_transform_edt(~r[i])*30; T.append([d, q.sum()*KM, *frag(q)]+[(e[q] <= b).mean()*100 for b in (100, 250, 500, 1000)]+[(e2[U[i] & ok] <= 250).mean()*100, (e2[ok] <= 250).mean()*100])
table('19_Rice_Fragmentation_Proximity.csv', T); [print(x) for x in T]
# --- graphiques
plt.rcParams.update({'font.family': 'Arial', 'font.size': 10, 'text.color': 'black'}); f, ax = plt.subplots(1, 2, figsize=(11.5, 4.4), width_ratios=(1.5, 1))
for i, d in enumerate(D):
    b = ax[0].bar(np.arange(6)+(i-1)*.27, ar[i], .25, color=COL, edgecolor='black', linewidth=.5, alpha=(.45, .7, 1)[i])
    for k, v in enumerate(ar[i]): ax[0].text(k+(i-1)*.27, v+15, f'{v:.0f}', ha='center', fontsize=7)
ax[0].set_xticks(range(6), [n.replace(' ', '\n') for n in N]); ax[0].set_ylabel('Area (km²)'); ax[0].set_title('Mapped area within 30 km of the centre; bars: 1985, 2006, 2026', loc='left', fontsize=10); v = [r_[1:] for r_ in list(__import__('csv').reader(open(j('20_Statistics', '17_Urban_Directions.csv'), encoding='utf-8-sig'), delimiter=';'))[1:]]; v = np.array(v, float)
ax[1].bar(np.arange(8)-.2, v[:, 3], .38, color='#f4a582', edgecolor='black', linewidth=.5, label='1985-2006'); ax[1].bar(np.arange(8)+.2, v[:, 4], .38, color='#b2182b', edgecolor='black', linewidth=.5, label='2006-2026'); ax[1].set_xticks(range(8), S); ax[1].set_ylabel('New built-up area (km²)'); ax[1].set_title('New built-up by direction, within 30 km of the centre', loc='left', fontsize=10); ax[1].legend(frameon=False)
[a.spines[['top', 'right']].set_visible(False) for a in ax]; f.tight_layout(); f.savefig(j('20_Statistics', '16_Areas_And_Directions.png'), dpi=300); print('OK')
