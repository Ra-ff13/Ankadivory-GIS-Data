# -*- coding: utf-8 -*-
"""Etape 8 : classes lues a l'oeil sur les vignettes (08c, 08d, 08e), un chiffre par point, dans l'ordre des couches. 0 = non interpretable (ignore).
Points a controler. A lancer dans QGIS (OGR)."""
import os
from osgeo import ogr, gdal
ogr.UseExceptions()
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"; G = os.path.join(P, '09_Training_Samples', 'Samples.gpkg')
L = {
'Training_Points_2026': '0342240044 6464641064 4522402464 6263434432 5553444434 3644426406 6014444205 5643434402 4224600440 4645344424 4646366354 0344446633 3433444403 6434244365 5026340445 4642435454 1423634240 3423446244 4535306035 4463446643',
'Validation_Points_2026': '4454344433 3425040432 4444330332 4435334431 3425320442 0443350404 6000423404 6434400443 4442344304 4444344334 4644034303 3444434442 4443454445 4434504434 3440346343 6430444644 5444433343 0344044344 3454324643 3444404102',
'Training_Points_2006': '0444443354 4624443440 3446450240 2544502204 2044024044 3532305042 4442344242 2044343043 3544422045 0044420604 4244053460 3364044444 6600400446 4406204424 6012315232 4400406604 6344140442 0602345044 0200354046 3444400445',
'Validation_Points_2006': '4244440443 4454365344 4443454234 0336404443 4333303422 4444434403 4443424042 4333445234 0433444444 4434440353 2644454403 4453644343 4325443324 4346444004 4333444431 4443440424 4444044444 4544335343 4344444445 2445444344',
'Training_Points_1985': '6244402031 4444400243 1326444545 3400340243 0143442533 2040444324 4440140340 3405434421 4443423441 0463442140 4401040232 2444434331 2446244404 3434604442 4424342130 4243440342 0644524406 3230434223 1201544323 4430432040',
'Validation_Points_1985': '4344440423 2444234244 4440334404 4444424444 0433303243 3442044403 4344404044 4440443404 4404244444 3444444444 4414024444 0444444444 4434430444 3420403444 3444443434 3404434343 4440460443 3340424314 0352404344 4444044444',
'Training_Water_2026': '0121002112 1221121110 1010122210 1100200121', 'Training_Water_2006': '2212102212 2212021120 2212221001 2211112102', 'Training_Water_1985': '0202022220 2212112211 2112012212 1212101012',
'Training_Built_1985': '6060666556 6666666666 0066606066 0666666606', 'Training_Bare_1985': '0550550550 0550505000 0500500000 0000050550',
'Training_Built_2006': '6606066606 0666666666 6666606660 0066660660', 'Training_Bare_2006': '0000520000 5005055500 0500000555 5050055005'}
ds = ogr.Open(G, 1)
for n, s in L.items():
    s = s.replace(' ', ''); y = n[-4:]; l = ds.GetLayerByName(n); have = {l.GetLayerDefn().GetFieldDefn(i).GetName() for i in range(l.GetLayerDefn().GetFieldCount())}
    for f, t in (('Class_ID', ogr.OFTInteger), ('Confidence', ogr.OFTInteger), ('Interpreter', ogr.OFTString), ('Reference_Image', ogr.OFTString), ('Comments', ogr.OFTString), ('Use', ogr.OFTString)):
        if f not in have: l.CreateField(ogr.FieldDefn(f, t))
    ids = sorted(f.GetFID() for f in l); assert len(s) in (40, 200) and len(ids) >= len(s), (n, len(s), len(ids)); l.StartTransaction()
    for k, fid in enumerate(ids[:len(s)]):
        c = int(s[k]); f = l.GetFeature(fid); tgt = n.split('_')[1] in ('Water', 'Built', 'Bare')
        if c: f['Class_ID'] = c
        else: f.SetFieldNull('Class_ID')
        f['Confidence'] = 2 if y == '2026' else 1
        f['Reference_Image'] = 'Sentinel-2 2026-05-04 (10 m) where available, Landsat 9 2026-05-20' if y == '2026' else {'2006': 'Landsat 5 2006-05-21 only', '1985': 'Landsat 5 1985-03-08 only'}[y]
        f['Comments'] = '' if c else 'Mixed or not interpretable: not used'
        f['Use'] = 'Validation (stratified random)' if n.startswith('Val') else 'Training' if not tgt or k % 2 == 0 else 'Supplementary test (targeted)'
        l.SetFeature(f)
    l.CommitTransaction(); print(n, {c: s.count(c) for c in '1234560'})
ds = None
