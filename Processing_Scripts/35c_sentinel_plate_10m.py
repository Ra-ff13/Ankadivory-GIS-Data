# -*- coding: utf-8 -*-
"""Etape 35c : planche QGIS de la PCA Sentinel a 10 m. QGIS sans fenetre, sur une copie du projet principal (l'original n'est pas modifie)."""
import os, sys, shutil
from qgis.core import *
from qgis.PyQt.QtGui import QFont, QColor
from osgeo import gdal; import numpy as np
gdal.SetConfigOption('GDAL_PAM_ENABLED','NO'); app=QgsApplication([],True); app.initQgis()
F=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); U=os.path.join(os.path.dirname(F),'ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI'); O=os.path.join(F,'09_PCA_MNF'); M=os.path.join(F,'16_MAPS_600DPI')
pr=QgsProject.instance(); pr.setCrs(QgsCoordinateReferenceSystem('EPSG:32738')); pr.setTitle('Sentinel PCA 10 m')
CO=[('PCA_S2','Sentinel-2 PCA, components 1, 2 and 3',('PC1','PC2','PC3')),('S1','Sentinel-1 backscatter',('VV (dB)','VH (dB)','VV - VH (dB)')),('PCA_S2_S1','Sentinel-2 and Sentinel-1 PCA, components 1, 2 and 3',('PC1','PC2','PC3'))]; FN={'PCA_S2':'35_Sentinel_{}_PCA_S2_10m.tif','S1':'35_Sentinel1_{}_VV_VH_dB_Lee5_10m.tif','PCA_S2_S1':'35_Sentinel_{}_PCA_S2_S1_10m.tif'}; LY={}
for y in ('2016','2026'):
    for k,t,_ in CO:
        f=os.path.join(O,FN[k].format(y)); ds=gdal.Open(f); l=QgsRasterLayer(f,f'Sentinel {y} {t}'); assert l.isValid(),f; r=QgsMultiBandColorRenderer(l.dataProvider(),1,2,3)
        for b,fn in zip((1,2,3),(r.setRedContrastEnhancement,r.setGreenContrastEnhancement,r.setBlueContrastEnhancement)): a=ds.GetRasterBand(b).ReadAsArray(); lo,hi=np.percentile(a[a>-9000],[2,98]); e=QgsContrastEnhancement(l.dataProvider().dataType(b)); e.setMinimumValue(float(lo)); e.setMaximumValue(float(hi)); e.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum); fn(e)
        l.setRenderer(r); l.saveNamedStyle(f[:-4]+'.qml'); pr.addMapLayer(l); LY[y,k]=l
Ly=QgsPrintLayout(pr); Ly.initializeDefaults(); Ly.setName('35_Sentinel_PCA_10m'); Ly.pageCollection().page(0).setPageSize(QgsLayoutSize(420,297)); Ly.renderContext().setDpi(600)
def put(i,x,y,w,h): Ly.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x,y)); i.attemptResize(QgsLayoutSize(w,h)); return i
def fmt(z,bold=False): f=QgsTextFormat(); q=QFont('Arial'); q.setBold(bold); f.setFont(q); f.setSize(z); f.setColor(QColor('black')); return f
def text(t,x,y,w,h,z,bold=False): l=QgsLayoutItemLabel(Ly); l.setText(t); l.setTextFormat(fmt(z,bold)); l.setMarginX(0); return put(l,x,y,w,h)
flat=lambda c: QgsFillSymbol.createSimple({'color':c,'outline_color':'black','outline_width':'0.2'})
text('Principal Component Analysis of Sentinel-2 and Sentinel-1 images',12,7,396,10,21,True); text('Antananarivo and its northern edge, Madagascar, in 2016 and 2026',12,18,396,7,13); W,gap=128,6
e=LY['2026','PCA_S2'].extent(); e.scale(.985); H=W*e.height()/e.width()
for i,(y,d2,d1) in enumerate((('2016','26 April 2016','10 May 2016'),('2026','4 May 2026','6 May 2026'))):
    for k,(c,t,_) in enumerate(CO):
        x=12+k*(W+gap); top=39+i*(H+7.5)
        if i==0: text(t,x,26.5,W,6,11.5,True)
        text({'PCA_S2':d2,'S1':d1,'PCA_S2_S1':f'{d2} and {d1}'}[c],x,top-5.7,W,5.5,10.5); m=QgsLayoutItemMap(Ly); put(m,x,top,W,H); m.setCrs(pr.crs()); m.setLayers([LY[y,c]]); m.setKeepLayerSet(True); m.zoomToExtent(e); m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(.3)); m0=m if (i,k)==(0,0) else m0
yb=39+2*H+7.5+3
for k,(_,_,ch) in enumerate(CO):
    for i,(c,t) in enumerate(zip(('#ff0000','#00ff00','#0000ff'),ch)): s=QgsLayoutItemShape(Ly); s.setShapeType(QgsLayoutItemShape.Rectangle); s.setSymbol(flat(c)); put(s,13+k*(W+gap)+i*38,yb,6,4); text(t,21+k*(W+gap)+i*38,yb-.5,30,6,10.5)
y=yb+11; sb=QgsLayoutItemScaleBar(Ly); sb.setStyle('Single Box'); sb.setLinkedMap(m0); sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel('km'); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(5); sb.setHeight(2); sb.setTextFormat(fmt(11)); put(sb,12,y+4,60,12); na=QgsLayoutItemPicture(Ly); na.setPicturePath(os.path.join(os.environ.get('QGIS_PREFIX_PATH',''),'svg','arrows','NorthArrow_02.svg')); put(na,100,y,13,16); na.setNorthMode(QgsLayoutItemPicture.GridNorth); na.setLinkedMap(m0)
text('Coordinate system: WGS 84 / UTM zone 38S (EPSG:32738)',146,y,128,6,10.5); text('Input bands: B02, B03, B04, B08, VV and VH. Pixel size: 10 m.',146,y+5.5,128,6,10.5); text('Stretch computed for each image: do not compare colours between dates. White: masked.',146,y+11,132,6,10); text('Sources: Copernicus Sentinel-2 Level-2A and Sentinel-1 GRD, terrain corrected (gamma0), 2016 and 2026.',146,y+17,126,12,10.5)
text('AMADOU Rafate | FARR Natalie | GEOFFROY Juliette\nAix-Marseille Universit\u00e9\nMaster 1 G\u00e9omatique et Mod\u00e9lisation Spatiale\nAcademic year 2026-2027',280,y,128,26,11); pr.layoutManager().addLayout(Ly)
pr.write(os.path.join(F,'04_QGIS_PROJECTS','Ankadivory_Sentinel_PCA_10m.qgz')); x=QgsLayoutExporter(Ly); s=QgsLayoutExporter.ImageExportSettings(); s.dpi=600; print('png',x.exportToImage(os.path.join(M,'35_Sentinel_PCA_10m.png'),s)); t=QgsLayoutExporter.PdfExportSettings(); t.dpi=600; print('pdf',x.exportToPdf(os.path.join(M,'35_Sentinel_PCA_10m.pdf'),t),'bas',round(y+26,1),flush=True); app.exitQgis()
