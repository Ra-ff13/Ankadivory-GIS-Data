# -*- coding: utf-8 -*-
"""Charge relief, distances et OSM dans QGIS, et cree deux planches A3 (QGIS 3.44)."""
import os
F_ = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI\23_Python_Scripts\21b_all_landsat_plates.py"
exec(compile(open(F_, encoding='utf-8').read(), F_, 'exec'))      # reprend P, pr, save(), etc.
EL = ['#3b7a57', '#a9c77b', '#f2e6a7', '#d9a066', '#9c5b34', '#f7f7f7']; SLP = ['#ffffe5', '#fee391', '#fe9929', '#cc4c02', '#662506']; HS = ['#08519c', '#6baed6', '#deebf7', '#f1e3c4', '#b08a5b', '#6b4423']; DI = ['#4a1486', '#807dba', '#bcbddc', '#efedf5', '#ffffff']
LAY = {'Elevation': ('Topography', 'Elevation', 'm', 1130, 1700, EL), 'Slope': ('Topography', 'Slope', 'degrees', 0, 26, SLP), 'Height_Above_Nearest_Stream': ('Topography', 'Height above nearest stream', 'm', 0, 170, HS), 'Topographic_Position_Index_1km': ('Topography', 'Topographic Position Index', 'm', -50, 50, HS),
       'Distance_Main_Roads': ('Distances', 'Distance to main roads', 'm', 0, 12000, DI), 'Distance_Water': ('Distances', 'Distance to OSM water (uneven mapping)', 'm', 0, 2500, DI), 'Distance_DEM_Streams': ('Distances', 'Distance to streams', 'm', 0, 1500, DI), 'Distance_Urban_Centres': ('Distances', 'Distance to urban centres', 'm', 0, 35000, DI)}
g = pr.layerTreeRoot().findGroup('12 Terrain, OSM and distances') or pr.layerTreeRoot().addGroup('12 Terrain, OSM and distances'); g.setExpanded(False)
for n, (fo, t, u, lo, hi, cols) in LAY.items():
    if pr.mapLayersByName(t): continue
    f = os.path.join(P, '14_Spatial_Analysis', fo, f'21_{n}_30m.tif'); l = QgsRasterLayer(f, t); assert l.isValid(), f
    s = QgsColorRampShader(lo, hi); s.setColorRampType(QgsColorRampShader.Interpolated); s.setColorRampItemList([QgsColorRampShader.ColorRampItem(lo+(hi-lo)*i/(len(cols)-1), QColor(c), f'{lo+(hi-lo)*i/(len(cols)-1):.0f}') for i, c in enumerate(cols)])
    rs = QgsRasterShader(); rs.setRasterShaderFunction(s); r = QgsSingleBandPseudoColorRenderer(l.dataProvider(), 1, rs); r.setClassificationMin(lo); r.setClassificationMax(hi); l.setRenderer(r); l.saveNamedStyle(f[:-4]+'.qml'); pr.addMapLayer(l, False); g.addLayer(l).setItemVisibilityChecked(False)
for n, t, sy in (('roads', 'Roads (OpenStreetMap, 2026)', QgsLineSymbol.createSimple({'color': '#404040', 'width': '0.2'})), ('waterways', 'Waterways (OpenStreetMap, 2026)', QgsLineSymbol.createSimple({'color': '#2b6cb0', 'width': '0.2'})), ('water_areas', 'Water areas (OpenStreetMap, 2026)', QgsFillSymbol.createSimple({'color': '#9ecae1', 'outline_style': 'no'})), ('places', 'Places (OpenStreetMap, 2026)', QgsMarkerSymbol.createSimple({'color': 'black', 'size': '1.2'}))):
    if pr.mapLayersByName(t): continue
    l = QgsVectorLayer(os.path.join(P, '14_Spatial_Analysis', 'OSM_2026.gpkg')+f'|layername={n}', t, 'ogr'); assert l.isValid(); l.renderer().setSymbol(sy); pr.addMapLayer(l, False); g.addLayer(l).setItemVisibilityChecked(False)
PL2 = {'21_Topography': ('Topography of the study area', ['Elevation', 'Slope', 'Height_Above_Nearest_Stream'], 'Sources: Copernicus DEM GLO-30 (surface model, includes buildings and trees); site location after S. Gadal.', 'Streams derived from the DEM, minimum catchment 0.9 km\u00b2.'),
       '21_Distances': ('Distances to roads, streams and urban centres', ['Distance_Main_Roads', 'Distance_DEM_Streams', 'Distance_Urban_Centres'], 'Sources: OpenStreetMap contributors, 25 December 2026 (ODbL); Copernicus DEM GLO-30 (streams); site location after S. Gadal.', 'Straight-line distances. Current roads, not those of 1985.')}
def build2(key):
    title, items, src, note = PL2[key]; M = pr.layoutManager()
    if M.layoutByName(key): M.removeLayout(M.layoutByName(key))
    Ly = QgsPrintLayout(pr); Ly.initializeDefaults(); Ly.setName(key); Ly.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297)); Ly.renderContext().setDpi(600)
    def put(i, x, y, w, h): Ly.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, y)); i.attemptResize(QgsLayoutSize(w, h)); return i
    def fmt(size, bold=False): f = QgsTextFormat(); q = QFont('Arial'); q.setBold(bold); f.setFont(q); f.setSize(size); f.setColor(QColor('black')); return f
    def text(t, x, y, w, h, size, bold=False): l = QgsLayoutItemLabel(Ly); l.setText(t); l.setTextFormat(fmt(size, bold)); l.setMarginX(0); return put(l, x, y, w, h)
    def box(sym, x, y, w, h): s = QgsLayoutItemShape(Ly); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(sym); put(s, x, y, w, h)
    flat = lambda c: QgsFillSymbol.createSimple({'color': c, 'outline_color': 'black', 'outline_width': '0.2'}); site = pr.mapLayersByName(SITE_LAYER)[0]
    text(title, 12, 9, 396, 11, 22, True); text('Ankadivory and the Antananarivo region, Madagascar', 12, 21, 396, 7, 13)
    W, gap, top = 128, 6, 40; ext = QgsRectangle(735000, 7873000, 797000, 7958190); H = W*ext.height()/ext.width(); y = top+H
    for k, n in enumerate(items):
        fo, t, u, lo, hi, cols = LAY[n]; x = 12+k*(W+gap); text(t, x, top-8, W, 7, 13, True); lay = pr.mapLayersByName(t)[0]
        m = QgsLayoutItemMap(Ly); put(m, x, top, W, H); m.setCrs(pr.crs()); m.setLayers([site, lay]); m.setKeepLayerSet(True); m.zoomToExtent(ext); m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3)); m0 = m if k == 0 else m0
        text(f'{t} ({u})', x, y+4, W, 6, 11, True); gl = QgsGradientFillSymbolLayer(QColor(cols[0]), QColor(cols[-1]), Qgis.GradientColorSource.ColorRamp); gl.setColorRamp(QgsGradientColorRamp(QColor(cols[0]), QColor(cols[-1]), False, [QgsGradientStop(i/(len(cols)-1), QColor(c)) for i, c in enumerate(cols[1:-1], 1)])); gl.setReferencePoint1(QPointF(0, .5)); gl.setReferencePoint2(QPointF(1, .5))
        sy = flat('white'); sy.changeSymbolLayer(0, gl); box(sy, x+1, y+11, 96, 5); ol = flat('white'); ol.symbolLayer(0).setFillColor(QColor(0, 0, 0, 0)); box(ol, x+1, y+11, 96, 5)
        for i in (0, .5, 1): v = lo+(hi-lo)*i; p = '\u2265 ' if i == 1 else '\u2264 ' if i == 0 and n in ('Elevation', 'Height_Above_Nearest_Stream') else ''; text(f'{p}{v:.0f}', x+1+96*i-(0 if i == 0 else 4 if i == .5 else 14), y+18, 22, 6, 11)
    y += 30; text('Legend', 12, y, 60, 6, 13, True); lg = QgsLayoutItemLegend(Ly); lg.setLinkedMap(m0); lg.setAutoUpdateModel(False); q = lg.model().rootGroup(); q.removeAllChildren(); q.addLayer(site)
    for st in (QgsLegendStyle.SymbolLabel, QgsLegendStyle.Subgroup): lg.rstyle(st).setTextFormat(fmt(11))
    lg.setBoxSpace(0); lg.setFrameEnabled(False); lg.setBackgroundEnabled(False); put(lg, 12, y+8, 100, 8)
    sb = QgsLayoutItemScaleBar(Ly); sb.setStyle('Single Box'); sb.setLinkedMap(m0); sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel('km'); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(10); sb.setHeight(2); sb.setTextFormat(fmt(11)); put(sb, 12, y+20, 60, 12)
    na = QgsLayoutItemPicture(Ly); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg'); put(na, 88, y+18, 13, 16); na.setNorthMode(QgsLayoutItemPicture.GridNorth); na.setLinkedMap(m0)
    text('Coordinate system: WGS 84 / UTM zone 38S (EPSG:32738)', 146, y, 126, 6, 10.5); text('Spatial resolution: 30 m.', 146, y+6, 126, 6, 10.5); text(note, 146, y+12, 128, 6, 10.5); text(src, 146, y+20, 126, 12, 10.5)
    text('AMADOU Rafate | FARR Natalie | GEOFFROY Juliette\nAix-Marseille Universit\u00e9\nMaster 1 G\u00e9omatique et Mod\u00e9lisation Spatiale\nAcademic year 2026-2027', 280, y, 128, 26, 11); M.addLayout(Ly); return Ly
def out2(key, dpi, folder=None):
    e = QgsLayoutExporter(pr.layoutManager().layoutByName(key)); s = QgsLayoutExporter.ImageExportSettings(); s.dpi = dpi
    if folder: return e.exportToImage(os.path.join(folder, key+'.png'), s)
    a = e.exportToImage(os.path.join(MP, 'PNG_600DPI', key+'.png'), s); t = QgsLayoutExporter.PdfExportSettings(); t.dpi = dpi; b = e.exportToPdf(os.path.join(MP, 'PDF_600DPI', key+'.pdf'), t); pr.layoutManager().layoutByName(key).saveAsTemplate(os.path.join(MP, 'QPT', key+'.qpt'), QgsReadWriteContext()); return a, b
