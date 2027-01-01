# -*- coding: utf-8 -*-
"""Planche A3 modele : composition SWIR1-NIR-Red aux trois dates (QGIS 3.44)."""
import os, shutil, datetime
from osgeo import gdal; gdal.SetConfigOption('GDAL_PAM_ENABLED', 'NO')
from qgis.core import *
from qgis.PyQt.QtGui import QFont, QColor
from qgis.PyQt.QtCore import QRectF, Qt
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"
pr = QgsProject.instance(); M = pr.layoutManager(); N = '02_Landsat_SWIR_NIR_Red_1985_2006_2026'
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
Ly = QgsPrintLayout(pr); Ly.initializeDefaults(); Ly.setName(N); Ly.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297)); Ly.renderContext().setDpi(600)
def put(i, x, y, w, h): Ly.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, y)); i.attemptResize(QgsLayoutSize(w, h)); return i
def text(t, x, y, w, h, size, bold=False, al=Qt.AlignLeft, id_=''):
    l = QgsLayoutItemLabel(Ly); l.setText(t); f = QgsTextFormat(); q = QFont('Arial'); q.setBold(bold); f.setFont(q); f.setSize(size); f.setColor(QColor('black')); l.setTextFormat(f); l.setHAlign(al); l.setMarginX(0); l.setId(id_); return put(l, x, y, w, h)
site = pr.mapLayersByName('Ankadivory Avaratra (documented site)')[0]
text('Ankadivory and the Antananarivo region, Madagascar, in 1985, 2006 and 2026', 12, 9, 396, 11, 22, True, id_='Title')
text('Landsat false-colour composite SWIR1 - NIR - Red', 12, 21, 396, 7, 13, id_='Subtitle')
W, gap, top = 128, 6, 40; ext = QgsRectangle(735000, 7873000, 797000, 7958190); H = W*ext.height()/ext.width(); maps = []
for k, (d, lab, sat) in enumerate([('1985-03-08', '8 March 1985', 'Landsat 5 TM'), ('2006-05-21', '21 May 2006', 'Landsat 5 TM'), ('2026-05-20', '20 May 2026', 'Landsat 9 OLI-2')]):
    x = 12 + k*(W+gap); text(f'{lab}, {sat}', x, top-8, W, 7, 13, True, id_=f'Date {d}')
    m = QgsLayoutItemMap(Ly); put(m, x, top, W, H); m.setCrs(pr.crs()); m.setLayers([site, pr.mapLayersByName(f'{sat[:9]} {d} SWIR NIR Red')[0]]); m.setKeepLayerSet(True); m.zoomToExtent(ext); m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3)); m.setBackgroundColor(QColor('white')); m.setId(f'Map {d}'); maps.append(m)
y = top + H + 9
text('Legend', 12, y, 60, 6, 13, True)
def pic(x, y_, w, h, col):
    s = QgsLayoutItemShape(Ly); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(QgsFillSymbol.createSimple({'color': col, 'outline_color': 'black', 'outline_width': '0.2'})); put(s, x, y_, w, h)
lg = QgsLayoutItemLegend(Ly); lg.setLinkedMap(maps[0]); lg.setAutoUpdateModel(False); g = lg.model().rootGroup(); g.removeAllChildren(); t = g.addLayer(site);
QgsLegendRenderer.setNodeLegendStyle(t, QgsLegendStyle.SymbolLabel); t.setCustomProperty('legend/title-label', 'Archaeological site of Ankadivory Avaratra')
fm = QgsTextFormat(); fm.setFont(QFont('Arial')); fm.setSize(11); fm.setColor(QColor('black'))
for st in (QgsLegendStyle.SymbolLabel, QgsLegendStyle.Subgroup): lg.rstyle(st).setTextFormat(fm)
lg.setBoxSpace(0); lg.setFrameEnabled(False); lg.setBackgroundEnabled(False); put(lg, 12, y+8, 100, 8)
pic(13, y+18, 6, 4, 'white'); text('Masked pixels (cloud, shadow, no data)', 22, y+17.5, 100, 6, 11)
text('Colour assignment', 12, y+28, 80, 6, 11, True)
for i, (c, tx) in enumerate([('#ff0000', 'SWIR1 reflectance'), ('#00ff00', 'NIR reflectance'), ('#0000ff', 'Red reflectance')]): pic(13, y+36+i*6.5, 6, 4, c); text(tx, 22, y+35.5+i*6.5, 80, 6, 11)
x2 = 146
sb = QgsLayoutItemScaleBar(Ly); sb.setStyle('Single Box'); sb.setLinkedMap(maps[0]); sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel('km'); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(10); sb.setHeight(2); f2 = QgsTextFormat(fm); sb.setTextFormat(f2); put(sb, x2, y, 60, 12)
na = QgsLayoutItemPicture(Ly); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg'); put(na, x2+74, y-1, 14, 17); na.setNorthMode(QgsLayoutItemPicture.GridNorth); na.setLinkedMap(maps[0])
text('Coordinate system: WGS 84 / UTM zone 38S (EPSG:32738)', x2, y+20, 126, 6, 10.5)
text('Spatial resolution: 30 m. Same linear stretch for the three dates.', x2, y+26, 126, 6, 10.5)
text('Sources: USGS, Landsat Collection 2 Level-2 surface reflectance, path 159, row 073; site location after S. Gadal.', x2, y+34, 126, 12, 10.5)
text('AMADOU Rafate | FARR Natalie | GEOFFROY Juliette\nAix-Marseille Université\nMaster 1 Géomatique et Modélisation Spatiale\nAcademic year 2026-2027', 280, y, 128, 26, 11, id_='Authors')
M.addLayout(Ly); print('fin contenu y', y+55, 'echelle 1:', round(maps[0].scale()))
