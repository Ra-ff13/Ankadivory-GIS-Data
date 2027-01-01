# -*- coding: utf-8 -*-
"""Etapes 3 et 4 : PCA et MNF multispectrales, une transformation par date (venv_ankadivory).
MNF : bruit estime par differences entre pixels voisins (Green et al., 1988 ; Switzer et Green, 1984)."""
import os, json
import numpy as np, pandas as pd, rasterio
from scipy.linalg import eigh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATES = ['1985-03-08', '2006-05-21', '2026-05-20']; B = ['BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2']; ND = -9999.0
STAT = os.path.join(PRJ, '20_Statistics')

def orient(V):                       # signe fixe : le plus fort coefficient est positif
    return V * np.sign(V[np.abs(V).argmax(0), np.arange(V.shape[1])])
def noise_cov(a, ok):
    """Covariance du bruit : differences entre voisins valides, divisees par racine de 2."""
    S = np.zeros((a.shape[0],)*2); n = 0
    for (s1, s2) in (((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(1, None), slice(None)), (slice(None, -1), slice(None)))):
        g = ok[s1] & ok[s2]; d = (a[(slice(None), *s1)][:, g].astype('float64') - a[(slice(None), *s2)][:, g]) / np.sqrt(2); S += d @ d.T; n += d.shape[1]
    return S / n
def mnf(a, ok):
    """Resout S v = l N v : l = variance totale / variance du bruit (rapport signal sur bruit + 1)."""
    x = a[:, ok].astype('float64'); S = np.cov(x); N = noise_cov(a, ok); w, V = eigh(S, N); i = np.argsort(w)[::-1]
    return w[i], orient(V[:, i]), N, S
def lag1(img, ok):
    g = ok[:, 1:] & ok[:, :-1]; return float(np.corrcoef(img[:, 1:][g], img[:, :-1][g])[0, 1])

# --- Test de l'implementation MNF sur donnees fictives au bruit connu
rng = np.random.default_rng(42); y, x = np.mgrid[0:400, 0:400]
sig = np.stack([np.sin(x/60), np.cos(y/45), np.sin((x+y)/80)]); mix = rng.normal(size=(6, 3)); sd = np.array([.05, .1, .2, .1, .3, .15])
T = np.tensordot(mix, sig, 1); X = T + sd[:, None, None]*rng.normal(size=(6, 400, 400)); full = np.ones((400, 400), bool)
w, V, N, S = mnf(X, full); test = {'noise_std_true': sd.tolist(), 'noise_std_estimated': np.sqrt(np.diag(N)).round(3).tolist(), 'eigenvalues': w.round(3).tolist()}
assert np.allclose(np.sqrt(np.diag(N)), sd, rtol=.05) and (w[:3] > 3).all() and np.allclose(w[3:], 1, atol=.1), test
print('Test MNF reussi', test)

pr, ld, params, cor, ev = [], [], {'mnf_synthetic_test': test, 'pca': 'correlation matrix (standardised bands)', 'mnf_noise': 'pooled horizontal and vertical neighbour differences / sqrt(2)', 'dates': {}}, [], {}
for d in DATES:
    with rasterio.open(os.path.join(PRJ, '04_Preprocessing', f'01_Landsat_{d}_SR_6bands_30m.tif')) as s: a = s.read(); prof = s.profile
    ok = a[0] != ND; x = a[:, ok].astype('float64'); mu, sg = x.mean(1), x.std(1)
    ix = {}
    for k in ('NDVI', 'MNDWI', 'BSI', 'NDBI'):
        with rasterio.open(os.path.join(PRJ, '08_Spectral_Indices', f'05_Landsat_{d}_{k}.tif')) as s: ix[k] = s.read(1)[ok]
    R = np.corrcoef(x); wp, Vp = np.linalg.eigh(R); i = np.argsort(wp)[::-1]; wp, Vp = wp[i], orient(Vp[:, i])
    wc = np.sort(np.linalg.eigvalsh(np.cov(x)))[::-1]
    wm, Vm, N, S = mnf(a, ok)
    # une PCA complete avant la MNF ne change rien : meme valeurs propres
    z = np.full(a.shape, 0., 'float64'); z[:, ok] = Vp.T @ ((x-mu[:, None])/sg[:, None]); wpm = mnf(z, ok)[0]
    assert np.allclose(wpm, wm, rtol=1e-6); assert np.isclose(wp.sum(), 6)
    for meth, folder, step, V, w, src in (('PCA', '06_PCA', '03', Vp, wp, (x-mu[:, None])/sg[:, None]), ('MNF', '07_MNF', '04', Vm, wm, x-mu[:, None])):
        c = V.T @ src; r = np.corrcoef(c); assert np.abs(r-np.eye(6)).max() < 1e-6, 'composantes correlees'
        out = os.path.join(PRJ, folder, f'{step}_Landsat_{d}_{meth}_6components.tif'); im = np.full(a.shape, ND, 'float32'); im[:, ok] = c
        if not os.path.exists(out):
            with rasterio.open(out, 'w', **{**prof, 'dtype': 'float32', 'nodata': ND}) as o:
                o.write(im); o.descriptions = [f'{"PC" if meth == "PCA" else "MNF"}{j+1}' for j in range(6)]; o.update_tags(DATE=d, METHOD=meth)
        ev[meth, d] = w
        for j in range(6):
            nm = f'{"PC" if meth == "PCA" else "MNF"}{j+1}'
            row = {'Method': meth, 'Date': d, 'Component': nm, 'Eigenvalue': w[j]}
            if meth == 'PCA': row.update(Explained_Variance_pct=100*w[j]/w.sum(), Cumulative_pct=100*w[:j+1].sum()/w.sum(), Explained_Variance_Covariance_PCA_pct=100*wc[j]/wc.sum())
            else: row.update(Signal_to_Noise=w[j]-1, Noise_Fraction_pct=100/w[j])
            row['Neighbour_Autocorrelation'] = lag1(im[j], ok); row.update({f'r_{k}': np.corrcoef(c[j], v)[0, 1] for k, v in ix.items()}); pr.append(row)
            # contribution : correlation entre composante et bande d'origine
            ld += [{'Method': meth, 'Date': d, 'Component': nm, 'Band': b, 'Eigenvector': V[q, j], 'Correlation_with_Band': np.corrcoef(c[j], x[q])[0, 1]} for q, b in enumerate(B)]
    params['dates'][d] = {'mean': mu.tolist(), 'std': sg.tolist(), 'noise_std': np.sqrt(np.diag(N)).tolist(), 'pixels': int(ok.sum())}
df = pd.DataFrame(pr); L = pd.DataFrame(ld)
df.round(4).to_csv(os.path.join(STAT, '03_04_PCA_MNF_Components.csv'), sep=';', index=False); L.round(5).to_csv(os.path.join(STAT, '03_04_PCA_MNF_Loadings.csv'), sep=';', index=False)
json.dump(params, open(os.path.join(PRJ, '24_Processing_Parameters', '03_04_pca_mnf.json'), 'w'), indent=2)
col = dict(zip(DATES, ('#2c7fb8', '#fd8d3c', '#b30000')))
for meth, step in (('PCA', '03'), ('MNF', '04')):
    fig, ax = plt.subplots(1, 4, figsize=(15, 4), gridspec_kw={'width_ratios': [1.25, 1, 1, 1.12]}); k = np.arange(1, 7)
    for q, d in enumerate(DATES):
        v = 100*ev[meth, d]/ev[meth, d].sum() if meth == 'PCA' else ev[meth, d]-1; ax[0].plot(k, v, 'o-', color=col[d], label=d, ms=4)
        m = L[(L.Method == meth) & (L.Date == d)].pivot(index='Band', columns='Component', values='Correlation_with_Band').loc[B]
        h = ax[q+1].imshow(m, cmap='RdBu_r', vmin=-1, vmax=1); ax[q+1].set_xticks(range(6), m.columns, fontsize=8); ax[q+1].set_yticks(range(6), B if q == 0 else ['']*6, fontsize=8); ax[q+1].set_title(d, fontsize=11)
        for (r_, c_), t in np.ndenumerate(m.values): ax[q+1].text(c_, r_, f'{t:.2f}', ha='center', va='center', fontsize=7, color='white' if abs(t) > .65 else 'black')
    ax[0].set_yscale('log'); ax[0].set_xticks(k); ax[0].set_xlabel('Component'); ax[0].set_ylabel('Explained variance (%), log scale' if meth == 'PCA' else 'Signal-to-noise ratio, log scale'); ax[0].legend(frameon=False, fontsize=8); ax[0].spines[['top', 'right']].set_visible(False)
    fig.colorbar(h, ax=ax[3], shrink=.8, label='Correlation with band'); fig.suptitle(f'{meth} of Landsat surface reflectance: component importance and spectral contributions'); fig.tight_layout(); fig.savefig(os.path.join(STAT, f'{step}_{meth}_Summary.png'), dpi=200)
print(df.round(3).to_string(index=False))
