# -*- coding: utf-8 -*-
"""Vignettes pour la photo-interpretation. T : 200 points d'apprentissage par date (nouveaux, homogenes, a plus de 300 m des points V). V : 200 premiers points de validation."""
import os, glob, sys
import numpy as np, geopandas as gpd, pandas as pd, rasterio
from rasterio.warp import transform as wt
from scipy.ndimage import uniform_filter
from pyproj import Transformer
from PIL import Image, ImageDraw
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.dirname(P); C = os.path.join(P, '09_Training_Samples', 'Chips'); G = os.path.join(P, '09_Training_Samples', 'Samples.gpkg'); X0, Y1 = 709245, 7961635
cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); rd = lambda f: rasterio.open(os.path.join(P, f)).read()
S2 = glob.glob(os.path.join(R, 'DEVOIR GADAL DECEMBRE', 'Image Sentinel 2', '*.SAFE', 'GRANULE', '*', 'IMG_DATA'))[0]; f10 = lambda b: [x for x in glob.glob(os.path.join(S2, 'R10m', f'*_{b}_10m.jp2')) if not os.path.basename(x).startswith('._')][0]; f20 = lambda b: [x for x in glob.glob(os.path.join(S2, 'R20m', f'*_{b}_20m.jp2')) if not os.path.basename(x).startswith('._')][0]
SL = rd('14_Spatial_Analysis/Topography/21_Slope_30m.tif')[0]
def s2win(f, x, y, h):
    s = s2win.c.setdefault(f, None) or rasterio.open(f); s2win.c[f] = s; return s.read(1, window=rasterio.windows.from_bounds(x-h, y-h, x+h, y+h, s.transform), boundless=True, fill_value=0, out_shape=(130, 130), resampling=rasterio.enums.Resampling.nearest).astype('float32')
s2win.c = {}
st = lambda a, lo, hi: (np.clip((a-lo)/(hi-lo), 0, 1)*255).astype('uint8')
for d in ('2026-05-20', '2006-05-21', '1985-03-08'):
    y = d[:4]; a = rd(f'04_Preprocessing/01_Landsat_{d}_SR_6bands_30m.tif'); ok = a[0] != -9999; iso = rd(f'10_Classifications/ISODATA/09_Landsat_{d}_ISODATA_target8.tif')[0]; V = gpd.read_file(G, layer=f'Validation_Points_{y}'); v = np.c_[V.geometry.x, V.geometry.y]; nm = f'Training_Points_{y}'
    if nm not in set(gpd.list_layers(G).name):
        rng = np.random.default_rng(100+int(y)); rr, cc = np.indices(iso.shape); dc = np.hypot(X0+(cc+.5)*30-cx, Y1-(rr+.5)*30-cy); pts = []; src = []
        def draw(m, n, s):
            r, c = np.nonzero(m); k = 0
            for i in rng.permutation(len(r))[:20000]:
                p = (X0+(c[i]+.5)*30, Y1-(r[i]+.5)*30)
                if np.hypot(*(v-p).T).min() < 300 or (pts and np.hypot(*(np.array(pts)-p).T).min() < 300): continue
                pts.append(p); src.append(s); k += 1
                if k == n: break
        ks = range(1, iso.max()+1); n = 160//len(ks)
        for k in ks: q = iso == k; draw(q & (uniform_filter(q.astype('float32'), 3) > .75), n, f'cluster {k}')
        draw(ok & (dc < 12000), 200-len(pts), 'within 12 km of city centre'); o = rng.permutation(len(pts))
        t = gpd.GeoDataFrame({'Point_ID': [f'T{y}_{i+1:03d}' for i in range(len(o))], 'Origin': [src[i] for i in o]}, geometry=gpd.points_from_xy(*np.array(pts)[o].T), crs=32738); t.to_file(G, layer=nm, driver='GPKG')
    T = gpd.read_file(G, layer=nm)
    for kind, Q in (('T', T), ('V', V.iloc[:200])):
        for s0 in range(0, 200, 40):
            im = Image.new('RGB', (8*270, 5*152), 'white'); dr = ImageDraw.Draw(im)
            for i, g in enumerate(Q.geometry.iloc[s0:s0+40]):
                x, yy = g.x, g.y; r, c = int((Y1-yy)/30), int((x-X0)/30); w = 25; h = 750
                L = np.pad(a, ((0, 0), (w, w), (w, w)), constant_values=0)[:, r:r+2*w+1, c:c+2*w+1] if False else a[:, max(r-w, 0):r+w+1, max(c-w, 0):c+w+1]
                lw = np.stack([st(L[4], .07, .36), st(L[3], .12, .34), st(L[2], .025, .16)], -1); ln = np.stack([st(L[2], .02, .19), st(L[1], .02, .14), st(L[0], .005, .10)], -1); done = False
                if y == '2026':
                    n = np.stack([s2win(f10(b), x, yy, 500) for b in ('B04', 'B03', 'B02')], -1)
                    if n[65, 65].min() > 0: n = np.stack([st(n[..., 0], 1200, 3000), st(n[..., 1], 1250, 2500), st(n[..., 2], 1100, 2100)], -1); f = np.stack([st(s2win(f20('B11'), x, yy, 500), 1700, 4700), st(s2win(f10('B08'), x, yy, 500), 2000, 4600), n[..., 0]*0+st(s2win(f10('B04'), x, yy, 500), 1200, 2900)], -1); A, B_ = Image.fromarray(f), Image.fromarray(n); done = True; half = 65*15/500
                if not done: A, B_ = (Image.fromarray(k).resize((130, 130), Image.BICUBIC) for k in (lw, ln)); half = 1.6
                X, Y = (i % 8)*270, (i//8)*152
                for j, k in enumerate((A, B_)): im.paste(k, (X+j*132, Y+18)); u, z = X+j*132+65, Y+18+65; e = max(half, 2)+1; dr.rectangle((u-e, z-e, u+e, z+e), outline='yellow')
                N, S1, Gn = a[3, r, c], a[4, r, c], a[1, r, c]; R_ = a[2, r, c]; dr.text((X+2, Y+4), f'{s0+i+1}{"" if done or y != "2026" else "*"}  ndvi{(N-R_)/(N+R_):.2f} mw{(Gn-S1)/(Gn+S1):.2f} sl{SL[r, c]:.0f}', fill='black')
            im.save(os.path.join(C, f'{y}_{kind}_{s0//40+1}.png'))
    print(y, 'ok', len(T), flush=True)
