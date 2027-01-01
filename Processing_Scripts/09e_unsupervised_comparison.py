# -*- coding: utf-8 -*-
"""Etape 9e : K-means, ISODATA et SOM compares a armes egales (6 bandes centrees reduites, meme nombre de groupes),
groupes interpretes avec les points d'apprentissage, recodes dans les 6 classes, puis verifies sur les points de test. Aucun fichier existant modifie."""
import os, json, numpy as np, pandas as pd, geopandas as gpd, rasterio
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); j = lambda *a: os.path.join(P, *a); G = j('09_Training_Samples', 'Samples.gpkg'); X0, Y1 = 709245, 7961635
N = ['Water', 'Rice Paddies', 'Other Croplands', 'Natural Vegetation', 'Bare Soil', 'Built-up Areas']; C6 = range(1, 7); D8 = json.load(open(j('24_Processing_Parameters', '08_sampling_design.json')))['dates']
near = lambda x, W: np.concatenate([(-2*q@W.T+(W**2).sum(1)).argmin(1) for q in np.array_split(x, max(1, len(x)//100000))])
def som(U, h, w, ep=40):
    r = np.random.default_rng(0); W = U[r.choice(len(U), h*w, replace=False)].copy(); g = np.indices((h, w)).reshape(2, -1).T
    for e in range(ep):
        s = max(h, w)/2*(0.3/(max(h, w)/2))**(e/(ep-1)); b = near(U, W); n = np.bincount(b, minlength=h*w); S = np.stack([np.bincount(b, U[:, k], h*w) for k in range(U.shape[1])], 1); H = np.exp(-((g[:, None]-g[None])**2).sum(2)/(2*s*s)); W = (H@S)/np.maximum(H@n, 1e-9)[:, None]
    return W
def met(y, p, w):
    M = np.zeros((6, 6)); np.add.at(M, (y-1, p-1), w); t = M.sum(); r, c, d = M.sum(1), M.sum(0), np.diag(M); e = (r*c).sum()/t**2; return M, d.sum()/t, (d.sum()/t-e)/(1-e), 2*d/np.maximum(r+c, 1e-12)
rows, clus, conf, scan = [], [], {}, []
for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
    y = d[:4]
    with rasterio.open(j('04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as s: a = s.read().astype('float64'); prof = {**s.profile, 'count': 1, 'dtype': 'uint8', 'nodata': 0, 'predictor': 1}
    ok = a[0] != -9999; mlp = rasterio.open(j('10_Classifications', 'MLP', f'10_Landsat_{d}_MLP.tif')).read(1) > 0; x = a[:, ok].T; mu, sd = x.mean(0), x.std(0); z = (x-mu)/sd; f = z[np.random.default_rng(7).choice(len(z), 100000, replace=False)]
    iso = rasterio.open(j('10_Classifications', 'ISODATA', f'09_Landsat_{d}_ISODATA_target8.tif')).read(1); K = int(iso.max())
    def pts(l, use=None):
        g = gpd.read_file(G, layer=l); g = g[g.Class_ID.notna()]; g = g[g.Use == use] if use else g; r = ((Y1-g.geometry.y)/30).astype(int).values; c = ((g.geometry.x-X0)/30).astype(int).values; k = mlp[r, c] & ok[r, c]; return g[k], r[k], c[k], g.Class_ID.astype(int).values[k]
    extra = ('Water',)+(() if y == '2026' else ('Built', 'Bare')); T = [pts(f'Training_{t}_{y}', 'Training') for t in ('Points',)+extra]; S = [pts(f'Training_{t}_{y}', 'Supplementary test (targeted)') for t in extra]
    rt, ct, yt = (np.concatenate([t[i] for t in T]) for i in (1, 2, 3)); rs, cs, ys = (np.concatenate([t[i] for t in S]) for i in (1, 2, 3)); gv, rv, cv, yv = pts(f'Validation_Points_{y}'); st = gv.Stratum.values; Ws = {int(k): v for k, v in D8[y]['stratum_area_share'].items()}; w = np.array([Ws[s]/(st == s).sum() for s in st])
    for k in (6, 8, 10, 12, 14, 16, 20):
        q = KMeans(k, n_init=5, random_state=0).fit(f); scan.append([d, k, q.inertia_/len(f), silhouette_score(f[:8000], q.labels_[:8000]), davies_bouldin_score(f[:20000], q.labels_[:20000])])
    im = {'ISODATA': iso}; ari = {'ISODATA': pd.read_csv(j('20_Statistics', '09_ISODATA_Runs.csv'), sep=';').query('Date==@d and Target==8').Stability_ARI.iloc[0]}
    R = [KMeans(K, n_init=1, random_state=i).fit(f) for i in range(5)]; ari['KMeans'] = np.mean([adjusted_rand_score(R[a_].labels_, R[b].labels_) for a_ in range(5) for b in range(a_)]); ari['SOM'] = np.nan
    km = KMeans(K, n_init=20, random_state=0).fit(f).cluster_centers_; h = 3; wd = 4
    for n, W in (('KMeans', km), ('SOM', som(f, h, wd))): o = np.zeros(ok.shape, 'uint8'); W = W[np.argsort((W*sd+mu)[:, 3])]; o[ok] = near(z, W)+1; im[n] = o
    for n, o in im.items():
        k = int(o.max()); ct_ = np.zeros((k+1, 7)); np.add.at(ct_, (o[rt, ct], yt), 1); tot = np.maximum(np.bincount(yt, minlength=7), 1); lab = o[ok]; cen = np.stack([z[lab == i].mean(0) if (lab == i).any() else np.full(6, 1e3) for i in range(1, k+1)]); best = None
        for rule, W in (('simple majority', ct_), ('class-balanced majority', ct_/tot)):
            L = np.zeros(k+1, 'uint8'); has = ct_[1:].sum(1) > 0
            for i in range(1, k+1): t = i if has[i-1] else 1+np.where(has)[0][((cen[has]-cen[i-1])**2).sum(1).argmin()]; L[i] = W[t].argmax()
            F = met(yt, L[o[rt, ct]].astype(int), np.ones(len(yt)))[3].mean()        # regle choisie sur l'apprentissage seul
            if best is None or F > best[0]: best = (F, rule, L)
        F, rule, L = best; m6 = L[o]; m6[~ok] = 0; pv, ps = m6[rv, cv].astype(int), m6[rs, cs].astype(int); M, oa, ka, _ = met(yv, pv, w); yy, pp = np.r_[yv, ys], np.r_[pv, ps]; Fa = met(yy, pp, np.ones(len(yy)))[3]
        rows.append([d, n, k, len(set(L[1:])), ', '.join(N[c-1] for c in C6 if c not in set(L[1:])) or 'none', rule, ari[n], davies_bouldin_score(z[::400], lab[::400]), F, (pv == yv).mean(), oa, ka, Fa.mean(), *Fa, len(yv), len(ys)]); print(rows[-1], flush=True)
        c0 = np.zeros((6, 6), int); np.add.at(c0, (yy-1, pp-1), 1); conf[f'{y}_{n}'] = c0.tolist()
        for i in range(1, k+1): clus.append([d, n, i, 100*(lab == i).mean(), *((cen[i-1]*sd+mu).round(4)), *ct_[i, 1:].astype(int), N[L[i]-1], ct_[i, 1:].max()/max(ct_[i, 1:].sum(), 1)])
        fo = {'KMeans': 'KMeans', 'ISODATA': 'ISODATA', 'SOM': 'SOM_Unsupervised'}[n]; os.makedirs(j('10_Classifications', fo), exist_ok=True)
        for tag, r_ in (('clusters', o), ('6classes', m6)):
            if n == 'ISODATA' and tag == 'clusters': continue
            with rasterio.open(j('10_Classifications', fo, f'09e_Landsat_{d}_{n}_{tag}.tif'), 'w', **prof) as q: q.write(r_, 1); q.update_tags(DATE=d, METHOD=n, CONTENT=tag)
sv = lambda f, r, c: pd.DataFrame(r, columns=c).round(4).to_csv(j('20_Statistics', f), sep=';', index=False, encoding='utf-8-sig')
sv('09e_Unsupervised_Comparison.csv', rows, ['Date', 'Method', 'Clusters', 'Classes obtained', 'Classes missing', 'Labelling rule', 'Stability ARI (5 starts)', 'Davies-Bouldin', 'Macro F1 training', 'OA unweighted', 'OA area-weighted', 'Kappa area-weighted', 'Macro F1 all test points', *['F1 '+n for n in N], 'n test', 'n supp.'])
sv('09e_Cluster_Interpretation.csv', clus, ['Date', 'Method', 'Cluster', 'Share of image pct', 'Blue', 'Green', 'Red', 'NIR', 'SWIR1', 'SWIR2', *['Points '+n for n in N], 'Assigned class', 'Purity'])
sv('09e_KMeans_Choice_of_K.csv', scan, ['Date', 'K', 'Inertia per pixel', 'Silhouette', 'Davies-Bouldin']); json.dump({'matrices_all_test_points': conf, 'features': '6 bands standardised', 'K': 'same as retained ISODATA run', 'KMeans': 'scikit-learn, k-means++, 20 starts, 100000 pixels, seed 0', 'SOM': '3 x 4 neurons, batch, 40 epochs', 'labelling': 'training points only; rule chosen on training macro F1'}, open(j('24_Processing_Parameters', '09e_unsupervised.json'), 'w'), indent=1)
