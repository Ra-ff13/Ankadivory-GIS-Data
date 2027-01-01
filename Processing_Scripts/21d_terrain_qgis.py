# -*- coding: utf-8 -*-
"""Relief sur une grille elargie de 9 km (QGIS 3.44, GDAL et GRASS). Le decoupage final est fait par 21e."""
import os, glob
from osgeo import gdal; gdal.UseExceptions(); gdal.SetConfigOption('GDAL_PAM_ENABLED', 'NO')
import processing
P = r"D:\CV LETTRE STAGE ALTERNANCE 13\ANKADIVORY_URBAN_EXPANSION_PROJECT_600DPI"; O = os.path.join(P, '04_Preprocessing', 'DEM_padded'); o = lambda n: os.path.join(O, n + '.tif')
X0, Y1, NC, NR, M = 709245, 7961635, 3066, 3080, 300; B = [X0-M*30, Y1-(NR+M)*30, X0+(NC+M)*30, Y1+M*30]
if not os.path.exists(o('elevation')):
    gdal.Warp(o('elevation'), glob.glob(os.path.join(P, '03_Original_Data', 'DEM', '*.tif')), dstSRS='EPSG:32738', outputBounds=B, xRes=30, yRes=30, resampleAlg='bilinear', outputType=gdal.GDT_Float32, dstNodata=-9999, creationOptions=['COMPRESS=DEFLATE'])
G = {'GRASS_REGION_PARAMETER': f'{B[0]},{B[2]},{B[1]},{B[3]} [EPSG:32738]', 'GRASS_REGION_CELLSIZE_PARAMETER': 30}
if not os.path.exists(o('slope')):
    processing.run('grass:r.slope.aspect', {'elevation': o('elevation'), 'format': 0, 'precision': 0, '-a': False, '-e': True, '-n': False, 'zscale': 1, 'min_slope': 0, 'slope': o('slope'), 'aspect': o('aspect'), 'pcurvature': o('profile_curvature'), 'tcurvature': o('tangential_curvature'), 'dx': None, 'dy': None, 'dxx': None, 'dyy': None, 'dxy': None, **G})
if not os.path.exists(o('flow_accumulation')):
    processing.run('grass:r.watershed', {'elevation': o('elevation'), 'depression': None, 'flow': None, 'disturbed_land': None, 'blocking': None, 'threshold': 1000, 'max_slope_length': None, 'convergence': 5, 'memory': 800, '-s': False, '-m': False, '-4': False, '-a': True, '-b': True, 'accumulation': o('flow_accumulation'), 'drainage': o('flow_direction'), 'stream': o('streams'), 'basin': None, 'half_basin': None, 'length_slope': None, 'slope_steepness': None, 'tci': None, 'spi': None, **G})
if not os.path.exists(o('hillshade')): gdal.DEMProcessing(o('hillshade'), o('elevation'), 'hillshade', azimuth=315, altitude=45, computeEdges=True, creationOptions=['COMPRESS=DEFLATE'])
for f in sorted(glob.glob(O + r'\*.tif')):
    d = gdal.Open(f); b = d.GetRasterBand(1); a = b.ReadAsArray(buf_xsize=600, buf_ysize=600); print(os.path.basename(f), d.RasterXSize, d.RasterYSize, b.GetNoDataValue(), a.min(), a.max())
