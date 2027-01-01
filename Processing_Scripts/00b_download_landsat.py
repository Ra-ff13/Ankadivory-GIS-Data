# -*- coding: utf-8 -*-
"""Telechargement des scenes Landsat Collection 2 Level-2 (USGS) via Microsoft Planetary Computer.
Acces public anonyme. Un fichier deja complet n'est pas retelecharge."""
import os, sys, csv, json, time, hashlib, urllib.request, datetime
import rasterio
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(PRJ, '03_Original_Data', 'Landsat')
BASE = 'https://landsateuwest.blob.core.windows.net/landsat-c2/level-2/standard/'
TOKEN = 'https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2'
TM = [f'SR_B{i}.TIF' for i in (1, 2, 3, 4, 5, 7)]; QA = ['QA_PIXEL.TIF', 'QA_RADSAT.TIF', 'MTL.txt']
SCENES = {'LT05_L2SP_159073_19850308_20200918_02_T1': ('tm/1985', TM + QA),
          'LT05_L2SP_159073_20060521_20200901_02_T1': ('tm/2006', TM + QA),
          'LC09_L2SP_159073_20260520_20260521_02_T1': ('oli-tirs/2026', QA)}
def token(): return json.load(urllib.request.urlopen(TOKEN, timeout=60))['token']
tk = token(); rows = []; errors = 0
for sc, (sub, names) in SCENES.items():
    d = os.path.join(DEST, sc); os.makedirs(d, exist_ok=True)
    for n in names:
        fn = f'{sc}_{n}'; out = os.path.join(d, fn); url = f'{BASE}{sub}/159/073/{sc}/{fn}'
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url + '?' + tk, timeout=120) as r:
                    size = int(r.headers['Content-Length'])
                    if not (os.path.exists(out) and os.path.getsize(out) == size):
                        with open(out + '.part', 'wb') as f:
                            while (b := r.read(1 << 20)): f.write(b)
                        assert os.path.getsize(out + '.part') == size, 'fichier incomplet'
                        os.replace(out + '.part', out)
                info = ''
                if fn.endswith('.TIF'):
                    with rasterio.open(out) as s: info = f'{s.crs} {s.width}x{s.height} {s.dtypes[0]}'; s.checksum(1)   # lit toute la bande
                h = hashlib.sha256(open(out, 'rb').read()).hexdigest()
                rows.append([sc, fn, size, info, h, url]); print(f'OK {fn} {size/1e6:.1f} Mo {info}', flush=True); break
            except Exception as e:
                print('essai', attempt+1, fn, type(e).__name__, str(e)[:120], flush=True); time.sleep(5); tk = token()
        else: errors += 1
with open(os.path.join(PRJ, '01_Data_Inventory', 'LANDSAT_L2SP_DOWNLOADS.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';'); w.writerow(['Scene', 'File', 'Bytes', 'Raster', 'SHA256', 'Source_URL']); w.writerows(rows)
print('FIN', len(rows), 'fichiers', round(sum(r[2] for r in rows)/1e6), 'Mo', errors, 'erreurs', flush=True)
