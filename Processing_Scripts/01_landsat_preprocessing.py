# -*- coding: utf-8 -*-
"""Etape 1 : pretraitement Landsat Collection 2 Level-2 (a lancer dans QGIS 3.44).
Traite chaque date dont la scene L2SP est presente ; ignore les resultats deja valides.
Sans QA_PIXEL, le fichier porte la mention NoCloudMask : il est provisoire."""
import os, glob, json, math, datetime
import numpy as np
from osgeo import gdal, osr, ogr
gdal.UseExceptions(); gdal.SetConfigOption('GDAL_PAM_ENABLED', 'NO')
ROOT = r"D:\CV LETTRE STAGE ALTERNANCE 13"
PRJ = os.path.join(ROOT, "ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI")
OUT = os.path.join(PRJ, '04_Preprocessing')
SEARCH = [os.path.join(PRJ, '03_Original_Data', 'Landsat'), os.path.join(ROOT, 'DEVOIR GADAL DECEMBRE', 'images landsat')]
BANDS = ['BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2']
SCENES = {'1985-03-08': ('LT05_L2SP_159073_19850308', [1, 2, 3, 4, 5, 7]),
          '2006-05-21': ('LT05_L2SP_159073_20060521', [1, 2, 3, 4, 5, 7]),
          '2026-05-20': ('LC09_L2SP_159073_20260520', [2, 3, 4, 5, 6, 7])}
SCALE, OFFSET, SHIFT, PX, ND = 0.0000275, -0.2, 10_000_000, 30, -9999.0
VALID = (7273, 43636)      # plage valide officielle USGS
LOWEST = 6545              # reflectance -0.02 : l'eau claire descend juste sous 0 dans le SWIR

def find(pattern):
    for base in SEARCH:
        r = [p for p in glob.glob(os.path.join(glob.escape(base), '**', pattern), recursive=True) if not os.path.basename(p).startswith('._')]
        if r: return r[0]

# Grille commune : limites du shapefile Landsat, calees sur les pixels d'origine (x = 15 modulo 30)
gpkg = ogr.Open(os.path.join(PRJ, '02_Study_Areas', 'Study_Areas.gpkg'))
lay = gpkg.GetLayer('Study_Extents'); lay.SetAttributeFilter("Name='Landsat extent'")
feat = lay.GetNextFeature(); geom = feat.geometry().Clone(); x0, x1, y0, y1 = geom.GetEnvelope()
ox, oy = 618285, -1961985 + SHIFT
X0 = ox + math.floor((x0-ox)/PX)*PX; X1 = ox + math.ceil((x1-ox)/PX)*PX
Y0 = oy + math.floor((y0-oy)/PX)*PX; Y1 = oy + math.ceil((y1-oy)/PX)*PX
NC, NR = round((X1-X0)/PX), round((Y1-Y0)/PX); GT = (X0, PX, 0, Y1, 0, -PX)
S = osr.SpatialReference(); S.ImportFromEPSG(32738)
mem = gdal.GetDriverByName('MEM').Create('', NC, NR, 1, gdal.GDT_Byte); mem.SetGeoTransform(GT); mem.SetProjection(S.ExportToWkt())
v = ogr.GetDriverByName('MEM').CreateDataSource(''); l = v.CreateLayer('e', S); f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(geom); l.CreateFeature(f)
gdal.RasterizeLayer(mem, [1], l, burn_values=[1]); INSIDE = mem.ReadAsArray() == 1

def read(p):
    """Lit la fenetre commune et verifie que les pixels tombent exactement sur la grille."""
    d = gdal.Open(p); g = d.GetGeoTransform(); assert d.GetSpatialRef().GetAuthorityCode(None) == '32638', 'SCR inattendu'
    c, r = (X0-g[0])/PX, (g[3]+SHIFT-Y1)/PX
    assert abs(c-round(c)) < 1e-6 and abs(r-round(r)) < 1e-6 and g[1] == PX, 'grille non alignee'
    c, r = round(c), round(r); assert c >= 0 and r >= 0 and c+NC <= d.RasterXSize and r+NR <= d.RasterYSize, 'scene trop petite'
    return d.GetRasterBand(1).ReadAsArray(c, r, NC, NR)

report = {}
for date, (prefix, nums) in SCENES.items():
    files = [find(f'{prefix}*_SR_B{n}.TIF') for n in nums]
    if not all(files): print(date, ': scene Level-2 absente, etape en attente'); continue
    qa, sat = find(f'{prefix}*QA_PIXEL.TIF'), find(f'{prefix}*QA_RADSAT.TIF')
    name = f"01_Landsat_{date}_SR_6bands_30m" + ('' if qa else '_NoCloudMask'); path = os.path.join(OUT, name + '.tif')
    if os.path.exists(path): print(date, ': resultat deja present'); continue
    dn = np.stack([read(p) for p in files]).astype('float32')
    low = {b: int(((dn[i] > 0) & (dn[i] < VALID[0]) & INSIDE).sum()) for i, b in enumerate(BANDS)}
    high = {b: int(((dn[i] > VALID[1]) & INSIDE).sum()) for i, b in enumerate(BANDS)}
    # De LOWEST a 7273 : valeur ramenee a 0 (7273) et pixel conserve ; en dessous : pixel exclu.
    # Exclure ces pixels ferait disparaitre une partie de l'eau.
    raised = {b: int(((dn[i] >= LOWEST) & (dn[i] < VALID[0]) & INSIDE).sum()) for i, b in enumerate(BANDS)}
    dn = np.where((dn >= LOWEST) & (dn < VALID[0]), VALID[0], dn).astype('float32')
    ok = INSIDE & np.all((dn >= VALID[0]) & (dn <= VALID[1]), axis=0)
    cloudy = None
    if qa:   # bits QA_PIXEL : 0 remplissage, 1 nuage dilate, 2 cirrus, 3 nuage, 4 ombre
        q = read(qa); bad = (q & 0b11111) != 0; cloudy = int((bad & INSIDE).sum()); ok &= ~bad
    if sat: ok &= (read(sat) & sum(1 << (n-1) for n in nums)) == 0
    sr = dn*SCALE + OFFSET; sr[:, ~ok] = ND
    o = gdal.GetDriverByName('GTiff').Create(path, NC, NR, 6, gdal.GDT_Float32, ['COMPRESS=DEFLATE', 'PREDICTOR=3', 'TILED=YES'])
    o.SetGeoTransform(GT); o.SetProjection(S.ExportToWkt()); o.SetMetadata({'DATE': date, 'SCENE': os.path.basename(files[0])[:40], 'CLOUD_MASK': 'yes' if qa else 'no'})
    stats = {}
    for i, b in enumerate(BANDS):
        k = o.GetRasterBand(i+1); k.SetNoDataValue(ND); k.SetDescription(b); k.WriteArray(sr[i]); a = sr[i][ok]
        stats[b] = {n: round(float(z), 4) for n, z in zip(('min', 'p2', 'median', 'mean', 'p98', 'max', 'std'), (a.min(), *np.percentile(a, [2, 50]), a.mean(), np.percentile(a, 98), a.max(), a.std()))}
    o = None
    report[date] = {'output': os.path.relpath(path, PRJ), 'inputs': [os.path.basename(p) for p in files], 'QA_PIXEL': bool(qa), 'QA_RADSAT': bool(sat), 'cloud_mask_pixels': cloudy,
        'pixels_in_extent': int(INSIDE.sum()), 'valid_pixels': int(ok.sum()), 'valid_percent': round(100*ok.sum()/INSIDE.sum(), 3), 'below_valid_range': low, 'above_valid_range': high, 'raised_to_zero': raised, 'statistics': stats}
    # controle : relire et revenir au nombre original
    t = gdal.Open(path).ReadAsArray(); err = np.abs((t[:, ok]-OFFSET)/SCALE - dn[:, ok]).max(); report[date]['max_roundtrip_error_DN'] = float(err)
    print(json.dumps(report[date], indent=1))
if report:
    js = os.path.join(PRJ, '24_Processing_Parameters', '01_landsat_preprocessing.json')
    old = json.load(open(js, encoding='utf-8')) if os.path.exists(js) else {}
    old.update({'grid': {'crs': 'EPSG:32738', 'geotransform': GT, 'columns': NC, 'rows': NR}, 'scale': SCALE, 'offset': OFFSET, 'valid_DN': VALID, 'lowest_DN_kept': LOWEST, 'updated': f'{datetime.datetime.now():%Y-%m-%d %H:%M}'})
    old.setdefault('scenes', {}).update(report); json.dump(old, open(js, 'w', encoding='utf-8'), indent=2)
