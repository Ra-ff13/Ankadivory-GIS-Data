# -*- coding: utf-8 -*-
"""Etape 9f : planche 600 DPI des trois classifications non supervisees recodees, et couches du site web."""
import os, json, re
import numpy as np, pandas as pd, rasterio, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap; from matplotlib.patches import Patch, Rectangle
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '50_web_assets.py'); exec(open(_p, encoding='utf-8').read().split('\nfor y,d in DT.items()')[0])
M = [('KMeans', 'KMeans', 'K-means'), ('ISODATA', 'ISODATA', 'ISODATA'), ('SOM', 'SOM_Unsupervised', 'SOM')]; src = lambda n, fo, d: j('10_Classifications', fo, f'09e_Landsat_{d}_{n}_6classes.tif')
C = pd.read_csv(j('20_Statistics', '09e_Unsupervised_Comparison.csv'), sep=';', encoding='utf-8-sig'); LB = ['Water', 'Rice paddies', 'Other croplands', 'Natural vegetation', 'Bare soil', 'Built-up areas']; TD = {1985: '8 March 1985', 2006: '21 May 2006', 2026: '20 May 2026'}
plt.rcParams.update({'font.family': 'Times New Roman'}); f = plt.figure(figsize=(11.69, 13.2)); cm = ListedColormap([LU[i] for i in range(1, 7)])
f.text(.5, .972, 'Unsupervised classifications around Antananarivo, 1985, 2006 and 2026', ha='center', va='center', fontsize=17, fontweight='bold'); f.text(.5, .951, 'Spectral clusters assigned to the six land-cover classes', ha='center', va='center', fontsize=12.5)
for r, (n, fo, t) in enumerate(M):
    for c, (y, d) in enumerate(DT.items()):
        a = f.add_axes([.055+c*.313, .655-r*.283, .303, .268])
        with rasterio.open(src(n, fo, d)) as s: v = s.read(1, window=rasterio.windows.from_bounds(*B, s.transform))
        a.imshow(np.ma.masked_equal(v, 0), cmap=cm, vmin=.5, vmax=6.5, extent=[B[0], B[2], B[1], B[3]], interpolation='nearest'); a.set_xticks([]); a.set_yticks([]); q = C[(C.Date == d) & (C.Method == n)].iloc[0]
        a.text(.5, .012, f"Overall accuracy: {100*q['OA area-weighted']:.0f}%", transform=a.transAxes, ha='center', va='bottom', fontsize=10, bbox=dict(fc='w', ec='k', lw=.6, pad=2.5))
        if r == 0: a.set_title(TD[y], fontsize=13, fontweight='bold')
        if c == 0: a.set_ylabel(t, fontsize=13, fontweight='bold')
b = f.add_axes([.055, .012, .929, .068]); b.set_xlim(0, 1); b.set_ylim(0, 1); b.axis('off')
b.legend([Patch(fc=LU[i], ec='k', lw=.5) for i in range(1, 7)], LB, loc='upper left', ncol=3, fontsize=10.5, frameon=False, bbox_to_anchor=(-.01, 1.05), columnspacing=1.2, title='Land cover', title_fontproperties={'weight': 'bold', 'size': 11}, alignment='left')
L = 10000/60000*.303/.929; b.add_patch(Rectangle((.475, .62), L/2, .1, fc='k', ec='k', lw=.7)); b.add_patch(Rectangle((.475+L/2, .62), L/2, .1, fc='w', ec='k', lw=.7)); [b.text(.475+L*k, .8, s_, ha='center', fontsize=9.5) for k, s_ in ((0, '0'), (.5, '5'), (1, '10 km'))]
b.annotate('', xy=(.585, .98), xytext=(.585, .5), arrowprops=dict(arrowstyle='-|>', color='k', lw=1.6, mutation_scale=16)); b.text(.598, .72, 'N', fontsize=13, fontweight='bold', va='center')
b.text(1, .95, 'Data: Landsat 5 TM and Landsat 9 OLI-2, USGS Level 2, 30 m', ha='right', va='top', fontsize=9.5); b.text(1, .66, 'Coordinate system: WGS 84 / UTM zone 38S (EPSG:32738)', ha='right', va='top', fontsize=9.5); b.text(1, .37, 'Author: AMADOU Rafate', ha='right', va='top', fontsize=9.5)
o = j('21_Maps_and_Layouts', 'PNG_600DPI', '09e_Landsat_Unsupervised_1985_2006_2026.png'); f.savefig(o, dpi=600); f.savefig(j('24_Processing_Parameters', '09e_preview.png'), dpi=95)
pd_ = [x for x in os.listdir(j('21_Maps_and_Layouts')) if 'PDF' in x.upper()]
if pd_: f.savefig(j('21_Maps_and_Layouts', pd_[0], '09e_Landsat_Unsupervised_1985_2006_2026.pdf'), dpi=600)
for y, d in DT.items():
    for n, fo, t in M: warp(src(n, fo, d), f"cl_{ {'KMeans': 'KMeans', 'ISODATA': 'ISODATA6', 'SOM': 'SOMNS'}[n]}_{y}", pal(LU), 60)
js = json.load(open(j('24_Processing_Parameters', '09e_unsupervised.json')))['matrices_all_test_points']; key = {'KMeans': 'KMeans', 'ISODATA': 'ISODATA6', 'SOM': 'SOMNS'}
D = {'nonsup': [[r['Date'], key[r['Method']], int(r['Clusters']), r['OA area-weighted'], r['Kappa area-weighted'], r['Macro F1 all test points'], r['Classes missing']] for _, r in C.iterrows()]}
open(w('data', 'nonsupervise.js'), 'w', encoding='utf-8').write('// Classifications non supervisees : couches, bilan et matrices.\nwindow.ANK=window.ANK||{};\nObject.assign(ANK.couches,'+json.dumps(LAY, separators=(',', ':'))+');\nObject.assign(ANK.confusion,'+json.dumps({k.split('_')[0]+'_'+key[k.split('_')[1]]: v for k, v in js.items()}, separators=(',', ':'))+');\nANK.nonsup='+json.dumps(D['nonsup'])+';\n')
c2 = C.copy(); c2.to_csv(os.path.join(W, 'documents', 'classifications_non_supervisees.csv'), sep=';', index=False, encoding='utf-8-sig')
