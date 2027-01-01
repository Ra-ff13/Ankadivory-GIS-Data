# -*- coding: utf-8 -*-
"""Reglage des seuils ISODATA sur un echantillon : stabilite entre 3 departs aleatoires (ARI) et nombre de groupes."""
import os, importlib.util, itertools
import numpy as np, pandas as pd, rasterio
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score
h = os.path.dirname(os.path.abspath(__file__)); s = importlib.util.spec_from_file_location('iso', os.path.join(h, '09_isodata.py')); I = importlib.util.module_from_spec(s); s.loader.exec_module(I); out = []
for d in ('1985-03-08', '2006-05-21', '2026-05-20'):
    with rasterio.open(os.path.join(I.PRJ, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as r: a = r.read()
    x = a[:, a[0] != -9999].T.astype('float64'); z = (x-x.mean(0))/x.std(0); f = z[np.random.default_rng(7).choice(len(z), 40000, replace=False)]; e = f[:8000]
    for k, ss, md in itertools.product((8, 12, 16, 20), (.7, .85, 1.), (.7, .9)):
        q = [I.isodata(f, k, split_std=ss, merge_dist=md, seed=i) for i in range(3)]; l = [I.assign(e, c[0]) for c in q]
        out.append({'Date': d, 'Target': k, 'Split_Std': ss, 'Merge_Distance': md, 'Clusters': '/'.join(str(len(c[0])) for c in q), 'Splits': np.mean([c[2]['split'] for c in q]), 'Merges': np.mean([c[2]['merge'] for c in q]), 'Removed': np.mean([c[2]['removed'] for c in q]),
                    'Stability_ARI': np.mean([adjusted_rand_score(l[i], l[j]) for i, j in ((0, 1), (0, 2), (1, 2))]), 'Davies_Bouldin': np.mean([davies_bouldin_score(e, m) for m in l]), 'Within_Variance_pct': np.mean([100*I.dist2(f, c[0]).min(1).mean()/6 for c in q])})
t = pd.DataFrame(out).round(3); t.to_csv(os.path.join(I.PRJ, '20_Statistics', '09_ISODATA_Tuning.csv'), sep=';', index=False); print(t.to_string(index=False))
print(t.groupby(['Target', 'Split_Std', 'Merge_Distance'])[['Stability_ARI', 'Davies_Bouldin', 'Within_Variance_pct', 'Splits', 'Merges', 'Removed']].mean().round(3).to_string())
