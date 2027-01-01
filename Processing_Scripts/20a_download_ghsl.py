# -*- coding: utf-8 -*-
"""GHSL R2023A (JRC) : surface batie et population, 1985, 2005 et 2025 (2025 = projection du JRC), tuile R12_C23, 100 m."""
import os, ssl, certifi, urllib.request, zipfile, rasterio
CTX = ssl.create_default_context(cafile=certifi.where())
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = os.path.join(P, '03_Original_Data', 'GHSL'); B = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/'
for k in ('BUILT_S', 'POP'):
    for y in (1985, 2005, 2025):
        n = f'GHS_{k}_E{y}_GLOBE_R2023A_54009_100'; f = f'{n}_V1_0_R12_C23'; z = os.path.join(O, f+'.zip')
        try:
            if not os.path.exists(os.path.join(O, f+'.tif')):
                r = urllib.request.Request(f'{B}GHS_{k}_GLOBE_R2023A/{n}/V1-0/tiles/{f}.zip', headers={'User-Agent': 'Mozilla/5.0'}); open(z, 'wb').write(urllib.request.urlopen(r, timeout=300, context=CTX).read()); zipfile.ZipFile(z).extract(f+'.tif', O)
            with rasterio.open(os.path.join(O, f+'.tif')) as s: print('OK', f, s.crs.to_string()[:30], s.bounds, os.path.getsize(os.path.join(O, f+'.tif'))//1000, 'ko', flush=True)
        except Exception as e: print('ECHEC', f, type(e).__name__, str(e)[:100], flush=True)
