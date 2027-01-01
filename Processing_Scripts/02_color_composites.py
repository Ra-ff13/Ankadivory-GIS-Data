# -*- coding: utf-8 -*-
"""Etape 2 : compositions colorees (a lancer avec le Python de venv_ankadivory).
Etirement lineaire entre les percentiles 2 et 98 de 2026, commun a toutes les dates :
une meme couleur correspond donc a une meme reflectance d'une date a l'autre."""
import os, re, json, glob
import numpy as np, rasterio
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN, OUT = os.path.join(PRJ, '04_Preprocessing'), os.path.join(PRJ, '05_Color_Composites')
B = {'BLUE': 1, 'GREEN': 2, 'RED': 3, 'NIR': 4, 'SWIR1': 5, 'SWIR2': 6}
COMP = {'Natural_Color': ('RED', 'GREEN', 'BLUE'), 'Color_Infrared': ('NIR', 'RED', 'GREEN'), 'SWIR_NIR_Red': ('SWIR1', 'NIR', 'RED'),
        'Urban_Composite': ('SWIR2', 'SWIR1', 'RED'), 'SWIR2_NIR_Green': ('SWIR2', 'NIR', 'GREEN'), 'Agriculture': ('SWIR1', 'NIR', 'BLUE')}
files = {}
for f in sorted(glob.glob(os.path.join(IN, '01_Landsat_*_SR_6bands_30m*.tif')), key=len, reverse=True):
    files[re.search(r'\d{4}-\d\d-\d\d', os.path.basename(f)).group()] = f      # le nom le plus court (masque) l'emporte
with rasterio.open(files['2026-05-20']) as d:
    a = d.read(masked=True); lim = {b: [float(v) for v in np.percentile(a[i-1].compressed(), [2, 98])] for b, i in B.items()}
for date, f in sorted(files.items()):
    prov = '_NoCloudMask' if 'NoCloudMask' in f else ''
    with rasterio.open(f) as d:
        prof = d.profile; a = d.read(masked=True)
    for name, rgb in COMP.items():
        out = os.path.join(OUT, f'02_Landsat_{date}_{name}{prov}.tif')
        if os.path.exists(out): print('deja present', os.path.basename(out)); continue
        img = np.zeros((3, *a.shape[1:]), 'uint8'); ok = ~a.mask[0]
        for k, b in enumerate(rgb):
            lo, hi = lim[b]; img[k][ok] = (1 + 254*np.clip((a.data[B[b]-1][ok]-lo)/(hi-lo), 0, 1)).round().astype('uint8')   # 0 reserve au NoData
        p = {'driver': 'GTiff', 'height': prof['height'], 'width': prof['width'], 'count': 3, 'dtype': 'uint8', 'crs': prof['crs'], 'transform': prof['transform'], 'nodata': 0, 'compress': 'deflate', 'tiled': True, 'photometric': 'RGB'}
        with rasterio.open(out, 'w', **p) as o:
            o.write(img); o.descriptions = rgb; o.update_tags(DATE=date, COMPOSITE='-'.join(rgb))
        print('cree', os.path.basename(out))
json.dump({'stretch': 'linear, percentiles 2-98 of 2026-05-20, common to all dates', 'limits': lim, 'composites': COMP, 'inputs': {k: os.path.basename(v) for k, v in files.items()}},
          open(os.path.join(PRJ, '24_Processing_Parameters', '02_color_composites.json'), 'w'), indent=2)
