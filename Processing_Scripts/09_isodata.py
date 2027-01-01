# -*- coding: utf-8 -*-
"""Etape 9 : ISODATA (Ball et Hall, 1965) avec division, fusion et suppression de groupes (venv_ankadivory)."""
import os, json, sys
import numpy as np, pandas as pd, rasterio
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = ['BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2']
def dist2(x, c): return np.maximum((x*x).sum(1)[:, None] + (c*c).sum(1) - 2*x @ c.T, 0)
def assign(x, c): return np.concatenate([dist2(q, c).argmin(1) for q in np.array_split(x, max(1, len(x)//200000))])
def isodata(x, k, min_frac=.005, split_std=1., merge_dist=.9, max_merge=2, iters=40, seed=0):
    """k : nombre vise. Coupe si l'ecart-type maximal depasse split_std ; fusionne si deux centres sont a moins de merge_dist."""
    rng = np.random.default_rng(seed); c = x[rng.choice(len(x), k, replace=False)]; nmin = int(min_frac*len(x)); log = {'split': 0, 'merge': 0, 'removed': 0}
    for it in range(iters):
        l = assign(x, c); n = np.bincount(l, minlength=len(c)); keep = n >= nmin; log['removed'] += int((~keep).sum())
        if not keep.all(): c = c[keep]; l = assign(x, c); n = np.bincount(l, minlength=len(c))
        old = c; c = np.stack([x[l == i].mean(0) for i in range(len(c))]); sd = np.stack([x[l == i].std(0) for i in range(len(c))])
        md = np.array([np.sqrt(((x[l == i]-c[i])**2).sum(1)).mean() for i in range(len(c))]); overall = (md*n).sum()/n.sum(); changed = False
        if it < iters-10:                                   # les 10 derniers tours stabilisent les centres
            if len(c) <= k/2 or (it % 2 == 0 and len(c) < 2*k):
                new = []
                for i in range(len(c)):
                    j = sd[i].argmax()
                    if sd[i, j] > split_std and ((md[i] > overall and n[i] > 2*(nmin+1)) or len(c) <= k/2):
                        s = np.zeros(x.shape[1]); s[j] = .5*sd[i, j]; new += [c[i]+s, c[i]-s]; log['split'] += 1; changed = True
                    else: new.append(c[i])
                c = np.array(new)
            else:
                d = np.sqrt(dist2(c, c)); p = sorted((d[i, j], i, j) for i in range(len(c)) for j in range(i) if d[i, j] < merge_dist)
                used, new = set(), []
                for _, i, j in p:
                    if len(new) == max_merge: break
                    if i in used or j in used: continue
                    used |= {i, j}; new.append((n[i]*c[i]+n[j]*c[j])/(n[i]+n[j])); log['merge'] += 1; changed = True
                if new: c = np.vstack([[c[i] for i in range(len(c)) if i not in used] + new])
        if not changed and it > iters-10 and len(c) == len(old) and np.abs(c-old).max() < 1e-3: break
    return c, assign(x, c), log
if __name__ == '__main__':
    # test : 5 groupes fictifs connus, avec 3 puis 9 groupes demandes au depart
    r = np.random.default_rng(1); cen = np.array([[0, 0], [4, 0], [0, 4], [4, 4], [8, 2]]); X = np.vstack([r.normal(m, .4, (4000, 2)) for m in cen]); T = np.repeat(np.arange(5), 4000); test = {}
    for k0 in (3, 9):
        c, l, g = isodata(X, k0, split_std=.7, merge_dist=1.5); test[k0] = {'found': len(c), 'ARI': round(adjusted_rand_score(T, l), 4), **g}
    print('TEST', test); assert all(t['found'] == 5 and t['ARI'] > .99 for t in test.values())
    rows, P = [], {'synthetic_test': test, 'min_fraction': .005, 'split_std': 1., 'merge_distance': .9, 'random_starts': 5, 'max_merges': 2, 'iterations': 40, 'fit_sample': 100000, 'runs': {}}
    for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
        with rasterio.open(os.path.join(PRJ, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as s: a = s.read(); prof = s.profile
        ok = a[0] != -9999; x = a[:, ok].T.astype('float64'); mu, sd = x.mean(0), x.std(0); z = (x-mu)/sd; rng = np.random.default_rng(7); f = z[rng.choice(len(z), 100000, replace=False)]; e = f[:15000]
        for k in (8, 12, 16, 20):
            # 5 departs aleatoires ; on garde l'essai qui s'accorde le mieux avec les autres (ARI moyen)
            R = [isodata(f, k, seed=i) for i in range(5)]; L = [assign(e, q[0]) for q in R]
            A = np.array([np.mean([adjusted_rand_score(L[i], L[j]) for j in range(5) if j != i]) for i in range(5)]); c, l, g = R[A.argmax()]; o = np.argsort((c*sd+mu)[:, 3]); c = c[o]; le = assign(e, c)
            rows.append({'Date': d, 'Target': k, 'Clusters': len(c), **g, 'Calinski_Harabasz': calinski_harabasz_score(e, le), 'Davies_Bouldin': davies_bouldin_score(e, le), 'Stability_ARI': A.max(), 'Within_Variance_pct': float(100*dist2(f, c).min(1).mean()/f.var(0).sum())})
            im = np.zeros(ok.shape, 'uint8'); im[ok] = assign(z, c)+1
            with rasterio.open(os.path.join(PRJ, '10_Classifications', 'ISODATA', f'09_Landsat_{d}_ISODATA_target{k}.tif'), 'w', **{**prof, 'count': 1, 'dtype': 'uint8', 'nodata': 0, 'predictor': 1}) as w: w.write(im, 1); w.update_tags(DATE=d, METHOD='ISODATA', TARGET=k)
            P['runs'][f'{d}_target{k}'] = {'centres_reflectance': (c*sd+mu).round(5).tolist()}; print(rows[-1], flush=True)
    pd.DataFrame(rows).round(4).to_csv(os.path.join(PRJ, '20_Statistics', '09_ISODATA_Runs.csv'), sep=';', index=False); json.dump(P, open(os.path.join(PRJ, '24_Processing_Parameters', '09_isodata.json'), 'w'), indent=1)
