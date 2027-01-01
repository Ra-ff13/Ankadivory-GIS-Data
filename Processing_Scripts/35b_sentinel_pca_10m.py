# -*- coding: utf-8 -*-
"""Etape 35b : PCA Sentinel-2 (B02, B03, B04, B08) et Sentinel-1 (VV, VH) refaite a 10 m avec les images d'origine. Meme methode que l'etape 34 :
filtre de Lee 5 x 5 sur l'intensite lineaire, puis dB ; PCA sur la matrice de correlation ; nuages et ombres (SCL 1, 3, 8, 9, 10) exclus en 2026.
En 2016 le masque SCL n'est pas utilise : controle a l'oeil, il prend des champs humides pour des ombres et des toits clairs pour des nuages, et l'image est sans nuage."""
import os, csv, numpy as np, rasterio, pandas as pd
from scipy.ndimage import uniform_filter
F=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); I=os.path.join(F,'03_SATELLITE_DATA_INVENTORY','Sentinel_10m'); O=os.path.join(F,'09_PCA_MNF'); S=os.path.join(F,'17_STATISTICS_AND_CHARTS'); os.makedirs(S,exist_ok=True)
rd=lambda n: rasterio.open(os.path.join(I,n)).read(1).astype('float32'); prof=rasterio.open(os.path.join(I,'Sentinel2_L2A_2016-04-26_B02_10m.tif')).profile; T=prof['transform']
def lee(a,k=5): m=uniform_filter(a,k); v=np.maximum(uniform_filter(a*a,k)-m*m,0); c=np.median(v/np.maximum(m*m,1e-9)); vn=c*m*m; w=np.clip((v-vn)/np.maximum(v,1e-12),0,1); return m+w*(a-m)
def write(n,a,d):
    with rasterio.open(os.path.join(O,n),'w',**dict(prof,count=len(a),dtype='float32',nodata=-9999,predictor=3)) as s: s.write(a.astype('float32')); s.descriptions=d
def table(f,R): open(os.path.join(S,f),'w',encoding='utf-8-sig',newline='').write('\n'.join(';'.join(str(round(float(v),4) if isinstance(v,(float,np.floating)) else v) for v in q) for q in R)+'\n'); [print([round(float(v),3) if isinstance(v,(float,np.floating)) else v for v in q],flush=True) for q in R]
D={}; R=[['Date','PCA','Component','Variance (%)','Cumulative (%)','Loading Blue','Loading Green','Loading Red','Loading NIR','Loading VV','Loading VH']]; NM=('Blue','Green','Red','NIR','VV','VH'); CR=[['Date','Variable',*NM]]
for y,d2,d1,off in (('2016','2016-04-26','2016-05-10',0),('2026','2026-05-04','2026-05-06',-1000)):
    o=np.stack([(rd(f'Sentinel2_L2A_{d2}_{b}_10m.tif')+off)/1e4 for b in ('B02','B03','B04','B08')]); s=[rd(f'Sentinel1_RTC_gamma0_{d1}_{b}_10m.tif') for b in ('VV','VH')]; db=np.stack([10*np.log10(np.maximum(lee(a),.0005)) for a in s]); scl=rd(f'Sentinel2_L2A_{d2}_SCL_10m.tif'); ok=np.isfinite(o).all(0)&(scl>0)&(~np.isin(scl,(1,3,8,9,10)) if y=='2026' else True); D[y]=(o,db,ok); print(y,'pixels gardes %',ok.mean()*100,'moyennes',o[:,ok].mean(1).round(4),db[:,ok].mean(1).round(2),flush=True)
    V=np.concatenate([o,db]); X=V[:,ok].T.astype('float64'); C=np.corrcoef(X.T); CR+=[[y,n,*C[i]] for i,n in enumerate(NM)]
    for tag,k in (('S2 only',4),('S2 and S1',6)):
        Z=(X[:,:k]-X[:,:k].mean(0))/X[:,:k].std(0); w,U=np.linalg.eigh(np.corrcoef(X[:,:k].T)); q=np.argsort(w)[::-1]; w,U=w[q],U[:,q]; U*=np.sign(U[np.abs(U).argmax(0),range(k)]); A=np.full((k,*ok.shape),-9999,'float32'); A[:,ok]=(Z@U).T; L=U*np.sqrt(w); cu=np.cumsum(w/w.sum())*100
        write(f'35_Sentinel_{y}_PCA_{"S2" if k==4 else "S2_S1"}_10m.tif',A[:3],[f'PC{i+1} {w[i]/w.sum()*100:.1f}%' for i in range(3)]); R+=[[y,tag,f'PC{i+1}',w[i]/w.sum()*100,cu[i],*L[:,i],*(['','']if k==4 else [])] for i in range(k)]
    write(f'35_Sentinel1_{y}_VV_VH_dB_Lee5_10m.tif',np.where(ok,np.stack([db[0],db[1],db[0]-db[1]]),-9999),['VV dB','VH dB','VV - VH dB']); write(f'35_Sentinel2_{y}_B02_B03_B04_B08_10m.tif',np.where(ok,o,-9999),['B02','B03','B04','B08'])
table('35_Sentinel_PCA_10m.csv',R); table('35_Sentinel_Correlations_10m.csv',CR)
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
from sklearn.metrics import f1_score
p=pd.read_csv(os.path.join(I,'pts2026.csv')); c=((p.x-T.c)/10).astype(int).values; r=((T.f-p.y)/10).astype(int).values; o,db,ok=D['2026']; m=(c>=0)&(r>=0)&(c<ok.shape[1])&(r<ok.shape[0]); m[m]=ok[r[m],c[m]]; y_=p.c.values[m]; X=np.concatenate([o,db])[:,r[m],c[m]].T; print('points',np.bincount(y_,minlength=7)[1:]); keep=np.isin(y_,[k for k in range(1,7) if (y_==k).sum()>=5]); X,y_=X[keep],y_[keep]; Q=[['Variables','Points','Mean accuracy (%), 20 repeats of 5-fold CV','Std','F1 Built-up','F1 Rice']]
for t,k in (('S2: 4 bands',4),('S2 and S1: 6 variables',6)):
    a,b,e=[],[],[]
    for s in range(20): g=cross_val_predict(make_pipeline(StandardScaler(),LinearDiscriminantAnalysis()),X[:,:k],y_,cv=StratifiedKFold(5,shuffle=True,random_state=s)); a.append((g==y_).mean()*100); b.append(f1_score(y_==6,g==6)); e.append(f1_score(y_==2,g==2))
    Q.append([t,len(y_),np.mean(a),np.std(a),np.mean(b),np.mean(e)])
table('35_Sentinel_S1_Benefit_10m.csv',Q); print('OK')
