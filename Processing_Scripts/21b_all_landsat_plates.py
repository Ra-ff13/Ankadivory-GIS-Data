# -*- coding: utf-8 -*-
"""Charge PCA et MNF, puis cree les planches A3 comparatives sur le modele de 21a (QGIS 3.44).
Fonctions : load_components(), build(cle), export(cle, dpi). PLATES liste toutes les planches."""
import os, shutil, datetime
import numpy as np
from osgeo import gdal; gdal.SetConfigOption('GDAL_PAM_ENABLED', 'NO')
from qgis.core import *
from qgis.PyQt.QtGui import QFont, QColor
from qgis.PyQt.QtCore import QPointF
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"; MP = os.path.join(P, '21_Maps_and_Layouts')
pr = QgsProject.instance(); Q = os.path.join(P, '22_QGIS_Projects', 'Ankadivory_Master_Project.qgz')
assert os.path.normcase(os.path.normpath(pr.fileName())) == os.path.normcase(Q), 'ouvrir le projet principal'
D = [('1985-03-08', '8 March 1985', 'Landsat 5 TM'), ('2006-05-21', '21 May 2006', 'Landsat 5 TM'), ('2026-05-20', '20 May 2026', 'Landsat 9 OLI-2')]
SITE_LAYER = 'Ankadivory Avaratra (documented site)'
COMBOS = {'PCA': [(1, 2, 3), (2, 3, 4)], 'MNF': [(1, 2, 3), (2, 3, 4)]}

def load_components():
    g = pr.layerTreeRoot().findGroup('06 PCA and MNF')
    for meth, fo, st, pre in (('PCA', '06_PCA', '03', 'PC'), ('MNF', '07_MNF', '04', 'MNF')):
        sub = g.findGroup(meth) or g.addGroup(meth); sub.setExpanded(False)
        for d, _, sat in D:
            f = os.path.join(P, fo, f'{st}_Landsat_{d}_{meth}_6components.tif'); ds = gdal.Open(f); lim = {}
            for b in range(1, 7):
                a = ds.GetRasterBand(b).ReadAsArray(buf_xsize=1000, buf_ysize=1000); lim[b] = np.percentile(a[a > -9000], [2, 98])
            for c in COMBOS[meth]:
                n = f'{sat[:9]} {d} ' + '-'.join(f'{pre}{i}' for i in c)
                if pr.mapLayersByName(n): continue
                l = QgsRasterLayer(f, n); assert l.isValid(); r = QgsMultiBandColorRenderer(l.dataProvider(), *c)
                for b, fn in zip(c, (r.setRedContrastEnhancement, r.setGreenContrastEnhancement, r.setBlueContrastEnhancement)):
                    e = QgsContrastEnhancement(l.dataProvider().dataType(b)); e.setMinimumValue(float(lim[b][0])); e.setMaximumValue(float(lim[b][1])); e.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum); fn(e)
                l.setRenderer(r); l.saveNamedStyle(f[:-4] + '_' + ''.join(map(str, c)) + '.qml'); pr.addMapLayer(l, False); sub.addLayer(l).setItemVisibilityChecked(False)

SAME = 'Same linear stretch for the three dates.'; OWN = 'Stretch computed for each date: colours are not comparable between dates.'
def comp(k, t, ch): return {'layer': k, 'title': t, 'rgb': [f'{c} reflectance' for c in ch], 'note': SAME, 'file': '02_Landsat_' + k.replace(' ', '_')}
def trans(m, pre, step, c, full): return {'layer': '-'.join(f'{pre}{i}' for i in c), 'title': f'{full}, components {c[0]}, {c[1]} and {c[2]}', 'rgb': [f'{pre}{i}' for i in c], 'note': OWN, 'file': f'{step}_Landsat_{m}_' + '_'.join(f'{pre}{i}' for i in c)}
def index(k, t, lo, hi): return {'layer': k, 'title': f'{t} ({k})', 'ramp': (lo, hi), 'note': 'Same colour scale for the three dates.', 'file': f'05_Landsat_{k}'}
PLATES = {x['file']: x for x in [
    comp('Natural Color', 'Natural colour composite Red - Green - Blue', ('Red', 'Green', 'Blue')),
    comp('Color Infrared', 'Colour infrared composite NIR - Red - Green', ('NIR', 'Red', 'Green')),
    comp('Urban Composite', 'Urban composite SWIR2 - SWIR1 - Red', ('SWIR2', 'SWIR1', 'Red')),
    comp('SWIR2 NIR Green', 'False-colour composite SWIR2 - NIR - Green', ('SWIR2', 'NIR', 'Green')),
    comp('Agriculture', 'Agriculture composite SWIR1 - NIR - Blue', ('SWIR1', 'NIR', 'Blue')),
    *[trans('PCA', 'PC', '03', c, 'Principal Component Analysis') for c in COMBOS['PCA']],
    *[trans('MNF', 'MNF', '04', c, 'Minimum Noise Fraction') for c in COMBOS['MNF']],
    index('NDVI', 'Normalized Difference Vegetation Index', .20, .81), index('SAVI', 'Soil-Adjusted Vegetation Index', .11, .49),
    index('NDWI', 'Normalized Difference Water Index', -.80, .30), index('MNDWI', 'Modified Normalized Difference Water Index', -.65, .60),
    index('NDMI', 'Normalized Difference Moisture Index', -.26, .48), index('NDBI', 'Normalized Difference Built-up Index', -.48, .26),
    index('BSI', 'Bare Soil Index', -.35, .29), index('UI', 'Urban Index', -.74, .05), index('IBI', 'Index-based Built-up Index', -.39, .20)]}

ISO = [(1, '#2b6cb0', 'Water, wet and shaded surfaces'), (2, '#1b5e20', 'Dense green vegetation'), (3, '#b5cf7a', 'Intermediate vegetation and crops'), (4, '#d9b382', 'Dry soil and sparse vegetation'), (5, '#c0399f', 'Built-up areas, valley floors and similar soils')]
PLATES['09_Landsat_ISODATA_Groups'] = {'layer': 'ISODATA groups', 'title': 'ISODATA unsupervised classification, spectral groups', 'classes': ISO, 'head': 'Spectral groups', 'note': 'Spectral groups are not validated land cover classes.', 'file': '09_Landsat_ISODATA_Groups'}
def load_classes(folder, pattern, layer, classes, group):
    g = pr.layerTreeRoot().findGroup('07 Classifications'); g = g.findGroup(group) or g.addGroup(group); g.setExpanded(False)
    for d, _, sat in D:
        n = f'{sat[:9]} {d} {layer}'; f = os.path.join(P, folder, pattern.format(d=d))
        if pr.mapLayersByName(n): continue
        l = QgsRasterLayer(f, n); assert l.isValid(), f
        l.setRenderer(QgsPalettedRasterRenderer(l.dataProvider(), 1, [QgsPalettedRasterRenderer.Class(v, QColor(c), t) for v, c, t in classes])); l.saveNamedStyle(f[:-4] + '.qml'); pr.addMapLayer(l, False); g.addLayer(l).setItemVisibilityChecked(False)

def build(key):
    pl = PLATES[key]; MASK = 'white' if 'ramp' not in pl else '#a6a6a6'   # gris : le blanc est au milieu des palettes d'indices
    M = pr.layoutManager(); N = key + '_1985_2006_2026'
    if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
    Ly = QgsPrintLayout(pr); Ly.initializeDefaults(); Ly.setName(N); Ly.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297)); Ly.renderContext().setDpi(600)
    def put(i, x, y, w, h): Ly.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, y)); i.attemptResize(QgsLayoutSize(w, h)); return i
    def fmt(size, bold=False):
        f = QgsTextFormat(); q = QFont('Arial'); q.setBold(bold); f.setFont(q); f.setSize(size); f.setColor(QColor('black')); return f
    def text(t, x, y, w, h, size, bold=False): l = QgsLayoutItemLabel(Ly); l.setText(t); l.setTextFormat(fmt(size, bold)); l.setMarginX(0); return put(l, x, y, w, h)
    def box(sym, x, y, w, h): s = QgsLayoutItemShape(Ly); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(sym); put(s, x, y, w, h)
    flat = lambda c: QgsFillSymbol.createSimple({'color': c, 'outline_color': 'black', 'outline_width': '0.2'})
    site = pr.mapLayersByName(SITE_LAYER)[0]
    text(pl['title'], 12, 9, 396, 11, 22, True); text('Ankadivory and the Antananarivo region, Madagascar, in 1985, 2006 and 2026', 12, 21, 396, 7, 13)
    W, gap, top = 128, 6, 40; ext = QgsRectangle(735000, 7873000, 797000, 7958190); H = W*ext.height()/ext.width(); maps = []; lays = []
    for k, (d, lab, sat) in enumerate(D):
        x = 12 + k*(W+gap); text(f'{lab}, {sat}', x, top-8, W, 7, 13, True); r = pr.mapLayersByName(f'{sat[:9]} {d} {pl["layer"]}'); assert len(r) == 1, (key, d, len(r)); lays.append(r[0])
        m = QgsLayoutItemMap(Ly); put(m, x, top, W, H); m.setCrs(pr.crs()); m.setLayers([site, r[0]]); m.setKeepLayerSet(True); m.zoomToExtent(ext); m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3)); m.setBackgroundColor(QColor(MASK)); maps.append(m)
    y = top + H + 9; text('Legend', 12, y, 60, 6, 13, True)
    box(flat(MASK), 13, y+18, 6, 4); text('Masked pixels (cloud, shadow, no data)', 22, y+17.5, 100, 6, 11)
    lg = QgsLayoutItemLegend(Ly); lg.setLinkedMap(maps[0]); lg.setAutoUpdateModel(False); g = lg.model().rootGroup(); g.removeAllChildren(); g.addLayer(site)
    for st in (QgsLegendStyle.SymbolLabel, QgsLegendStyle.Subgroup): lg.rstyle(st).setTextFormat(fmt(11))
    lg.setBoxSpace(0); lg.setFrameEnabled(False); lg.setBackgroundEnabled(False); put(lg, 12, y+8, 100, 8)
    if 'classes' in pl:
        text(pl['head'], 12, y+26, 80, 6, 11, True)
        for i, (_, c, t) in enumerate(pl['classes']): box(flat(c), 13, y+33.5+i*6, 6, 4); text(t, 22, y+33+i*6, 110, 6, 11)
    elif 'rgb' in pl:
        text('Colour assignment', 12, y+28, 80, 6, 11, True)
        for i, (c, t) in enumerate(zip(('#ff0000', '#00ff00', '#0000ff'), pl['rgb'])): box(flat(c), 13, y+36+i*6.5, 6, 4); text(t, 22, y+35.5+i*6.5, 80, 6, 11)
    else:
        lo, hi = pl['ramp']; it = lays[0].renderer().shader().rasterShaderFunction().colorRampItemList(); assert abs(it[0].value-lo) < 1e-6 and abs(it[-1].value-hi) < 1e-6, (key, it[0].value, it[-1].value)
        text(f'{pl["layer"]} value', 12, y+28, 80, 6, 11, True); w = 96; ff = lambda v: (v-lo)/(hi-lo)
        ramp = QgsGradientColorRamp(it[0].color, it[-1].color, False, [QgsGradientStop(ff(i.value), i.color) for i in it[1:-1]])
        gl = QgsGradientFillSymbolLayer(it[0].color, it[-1].color, Qgis.GradientColorSource.ColorRamp); gl.setColorRamp(ramp); gl.setReferencePoint1(QPointF(0, .5)); gl.setReferencePoint2(QPointF(1, .5))
        sy = flat('white'); sy.changeSymbolLayer(0, gl); box(sy, 13, y+36, w, 5)
        ol = flat('white'); ol.symbolLayer(0).setFillColor(QColor(0, 0, 0, 0)); box(ol, 13, y+36, w, 5)
        for i in (0, .5, 1):
            v = lo+(hi-lo)*i; pre = {0: '\u2264 ', 1: '\u2265 '}.get(i, ''); text(f'{pre}{v:.2f}', 13+w*i-(0 if i == 0 else 6 if i == .5 else 12), y+43, 20, 6, 11)
    x2 = 146; sb = QgsLayoutItemScaleBar(Ly); sb.setStyle('Single Box'); sb.setLinkedMap(maps[0]); sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel('km'); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(10); sb.setHeight(2); sb.setTextFormat(fmt(11)); put(sb, x2, y, 60, 12)
    na = QgsLayoutItemPicture(Ly); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg'); put(na, x2+74, y-1, 14, 17); na.setNorthMode(QgsLayoutItemPicture.GridNorth); na.setLinkedMap(maps[0])
    text('Coordinate system: WGS 84 / UTM zone 38S (EPSG:32738)', x2, y+20, 126, 6, 10.5); text('Spatial resolution: 30 m. ' + (pl['note'] if len(pl['note']) < 50 else ''), x2, y+26, 126, 6, 10.5)
    o = 0
    if len(pl['note']) >= 50: text(pl['note'], x2, y+32, 128, 6, 10); o = 6
    text('Sources: USGS, Landsat Collection 2 Level-2 surface reflectance, path 159, row 073; site location after S. Gadal.', x2, y+34+o, 126, 12, 10.5)
    text('AMADOU Rafate | FARR Natalie | GEOFFROY Juliette\nAix-Marseille Université\nMaster 1 Géomatique et Modélisation Spatiale\nAcademic year 2026-2027', 280, y, 128, 26, 11)
    M.addLayout(Ly); return Ly
def preview(key, folder, dpi=50):
    s = QgsLayoutExporter.ImageExportSettings(); s.dpi = dpi; f = os.path.join(folder, key + '.png'); return QgsLayoutExporter(pr.layoutManager().layoutByName(key + '_1985_2006_2026')).exportToImage(f, s)
def export(key):
    N = key + '_1985_2006_2026'; L = pr.layoutManager().layoutByName(N); e = QgsLayoutExporter(L)
    s = QgsLayoutExporter.ImageExportSettings(); s.dpi = 600; a = e.exportToImage(os.path.join(MP, 'PNG_600DPI', N + '.png'), s)
    t = QgsLayoutExporter.PdfExportSettings(); t.dpi = 600; b = e.exportToPdf(os.path.join(MP, 'PDF_600DPI', N + '.pdf'), t); L.saveAsTemplate(os.path.join(MP, 'QPT', N + '.qpt'), QgsReadWriteContext()); return a, b
def save(tag): assert pr.write(); shutil.copy2(Q, os.path.join(P, '26_Backups', f'Ankadivory_Master_Project_{datetime.datetime.now():%Y%m%d_%H%M}_{tag}.qgz'))
