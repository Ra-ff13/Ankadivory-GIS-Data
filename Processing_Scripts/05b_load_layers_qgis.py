# -*- coding: utf-8 -*-
"""Charge les reflectances, compositions et indices dans le projet principal (QGIS 3.44).
Chaque indice a la meme echelle de couleurs pour les trois dates."""
import os, csv, shutil, datetime
from osgeo import gdal; gdal.SetConfigOption('GDAL_PAM_ENABLED', 'NO')
from qgis.core import *
from qgis.PyQt.QtGui import QColor
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"
pr = QgsProject.instance(); Q = os.path.join(P, '22_QGIS_Projects', 'Ankadivory_Master_Project.qgz')
assert os.path.normcase(os.path.normpath(pr.fileName())) == os.path.normcase(Q), 'ouvrir le projet principal'
SAT = {'1985-03-08': 'Landsat 5', '2006-05-21': 'Landsat 5', '2026-05-20': 'Landsat 9'}; root = pr.layerTreeRoot()
def add(path, name, parent, style):
    if pr.mapLayersByName(name): return
    l = QgsRasterLayer(path, name); assert l.isValid(), path
    style(l); l.saveNamedStyle(path[:-4] + '.qml'); pr.addMapLayer(l, False); parent.addLayer(l).setItemVisibilityChecked(False)
def group(parent, name):
    g = parent.findGroup(name) or parent.addGroup(name); g.setExpanded(False); return g
def rgb_sr(l):
    lim = {5: (.0712, .3617), 4: (.118, .3366), 3: (.0257, .1566)}; r = QgsMultiBandColorRenderer(l.dataProvider(), 5, 4, 3)
    for b, f in zip((5, 4, 3), (r.setRedContrastEnhancement, r.setGreenContrastEnhancement, r.setBlueContrastEnhancement)):
        c = QgsContrastEnhancement(l.dataProvider().dataType(b)); c.setMinimumValue(lim[b][0]); c.setMaximumValue(lim[b][1]); c.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum); f(c)
    l.setRenderer(r)
def rgb8(l): l.setRenderer(QgsMultiBandColorRenderer(l.dataProvider(), 1, 2, 3))
PAL = {'veg': ['#8c510a', '#d8b365', '#f6e8c3', '#c7eae5', '#5ab45a', '#00441b'], 'wat': ['#8c510a', '#dfc27d', '#f5f5f5', '#92c5de', '#2166ac', '#053061'], 'urb': ['#01665e', '#80cdc1', '#f5f5f5', '#fdb863', '#e66101', '#7f0000']}
KIND = {'NDVI': 'veg', 'SAVI': 'veg', 'NDWI': 'wat', 'MNDWI': 'wat', 'NDMI': 'wat', 'NDBI': 'urb', 'BSI': 'urb', 'UI': 'urb', 'IBI': 'urb'}
stats = list(csv.DictReader(open(os.path.join(P, '20_Statistics', '05_Spectral_Indices_Statistics.csv')), delimiter=';'))
FIXED = {'NDWI': (-0.8, 0.3), 'MNDWI': (-0.65, 0.6)}   # l'eau libre (valeurs positives) est rare : P98 la saturerait
def scale(ix):
    if ix in FIXED: return FIXED[ix]
    s = [r for r in stats if r['Index'] == ix]; return round(min(float(r['P2']) for r in s), 2), round(max(float(r['P98']) for r in s), 2)
def pseudo(ix):
    lo, hi = scale(ix); cols = PAL[KIND[ix]]
    def f(l):
        s = QgsColorRampShader(lo, hi); s.setColorRampType(QgsColorRampShader.Interpolated)
        s.setColorRampItemList([QgsColorRampShader.ColorRampItem(lo+(hi-lo)*i/(len(cols)-1), QColor(c), f'{lo+(hi-lo)*i/(len(cols)-1):.2f}') for i, c in enumerate(cols)])
        rs = QgsRasterShader(); rs.setRasterShaderFunction(s); r = QgsSingleBandPseudoColorRenderer(l.dataProvider(), 1, rs); r.setClassificationMin(lo); r.setClassificationMax(hi); l.setRenderer(r)
    return f
for d, sat in SAT.items():
    add(os.path.join(P, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif'), f'{sat} {d} Surface Reflectance', root.findGroup('03 Preprocessing'), rgb_sr)
    for c in ('Natural_Color', 'Color_Infrared', 'SWIR_NIR_Red', 'Urban_Composite', 'SWIR2_NIR_Green', 'Agriculture'):
        add(os.path.join(P, '05_Color_Composites', f'02_Landsat_{d}_{c}.tif'), f'{sat} {d} {c.replace("_", " ")}', group(root.findGroup('04 Color Composites'), d), rgb8)
    for ix in KIND:
        add(os.path.join(P, '08_Spectral_Indices', f'05_Landsat_{d}_{ix}.tif'), f'{sat} {d} {ix}', group(root.findGroup('05 Spectral Indices'), ix), pseudo(ix))
print({ix: scale(ix) for ix in KIND})
assert pr.write(); shutil.copy2(Q, os.path.join(P, '26_Backups', f'Ankadivory_Master_Project_{datetime.datetime.now():%Y%m%d_%H%M}_step05.qgz'))
print(len(pr.mapLayers()), 'couches')
