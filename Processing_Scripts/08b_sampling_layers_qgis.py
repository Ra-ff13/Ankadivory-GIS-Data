# -*- coding: utf-8 -*-
"""Charge les couches d'echantillons : symboles par classe et formulaire a listes deroulantes (QGIS 3.44)."""
import os, shutil, datetime
from qgis.core import *
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"; pr = QgsProject.instance(); Q = os.path.join(P, '22_QGIS_Projects', 'Ankadivory_Master_Project.qgz')
assert os.path.normcase(os.path.normpath(pr.fileName())) == os.path.normcase(Q)
CL = [(1, 'Water', '#1f78ff'), (2, 'Rice Paddies', '#a6e06f'), (3, 'Other Croplands', '#ffe600'), (4, 'Natural Vegetation', '#006400'), (5, 'Bare Soil', '#8b5a2b'), (6, 'Built-up Areas', '#e31a1c')]
root = pr.layerTreeRoot(); g = root.findGroup('00 Samples') or root.insertGroup(0, '00 Samples')
for y in ('1985', '2006', '2026'):
    for kind in ('Validation_Points', 'Training_Polygons'):
        n = f'{kind.replace("_", " ")} {y}'
        if pr.mapLayersByName(n): continue
        l = QgsVectorLayer(os.path.join(P, '09_Training_Samples', 'Samples.gpkg') + f'|layername={kind}_{y}', n, 'ogr'); assert l.isValid(), n
        pt = kind[0] == 'V'; mk = lambda c: QgsMarkerSymbol.createSimple({'name': 'circle', 'color': c, 'outline_color': 'black', 'size': '2.6'}) if pt else QgsFillSymbol.createSimple({'color': c, 'outline_color': 'black', 'outline_width': '0.3'})
        l.setRenderer(QgsCategorizedSymbolRenderer('Class_ID', [QgsRendererCategory(i, mk(c), t) for i, t, c in CL] + [QgsRendererCategory(None, mk('white'), 'To interpret')]))
        ix = l.fields().indexOf('Class_ID'); l.setEditorWidgetSetup(ix, QgsEditorWidgetSetup('ValueMap', {'map': [{t: str(i)} for i, t, _ in CL]}))
        if pt: l.setEditorWidgetSetup(l.fields().indexOf('Confidence'), QgsEditorWidgetSetup('ValueMap', {'map': [{'High': '3'}, {'Medium': '2'}, {'Low': '1'}]}))
        for f in ('Interpreter',): l.setEditorWidgetSetup(l.fields().indexOf(f), QgsEditorWidgetSetup('ValueMap', {'map': [{'Rafate': 'Rafate'}, {'Natalie': 'Natalie'}, {'Juliette': 'Juliette'}]}))
        if pt:
            c = l.editFormConfig()
            for f in ('fid', 'Point_ID', 'Stratum'):
                i = l.fields().indexOf(f)
                if i >= 0: c.setReadOnly(i, True)
            l.setEditFormConfig(c)
        pr.addMapLayer(l, False); g.addLayer(l).setItemVisibilityChecked(False); print(n, l.featureCount(), [f.name() for f in l.fields()])
assert pr.write(); shutil.copy2(Q, os.path.join(P, '26_Backups', f'Ankadivory_Master_Project_{datetime.datetime.now():%Y%m%d_%H%M}_step08.qgz'))
