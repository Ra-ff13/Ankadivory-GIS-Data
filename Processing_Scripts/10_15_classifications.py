# -*- coding: utf-8 -*-
"""Etapes 8 (signatures, separabilite) et 10 a 15 : Random Forest, KNN, MLP, SOM, SVM, validation.
Apprentissage : points interpretes + cibles 'Training'. Reglages par validation croisee groupee (un point = un groupe). Test : points stratifies aleatoires,
precision ponderee par la surface des strates ; points cibles 'Supplementary test' pour les classes rares, rapportes a part."""
import os, json, csv, warnings, time
import numpy as np, geopandas as gpd, rasterio, joblib
from scipy.ndimage import uniform_filter
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.metrics import f1_score
warnings.filterwarnings('ignore')
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.join(P, '09_Training_Samples', 'Samples.gpkg'); X0, Y1 = 709245, 7961635; NC = 6; N = ['Water', 'Rice Paddies', 'Other Croplands', 'Natural Vegetation', 'Bare Soil', 'Built-up Areas']
j = lambda *a: os.path.join(P, *a); rd = lambda f, b=None: rasterio.open(j(f)).read(b) if b else rasterio.open(j(f)).read()
class SOM(BaseEstimator, ClassifierMixin):
    """Carte auto-organisatrice (Kohonen, version batch) : neurones appris sans classes sur les pixels, puis chaque neurone recoit la classe majoritaire (ponderee) des points d'apprentissage les plus proches."""
    def __init__(self, side=10, epochs=30, pixels=None): self.side = side; self.epochs = epochs; self.pixels = pixels
    def bmu(self, X): return np.concatenate([((X[i:i+20000, None]-self.W_[None])**2).sum(2).argmin(1) if self.W_.shape[0] < 30 else (-2*X[i:i+20000]@self.W_.T+(self.W_**2).sum(1)).argmin(1) for i in range(0, len(X), 20000)])
    def fit(self, X, y):
        U = X if self.pixels is None else self.pixels; r = np.random.default_rng(0); s = self.side; g = np.indices((s, s)).reshape(2, -1).T; self.W_ = U[r.choice(len(U), s*s, replace=False)].astype('float64')
        for e in range(self.epochs):
            sg = s/2*(0.5/(s/2))**(e/(self.epochs-1)); b = self.bmu(U); n = np.bincount(b, minlength=s*s); S = np.stack([np.bincount(b, U[:, k], s*s) for k in range(U.shape[1])], 1); H = np.exp(-((g[:, None]-g[None])**2).sum(2)/(2*sg*sg)); self.W_ = (H@S)/np.maximum(H@n, 1e-9)[:, None]
        self.classes_ = np.unique(y); w = {c: 1/(y == c).sum() for c in self.classes_}; self.lab_ = np.zeros(s*s, int); b = self.bmu(X)
        for k in range(s*s):
            q = np.nonzero(b == k)[0]
            if len(q) == 0: q = np.argsort(((X-self.W_[k])**2).sum(1))[:3]
            self.lab_[k] = max(self.classes_, key=lambda c: sum(w[c] for t in q if y[t] == c))
        return self
    def predict(self, X): return self.lab_[self.bmu(X)]
class Sc(BaseEstimator, ClassifierMixin):
    pass
def write(f, a, dt, nod, prof): prof = dict(prof, count=1, dtype=dt, nodata=nod, compress='deflate', tiled=True); os.makedirs(os.path.dirname(f), exist_ok=True); s = rasterio.open(f, 'w', **prof); s.write(a.astype(dt), 1); s.close()
def table(f, rows): open(j('20_Statistics', f), 'w', encoding='utf-8-sig', newline='').write('\n'.join(';'.join(str(round(v, 4) if isinstance(v, float) else v) for v in r) for r in rows)+'\n')
def metrics(y, p, w):
    M = np.zeros((NC, NC)); np.add.at(M, (y-1, p-1), w); t = M.sum(); d = np.diag(M); r = M.sum(1); c = M.sum(0); pe = (r*c).sum()/t**2; oa = d.sum()/t; pa = np.where(r > 0, d/np.maximum(r, 1e-12), np.nan); ua = np.where(c > 0, d/np.maximum(c, 1e-12), np.nan); f = np.where(r+c > 0, 2*d/np.maximum(r+c, 1e-12), np.nan); return M, oa, (oa-pe)/(1-pe), pa, ua, f
comp = [['Date', 'Algorithm', 'CV macro F1', 'OA unweighted', 'OA area-weighted', 'Kappa area-weighted', 'Macro F1 all test points', 'F1 Water', 'F1 Rice', 'F1 Croplands', 'F1 Vegetation', 'F1 Bare', 'F1 Built-up', 'Supplementary test: recall Water', 'Supp. recall Rice', 'Supp. recall Bare', 'Supp. recall Built-up', 'n test', 'n supp.', 'Best parameters']]; pcl = [['Date', 'Algorithm', 'Class', 'Test points', "Producer's accuracy (recall), area-weighted", "User's accuracy (precision), area-weighted", 'F1 area-weighted', 'Recall unweighted, all test points', 'Precision unweighted, all test points']]; cms = {}; imp = [['Date', 'Variable', 'Random Forest importance']]; sep = [['Date', 'Class A', 'Class B', 'Jeffries-Matusita distance (0 to 2)']]; sig = [['Date', 'Class', 'n points', 'Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2']]
D8 = json.load(open(j('24_Processing_Parameters', '08_sampling_design.json')))['dates']; T0 = time.time()
slope = rd('14_Spatial_Analysis/Topography/21_Slope_30m.tif', 1).astype('float32'); hand = rd('14_Spatial_Analysis/Topography/21_Height_Above_Nearest_Stream_30m.tif', 1).astype('float32')
for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
    y = d[:4]; src = rasterio.open(j(f'04_Preprocessing/01_Landsat_{d}_SR_6bands_30m.tif')); prof = src.profile; a = src.read().astype('float32'); ok = a[0] != -9999; B, Gn, R, NI, S1, S2 = a; q = lambda u, v: (u-v)/np.where(abs(u+v) < .001, .001, u+v)
    mn = rd(f'07_MNF/04_Landsat_{d}_MNF_6components.tif').astype('float32')[:4]; nir0 = np.where(ok, NI, 0); ndb = np.where(ok, q(S1, NI), 0); cnt = np.maximum(uniform_filter(ok.astype('float32'), 7), .02); m7 = lambda v: uniform_filter(v, 7)/cnt
    nd = np.where(ok, q(NI, R), 0); sd = np.sqrt(np.maximum(m7(nd*nd)-m7(nd)**2, 0)); bsi = ((S1+R)-(NI+B))/np.maximum(S1+R+NI+B, .001)
    F = {'Blue': B, 'Green': Gn, 'Red': R, 'NIR': NI, 'SWIR1': S1, 'SWIR2': S2, 'NDVI': q(NI, R), 'MNDWI': q(Gn, S1), 'NDBI': q(S1, NI), 'BSI': bsi, 'UI': q(S2, NI), 'MNF1': mn[0], 'MNF2': mn[1], 'MNF3': mn[2], 'MNF4': mn[3], 'NDVI mean 7x7': m7(nd), 'NDVI std 7x7': sd, 'NDBI mean 7x7': m7(ndb), 'Slope': slope, 'Height above stream': np.clip(hand, 0, 200)}
    names = list(F); X = np.stack([F[k] for k in names], -1); ok &= np.isfinite(X).all(-1) & (slope > -1); X[~ok] = 0
    def pts(layer, use=None):
        g = gpd.read_file(G, layer=layer); g = g[g.Class_ID.notna()]; g = g[g.Use == use] if use else g; r = ((Y1-g.geometry.y)/30).astype(int).values; c = ((g.geometry.x-X0)/30).astype(int).values; k = ok[r, c]; return g[k], r[k], c[k], g.Class_ID.astype(int).values[k]
    tr = [pts(f'Training_{t}_{y}', 'Training') for t in ('Points', 'Water') + (() if y == '2026' else ('Built', 'Bare'))]; r = np.concatenate([t[1] for t in tr]); c = np.concatenate([t[2] for t in tr]); lab = np.concatenate([t[3] for t in tr])
    # pixel central + 4 voisins si leur spectre ressemble au centre (distance normalisee < 1)
    Z = (X[..., :6]-X[ok][:, :6].mean(0))/X[ok][:, :6].std(0); Xt = []; yt = []; gr = []
    for i in range(len(r)):
        for dr, dc in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0)):
            u, v = r[i]+dr, c[i]+dc
            if 0 <= u < X.shape[0] and 0 <= v < X.shape[1] and ok[u, v] and ((dr, dc) == (0, 0) or np.sqrt(((Z[u, v]-Z[r[i], c[i]])**2).mean()) < .6): Xt.append(X[u, v]); yt.append(lab[i]); gr.append(i)
    Xt, yt, gr = np.array(Xt), np.array(yt), np.array(gr); gv, rv, cv_, yv = pts(f'Validation_Points_{y}'); st = gv.Stratum.values; Ws = {int(k): v for k, v in D8[y]['stratum_area_share'].items()}; w = np.array([Ws[s]/(st == s).sum() for s in st])
    sup = [pts(f'Training_{t}_{y}', 'Supplementary test (targeted)') for t in ('Water',) + (() if y == '2026' else ('Built', 'Bare'))]; rs = np.concatenate([t[1] for t in sup]); cs = np.concatenate([t[2] for t in sup]); ys = np.concatenate([t[3] for t in sup])
    print(d, 'points', np.bincount(lab, minlength=7)[1:], 'pixels', len(yt), 'test', np.bincount(yv, minlength=7)[1:], 'supp', np.bincount(ys, minlength=7)[1:], flush=True)
    for k in range(1, 7): sig.append([d, N[k-1], int((lab == k).sum())]+[float(v) for v in X[r[lab == k], c[lab == k]][:, :6].mean(0)])
    for i in range(1, 7):
        for k in range(i+1, 7):
            A, C = (Xt[yt == t][:, :6].astype('float64') for t in (i, k)); ca, cc = np.cov(A.T)+1e-7*np.eye(6), np.cov(C.T)+1e-7*np.eye(6); m = (ca+cc)/2; dm = A.mean(0)-C.mean(0); bh = dm@np.linalg.solve(m, dm)/8+.5*np.log(np.linalg.det(m)/np.sqrt(np.linalg.det(ca)*np.linalg.det(cc))); sep.append([d, N[i-1], N[k-1], float(2*(1-np.exp(-bh)))])
    sc = StandardScaler().fit(X[ok][::50]); Xs = sc.transform(Xt); rng = np.random.default_rng(1); pool = sc.transform(X[ok][rng.choice(ok.sum(), 20000, replace=False)]); cv = StratifiedGroupKFold(5, shuffle=True, random_state=1)
    M = {'Random_Forest': (RandomForestClassifier(random_state=1, n_jobs=1), {'n_estimators': [200, 500], 'max_depth': [None, 12], 'max_features': ['sqrt', 8], 'class_weight': [None, 'balanced']}),
         'KNN': (KNeighborsClassifier(weights='distance'), {'n_neighbors': [3, 5, 7, 9]}), 'MLP': (MLPClassifier(activation='relu', solver='adam', max_iter=800, tol=1e-4, n_iter_no_change=20, random_state=1), {'hidden_layer_sizes': [(16,), (32,), (32, 16)], 'alpha': [.01, .3, 1], 'learning_rate_init': [.003]}),
         'SVM': (SVC(kernel='rbf', class_weight='balanced'), {'C': [1, 5, 20, 80], 'gamma': [.01, .03, .1]}), 'SOM': (SOM(pixels=pool), {'side': [8, 12, 16]})}
    I = np.nonzero(ok.ravel())[0]; XA = X.reshape(-1, X.shape[2])
    for a_, (mod, grid) in M.items():
        gs = GridSearchCV(mod, grid, scoring='f1_macro', cv=cv, n_jobs=1 if a_ == 'SOM' else 3).fit(Xs, yt, groups=gr); best = gs.best_estimator_; out = np.zeros(ok.size, 'uint8'); conf = np.zeros(ok.size, 'float32')
        def pred(i): z = sc.transform(XA[I[i:i+200000]]); pr = best.predict_proba(z) if hasattr(best, 'predict_proba') and a_ in ('Random_Forest', 'MLP') else None; return i, (best.classes_[pr.argmax(1)] if pr is not None else best.predict(z)), (pr.max(1) if pr is not None else None)
        for i, l, p_ in joblib.Parallel(n_jobs=3, prefer='threads' if a_ != 'SVM' else 'processes')(joblib.delayed(pred)(i) for i in range(0, len(I), 200000)) if a_ != 'SVM' else map(pred, range(0, len(I), 200000)):
            out[I[i:i+200000]] = l
            if p_ is not None: conf[I[i:i+200000]] = p_
        o = out.reshape(ok.shape); write(j('10_Classifications', a_, f'10_Landsat_{d}_{a_}.tif'), o, 'uint8', 0, prof)
        if a_ in ('Random_Forest', 'MLP'): cf = np.where(ok, conf.reshape(ok.shape), -9999); write(j('10_Classifications', a_, f'10_Landsat_{d}_{a_}_confidence.tif'), cf, 'float32', -9999, prof)
        pv = o[rv, cv_].astype(int); ps = o[rs, cs].astype(int); Mw, oa, ka, pa, ua, _ = metrics(yv, pv, w); yy = np.r_[yv, ys]; pp = np.r_[pv, ps]; Ma, oa2, _, ra, ca_, fa = metrics(yy, pp, np.ones(len(yy))); rec = lambda k: float((ps[ys == k] == k).mean()) if (ys == k).any() else 'n/a'
        comp.append([d, a_, float(gs.best_score_), float((pv == yv).mean()), float(oa), float(ka), float(np.nanmean(fa))]+[float(v) for v in fa]+[rec(1), rec(2), rec(5), rec(6), len(yv), len(ys), str(gs.best_params_)]); cms[f'{d} {a_}'] = {'random_points': metrics(yv, pv, np.ones(len(yv)))[0].astype(int).tolist(), 'supplementary': metrics(ys, ps, np.ones(len(ys)))[0].astype(int).tolist(), 'area_proportions': Mw.round(5).tolist()}
        f1w = metrics(yv, pv, w)[5]; pcl += [[d, a_, N[k], int((yv == k+1).sum()), float(pa[k]), float(ua[k]), float(f1w[k]), float(ra[k]), float(ca_[k])] for k in range(NC)]
        print(' ', a_, gs.best_params_, 'CV', round(gs.best_score_, 3), 'OA', round((pv == yv).mean(), 3), 'OAw', round(oa, 3), 'K', round(ka, 3), 'F1', fa.round(2), 'aires %', (np.bincount(out, minlength=7)[1:]/len(I)*100).round(2), int(time.time()-T0), 's', flush=True)
        if a_ == 'Random_Forest': imp += [[d, n, float(v)] for n, v in sorted(zip(names, best.feature_importances_), key=lambda t: -t[1])]
for f, t in (('15_Accuracy_Comparison.csv', comp), ('15_Accuracy_Per_Class.csv', pcl), ('10_Random_Forest_Importance.csv', imp), ('08_Class_Separability_JM.csv', sep), ('08_Spectral_Signatures.csv', sig)): table(f, t)
json.dump({'classes': N, 'rows': 'reference', 'columns': 'classified', 'matrices': cms}, open(j('11_Accuracy_Assessment', '15_Confusion_Matrices.json'), 'w'), indent=1); print('OK', flush=True)
