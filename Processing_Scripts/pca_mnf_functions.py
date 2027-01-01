# -*- coding: utf-8 -*-
"""Fonctions PCA et MNF reprises de 03_04_pca_mnf.py."""
import numpy as np
from scipy.linalg import eigh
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
