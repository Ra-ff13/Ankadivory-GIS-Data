# -*- coding: utf-8 -*-
"""Etape 5 : indices spectraux sur les reflectances corrigees (Python de venv_ankadivory)."""
import os, glob, json
import numpy as np, pandas as pd, rasterio
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATES = ['1985-03-08', '2006-05-21', '2026-05-20']; ND = -9999.0; L = 0.5
SITE = (float(__import__('os').environ['SITE_X']), float(__import__('os').environ['SITE_Y']))      # EPSG:32738
def ratio(a, b):                    # division protegee : NaN si le denominateur est nul
    out = np.full(a.shape, np.nan, 'float32'); np.divide(a, b, out=out, where=np.abs(b) > 1e-6); return out
def indices(B, G, R, N, S1, S2):
    x = ratio(2*S1, S1+N); y = ratio(N, N+R) + ratio(G, G+S1)
    return {'NDVI': ratio(N-R, N+R), 'NDBI': ratio(S1-N, S1+N), 'NDWI': ratio(G-N, G+N), 'MNDWI': ratio(G-S1, G+S1), 'NDMI': ratio(N-S1, N+S1),
            'BSI': ratio((S1+R)-(N+B), (S1+R)+(N+B)), 'UI': ratio(S2-N, S2+N), 'SAVI': ratio(N-R, N+R+L)*(1+L), 'IBI': ratio(x-y, x+y)}
rows, site, hist = [], [], {}
for d in DATES:
    with rasterio.open(os.path.join(PRJ, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as s:
        a = s.read(); prof = s.profile; ok = a[0] != ND; r, c = s.index(*SITE)
    bands = [np.where(ok, b, np.nan) for b in a]
    site.append({'Date': d, **{k: float(b[r, c]) for k, b in zip(('BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2'), bands)}})
    for name, v in indices(*bands).items():
        good = np.isfinite(v); z = v[good]
        out = os.path.join(PRJ, '08_Spectral_Indices', f'05_Landsat_{d}_{name}.tif')
        if not os.path.exists(out):
            p = {**prof, 'count': 1, 'nodata': ND, 'dtype': 'float32'}
            with rasterio.open(out, 'w', **p) as o: o.write(np.where(good, v, ND).astype('float32'), 1); o.set_band_description(1, name); o.update_tags(DATE=d, INDEX=name)
        q = np.percentile(z, [1, 2, 50, 98, 99])
        rows.append([name, d, z.min(), z.max(), z.mean(), q[2], z.std(), q[1], q[3], z.size, int((ok & ~good).sum())])
        site[-1][name] = float(v[r, c]); hist[name, d] = np.histogram(z, bins=200, range=(-1.5 if name == 'SAVI' else -1, 1.5 if name == 'SAVI' else 1), density=True)
df = pd.DataFrame(rows, columns=['Index', 'Date', 'Min', 'Max', 'Mean', 'Median', 'Std', 'P2', 'P98', 'Valid_Pixels', 'Undefined_Pixels']).round(4).sort_values(['Index', 'Date'])
df.to_csv(os.path.join(PRJ, '20_Statistics', '05_Spectral_Indices_Statistics.csv'), sep=';', index=False)
sd = pd.DataFrame(site).round(4); sd.to_csv(os.path.join(PRJ, '20_Statistics', '05_Site_Pixel_Values.csv'), sep=';', index=False)
names = ['NDVI', 'NDBI', 'NDWI', 'MNDWI', 'NDMI', 'BSI', 'UI', 'SAVI', 'IBI']
fig, ax = plt.subplots(3, 3, figsize=(11, 9))
for n, x in zip(names, ax.flat):
    for d, col, ls in zip(DATES, ('#2c7fb8', '#fd8d3c', '#b30000'), ('-', '--', '-')):
        h, e = hist[n, d]; x.plot((e[1:]+e[:-1])/2, h, color=col, ls=ls, lw=1.3, label=d)
    sub = df[df.Index == n]; m = 0.1; x.set_xlim(sub.P2.min()-m*2, sub.P98.max()+m*2); x.set_title(n, fontsize=11); x.set_xlabel('Index value'); x.set_ylabel('Density'); x.spines[['top', 'right']].set_visible(False)
ax[0, 0].legend(frameon=False, fontsize=8); fig.suptitle('Distribution of spectral indices, Landsat extent, 1985 - 2006 - 2026'); fig.tight_layout()
fig.savefig(os.path.join(PRJ, '20_Statistics', '05_Spectral_Indices_Histograms.png'), dpi=200)
c = df.pivot(index='Index', columns='Date', values='Median').loc[names]
json.dump({'SAVI_L': L, 'IBI': 'Xu (2008), band-ratio form', 'nodata': ND, 'inputs': DATES}, open(os.path.join(PRJ, '24_Processing_Parameters', '05_spectral_indices.json'), 'w'), indent=2)
print(df.to_string(index=False)); print(sd.T.to_string()); print(c.to_string())
