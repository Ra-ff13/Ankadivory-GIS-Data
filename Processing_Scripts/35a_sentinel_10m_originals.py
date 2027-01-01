# -*- coding: utf-8 -*-
"""Etape 35a : memes scenes Sentinel que les exports JPG, relues a 10 m dans l'archive publique (Microsoft Planetary Computer).
Sentinel-2 L2A : B02, B03, B04, B08 (10 m) et SCL. Sentinel-1 RTC : gamma0 lineaire VV et VH, corrige du relief, 10 m. Fenetre : emprise des exports."""
import os, glob, json, urllib.request, numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds, Resampling
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'03_SATELLITE_DATA_INVENTORY','Sentinel_10m')
I=os.path.join(R,'DEVOIR GADAL DECEMBRE','images sentinel'); inv=[]
for x in sorted(glob.glob(os.path.join(I,'*','*','*'))):
    if '._' in x or not x.lower().endswith(('.tiff','.tif','.jpg')): continue
    s=rasterio.open(x); inv.append([os.path.relpath(x,I),s.width,s.height,s.dtypes[0],str(s.crs),round(s.res[0],7)]); print(inv[-1],flush=True)
b=rasterio.open(glob.glob(os.path.join(I,'2026','Sentinel-2 L2A','2026*_B04_*.tiff'))[0]).bounds; l,bo,r,t=transform_bounds(4326,32738,*b)
l,bo,r,t=(np.floor(l/10)*10,np.floor(bo/10)*10,np.ceil(r/10)*10,np.ceil(t/10)*10); W,H=int((r-l)/10),int((t-bo)/10); T=rasterio.transform.from_origin(l,t,10,10); print('grille',l,bo,r,t,W,H,flush=True)
api='https://planetarycomputer.microsoft.com/api/'; J=lambda u,d=None: json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(d).encode() if d else None,headers={'Content-Type':'application/json'}),timeout=60))
rep=[]
for c,ids in (('sentinel-2-l2a',['S2A_MSIL2A_20160426T070252_R120_T38KQE_20210211T062716','S2A_MSIL2A_20160426T070252_R120_T38KQD_20210211T062718','S2C_MSIL2A_20260504T070231_R120_T38KQE_20260504T113117','S2C_MSIL2A_20260504T070231_R120_T38KQD_20260504T113117']),('sentinel-1-rtc',['S1A_IW_GRDH_1SDV_20160510T021859_20160510T021924_011190_010E75_rtc','S1A_IW_GRDH_1SDV_20260506T021926_20260506T021951_064390_081BBD_rtc'])):
    for y in ('2016','2026'):
        IT=[J(api+f'stac/v1/collections/{c}/items/{i}') for i in ids if ('_'+y) in i]; tok=J(api+'sas/v1/token/'+c)['token']
        for a in (('B02','B03','B04','B08','SCL') if 's2' in c or '2-l2a' in c else ('vv','vh')):
            out=np.zeros((H,W),'float32')
            for it in IT:
                with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY=5,GDAL_HTTP_RETRY_DELAY=3), rasterio.open(it['assets'][a]['href']+'?'+tok) as s:
                    info=[it['id'],a,s.dtypes[0],s.res[0],str(s.crs),s.nodata]
                    with WarpedVRT(s,crs='EPSG:32738',transform=T,width=W,height=H,resampling=Resampling.nearest,nodata=s.nodata if s.nodata is not None else 0) as v: z=v.read(1).astype('float32')
                z=np.where(np.isfinite(z)&(z>0),z,0); out=np.where(out==0,z,out); rep.append(info)
            dt='float32' if c.endswith('rtc') else ('uint8' if a=='SCL' else 'uint16'); d=IT[0]['properties']['datetime'][:10]; n=('Sentinel1_RTC_gamma0' if dt=='float32' else 'Sentinel2_L2A')+f'_{d}_{a.upper()}_10m.tif'
            with rasterio.open(os.path.join(O,n),'w',driver='GTiff',width=W,height=H,count=1,dtype=dt,crs='EPSG:32738',transform=T,nodata=0,compress='deflate',tiled=True) as w: w.write(out.astype(dt),1); w.update_tags(SOURCE=' + '.join(i['id'] for i in IT),ARCHIVE='Microsoft Planetary Computer, '+c,DATE=d)
            print(n,round(float((out>0).mean()*100),2),'% valide',np.percentile(out[out>0],[1,50,99]).round(4),flush=True)
        for it in IT: print(it['id'],{k:v for k,v in it['properties'].items() if any(q in k for q in ('orbit','baseline','cloud','polar','processing','instrument'))},flush=True)
json.dump({'grid':[l,bo,r,t,W,H],'read':rep,'exports_received':inv},open(os.path.join(O,'35a_sources.json'),'w'),indent=1); print('OK')
