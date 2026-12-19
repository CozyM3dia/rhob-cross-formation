"""Models for cross-formation RHOB reconstruction. Fit only on the training frame passed in."""
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge

from rhob_lib import FEATS, TARGET

torch.set_num_threads(1)


class Scaler:
    def __init__(self, X):
        self.med = np.median(X, axis=0)
        iqr = np.subtract(*np.percentile(X, [75, 25], axis=0))
        self.scale = np.where(iqr > 0, iqr, 1.0)

    def __call__(self, X):
        return (X - self.med) / self.scale


def prior_line_fixed(nphi, rho_m=2.65, rho_f=1.00):
    return rho_m - np.clip(nphi, 0.0, 0.45) * (rho_m - rho_f)


class CalibratedLine:
    """rho ~ a + b*NPHI + c*NPHI*GR/100, fit by OLS on training rows only."""

    def __init__(self, tr):
        self.lr = LinearRegression().fit(self._f(tr), tr[TARGET])

    @staticmethod
    def _f(d):
        n = np.clip(d.NPHI.to_numpy(), 0.0, 0.45)
        return np.column_stack([n, n * d.GR.to_numpy() / 100.0])

    def __call__(self, d):
        return self.lr.predict(self._f(d))


def fit_mlp(tr, line_tr, lam, seed, epochs=40, batch=1024):
    """MLP 3-64-64-1. Loss = MSE(y) + lam*MSE(pred - line). lam=0 is the plain MLP."""
    X = tr[FEATS].to_numpy(float)
    y = tr[TARGET].to_numpy(float)
    sc = Scaler(X)
    mu, sd = y.mean(), y.std()
    Xt = torch.tensor(sc(X), dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.float32)
    lt = torch.tensor(line_tr if line_tr is not None else np.zeros_like(y), dtype=torch.float32)
    g = torch.Generator().manual_seed(seed)
    torch.manual_seed(seed)
    net = torch.nn.Sequential(torch.nn.Linear(3, 64), torch.nn.SiLU(), torch.nn.Linear(64, 64), torch.nn.SiLU(), torch.nn.Linear(64, 1))
    opt = torch.optim.Adam(net.parameters(), lr=2e-3, weight_decay=1e-4)
    n = len(y)
    for _ in range(epochs):
        perm = torch.randperm(n, generator=g)
        for i in range(0, n, batch):
            idx = perm[i:i + batch]
            pred = mu + sd * net(Xt[idx]).squeeze(1)
            loss = torch.mean((pred - yt[idx]) ** 2)
            if lam > 0:
                loss = loss + lam * torch.mean((pred - lt[idx]) ** 2)
            opt.zero_grad()
            loss.backward()
            opt.step()

    def predict(d):
        with torch.no_grad():
            z = torch.tensor(sc(d[FEATS].to_numpy(float)), dtype=torch.float32)
            return (mu + sd * net(z).squeeze(1)).numpy()

    return predict


def fit_gardner(tr):
    v = 1e6 / tr.DTC.to_numpy(float)
    b, loga = np.polyfit(np.log(v), np.log(tr[TARGET].to_numpy(float)), 1)
    return lambda d: np.exp(loga) * (1e6 / d.DTC.to_numpy(float)) ** b


def fit_classical(tr, kind, seed=0):
    X, y = tr[FEATS].to_numpy(float), tr[TARGET].to_numpy(float)
    if kind == "median":
        m = float(np.median(y))
        return lambda d: np.full(len(d), m)
    if kind == "gardner":
        return fit_gardner(tr)
    if kind == "ridge":
        sc = Scaler(X)
        r = Ridge(alpha=1.0).fit(sc(X), y)
        return lambda d: r.predict(sc(d[FEATS].to_numpy(float)))
    if kind == "hgb":
        m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(X, y)
        return lambda d: m.predict(d[FEATS].to_numpy(float))
    if kind == "rf":
        m = RandomForestRegressor(200, min_samples_leaf=5, max_features=0.8, n_jobs=1, random_state=seed).fit(X, y)
        return lambda d: m.predict(d[FEATS].to_numpy(float))
    raise ValueError(kind)
