# -*- coding: utf-8 -*-
"""Etape 22 : grille de 480 m (16 x 16 pixels) dans un rayon de 30 km. Descriptif, correlations, VIF, Moran, OLS, GWR (bisquare adaptatif, AICc).
Variable expliquee : variation de la part de bati 2006-2026 (points de %). GWR ecrite en NumPy : une regression ponderee par cellule."""
import os, json, numpy as np, geopandas as gpd, rasterio
from shapely.geometry import box
from scipy.spatial import cKDTree
from pyproj import Transformer
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); rd = lambda *f: rasterio.open(j(*f)).read(1); K = 16; S = K*30; X0, Y1 = 709245, 7961635
L = [rd('10_Classifications', 'Final', f'15_Landsat_{d}_LULC.tif') for d in ('1985-03-08', '2006-05-21', '2026-05-20')]; ok = (L[0] > 0) & (L[1] > 0) & (L[2] > 0); H, W = (n//K for n in ok.shape); blk = lambda a: a[:H*K, :W*K].reshape(H, K, W, K).astype('float64').sum((1, 3)); n = blk(ok); mean = lambda a: blk(np.where(ok, a, 0))/np.maximum(n, 1)
V = {'Built_1985': mean(L[0] == 6)*100, 'Built_2006': mean(L[1] == 6)*100, 'Built_2026': mean(L[2] == 6)*100, 'Rice_2006': mean(L[1] == 2)*100, 'Veg_2006': mean(L[1] == 4)*100, 'Crops_2006': mean(L[1] == 3)*100, 'Water_2006': mean(L[1] == 1)*100}
for k, f in (('Elevation', ('Topography', '21_Elevation_30m.tif')), ('Slope', ('Topography', '21_Slope_30m.tif')), ('Dist_Roads', ('Distances', '21_Distance_Main_Roads_30m.tif')), ('Dist_Centres', ('Distances', '21_Distance_Urban_Centres_30m.tif')), ('Dist_Streams', ('Distances', '21_Distance_DEM_Streams_30m.tif'))): V[k] = mean(rd('14_Spatial_Analysis', *f).astype('float32'))
V['Change_2006_2026'] = V['Built_2026']-V['Built_2006']; r, c = np.indices((H, W)); X = X0+(c+.5)*S; Y = Y1-(r+.5)*S; cx, cy = Transformer.from_crs(4326, 32738, always_xy=True).transform(47.525, -18.91); V['Dist_City'] = np.hypot(X-cx, Y-cy); q = (n > .9*K*K) & (V['Dist_City'] < 30000)
D = {k: v[q] for k, v in V.items()}; xy = np.c_[X[q], Y[q]]; N = len(xy)
def table(f, R): open(j('20_Statistics', f), 'w', encoding='utf-8-sig', newline='').write('\n'.join(';'.join(str(round(float(v), 5) if isinstance(v, (float, np.floating)) else v) for v in r) for r in R)+'\n')
table('22_Grid_Descriptive.csv', [['Variable', 'n', 'Mean', 'Std', 'Min', 'Median', 'Max']]+[[k, N, v.mean(), v.std(), v.min(), np.median(v), v.max()] for k, v in D.items()])
T = cKDTree(xy); nb = [np.array([k for k in a if k != i]) for i, a in enumerate(T.query_ball_point(xy, S*1.5))]; I = np.concatenate([np.full(len(a), i) for i, a in enumerate(nb)]); J = np.concatenate(nb); w = 1/np.bincount(I, minlength=N)[I]; rng = np.random.default_rng(0)
def moran(v, p=499): z = v-v.mean(); m = lambda z: (z[I]*z[J]*w).sum()/(z@z)*N/w.sum(); o = m(z); s = [m(rng.permutation(z)) for _ in range(p)]; return o, (o-np.mean(s))/np.std(s), (np.sum(np.array(s) >= o)+1)/(p+1)
M = [['Variable', "Moran's I", 'z-score (499 permutations)', 'pseudo p-value']]+[[k, *moran(D[k])] for k in ('Built_1985', 'Built_2006', 'Built_2026', 'Change_2006_2026', 'Rice_2006')]
XV = ['Built_2006', 'Rice_2006', 'Slope', 'Elevation', 'Dist_Roads', 'Dist_City', 'Dist_Streams']; A = np.stack([D[k] for k in XV], 1); Z = (A-A.mean(0))/A.std(0); y = D['Change_2006_2026']; B = np.c_[np.ones(N), Z]; nm = ['Intercept']+XV
Cc = np.corrcoef(np.c_[y, A].T); table('22_Correlations.csv', [['Variable', 'Change_2006_2026']+XV]+[[k]+list(Cc[i]) for i, k in enumerate(['Change_2006_2026']+XV)]); vif = np.diag(np.linalg.inv(np.corrcoef(A.T)))
G = np.linalg.inv(B.T@B); b = G@B.T@y; e = y-B@b; p = B.shape[1]; se = np.sqrt(np.diag(G@(B.T*(e**2))@B@G)*N/(N-p)); r2 = 1-e@e/((y-y.mean())@(y-y.mean())); s2 = e@e/N; aic = N*np.log(s2)+N*np.log(2*np.pi)+N*(N+p)/(N-2-p); M.append(['OLS residuals', *moran(e)])
res = []; best = None
for k in (100, 200, 400, 800):
    d, id_ = T.query(xy, k=k+1); h = d[:, -1:]; ww = (1-(d/h)**2)**2; Be = np.empty((N, p)); tr = 0
    for s in range(0, N, 1000):
        Xb = B[id_[s:s+1000]]; W_ = ww[s:s+1000]; XW = Xb*W_[..., None]; g = np.linalg.pinv(np.einsum('nki,nkj->nij', XW, Xb)); Be[s:s+1000] = np.einsum('nij,nkj,nk->ni', g, XW, y[id_[s:s+1000]]); tr += np.einsum('ni,nij,nj->', B[s:s+1000], g, XW[:, 0])
    eg = y-(B*Be).sum(1); a = N*np.log(eg@eg/N)+N*np.log(2*np.pi)+N*(N+tr)/(N-2-tr); res.append([k, float(tr), float(a), 1-eg@eg/((y-y.mean())@(y-y.mean()))]); print('GWR', res[-1], flush=True)
    if best is None or a < best[0]: best = (a, k, Be, eg, res[-1][3])
M.append([f'GWR residuals ({best[1]} neighbours)', *moran(best[3])]); table('22_Moran.csv', M); table('22_OLS.csv', [['Variable', 'Standardised coefficient (points of %)', 'Robust std error (HC1)', 't', 'VIF']]+[[k, b[i], se[i], b[i]/se[i], '' if i == 0 else vif[i-1]] for i, k in enumerate(nm)]+[['R2', r2], ['AICc', aic], ['n', N]])
table('22_GWR.csv', [['Neighbours', 'Effective parameters', 'AICc', 'R2']]+res+[[], ['Variable', 'Min', 'Q1', 'Median', 'Q3', 'Max']]+[[k, *np.percentile(best[2][:, i], [0, 25, 50, 75, 100])] for i, k in enumerate(nm)])
g = gpd.GeoDataFrame({k: v.round(3) for k, v in D.items()} | {f'GWR_{k}': best[2][:, i].round(3) for i, k in enumerate(nm)} | {'OLS_residual': e.round(3), 'GWR_residual': best[3].round(3)}, geometry=[box(a-S/2, d-S/2, a+S/2, d+S/2) for a, d in xy], crs=32738); g.to_file(j('14_Spatial_Analysis', '22_Grid_480m.gpkg'), layer='Grid_480m', driver='GPKG'); print(M); print(nm, b.round(3), (b/se).round(1), 'R2', r2, 'AICc', aic, 'VIF', vif.round(2)); print('OK')
