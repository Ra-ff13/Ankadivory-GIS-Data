# -*- coding: utf-8 -*-
"""Controle visuel des classifications : image SWIR-NIR-Red et cartes, fenetre de 45 km centree sur la ville, trois dates."""
import os, sys, numpy as np, rasterio
from PIL import Image
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = np.array([(255, 255, 255), (31, 120, 255), (166, 224, 111), (255, 230, 0), (0, 100, 0), (139, 90, 43), (227, 26, 28)], 'uint8'); A = sys.argv[1].split(','); rows = []
r0, c0, n = 1100, 1450, 1200; w = rasterio.windows.Window(c0, r0, n, n)
for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
    a = rasterio.open(os.path.join(P, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')).read(window=w); st = lambda b, l, h: (np.clip((a[b]-l)/(h-l), 0, 1)*255).astype('uint8'); t = [np.stack([st(4, .07, .36), st(3, .12, .34), st(2, .025, .16)], -1)]
    for k in A:
        f = os.path.join(P, '10_Classifications', k, f'10_Landsat_{d}_{k}.tif') if k != 'Final' else os.path.join(P, '10_Classifications', 'Final', f'15_Landsat_{d}_LULC.tif'); t.append(C[rasterio.open(f).read(1, window=w)])
    rows.append(np.concatenate([np.array(Image.fromarray(x).resize((600, 600), Image.NEAREST)) for x in t], 1))
Image.fromarray(np.concatenate(rows)).save(os.path.join(P, '25_Screenshots', '15_Visual_Check.png')); print('ok')
