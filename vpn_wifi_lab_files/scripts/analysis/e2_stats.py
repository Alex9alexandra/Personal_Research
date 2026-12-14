#!/usr/bin/env python3
"""E2 statistics: Welch / Mann-Whitney, Holm correction, effect sizes.
python scripts/analysis/e2_stats.py results/e2/DIR1 [DIR2 ...]
"""
import os, sys
import numpy as np
import pandas as pd
from scipy import stats

dirs = sys.argv[1:]
df = pd.concat([pd.read_csv(os.path.join(d, "e2_raw.csv"), sep=None, engine="python")
                for d in dirs])
df.columns = [c.strip() for c in df.columns]
df = df.drop_duplicates(subset=["config", "profile", "metric", "rep"], keep="last")

print("n per cell (config x profile, tcp_down_mbps):")
print(df[df.metric == "tcp_down_mbps"].groupby(["profile", "config"]).size().to_string(), "\n")


def holm(p):
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(np.argsort(p)):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def compare(a, b):
    if np.ptp(np.concatenate([a, b])) == 0:
        return "identical", 1.0, 0.0
    normal = all(len(x) >= 3 and np.ptp(x) > 0 and stats.shapiro(x)[1] > 0.05 for x in (a, b))
    if normal:
        p = stats.ttest_ind(a, b, equal_var=False)[1]
        d = (a.mean() - b.mean()) / np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
        return "Welch (Cohen d)", p, d
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return "Mann-Whitney (Cliff delta)", p, 2 * u / (len(a) * len(b)) - 1


PAIRS = [("B", "W"), ("B", "O"), ("B", "I"), ("W", "O"), ("W", "I"), ("O", "I")]
rows = []
for (profile, metric), g in df.groupby(["profile", "metric"]):
    cells = {c: x["value"].to_numpy(float) for c, x in g.groupby("config")}
    fam = []
    for a, b in PAIRS:
        if a in cells and b in cells:
            test, p, eff = compare(cells[a], cells[b])
            fam.append([profile, metric, a, b, cells[a].mean(), cells[b].mean(), test, p, eff])
    if fam:
        adj = holm(np.array([r[7] for r in fam]))
        for r, pa in zip(fam, adj):
            rows.append(r + [pa, pa < 0.05])

out = pd.DataFrame(rows, columns=["profile", "metric", "A", "B", "mean_A", "mean_B",
                                  "test", "p_raw", "effect", "p_holm", "significant"])
out_path = os.path.join(os.path.dirname(os.path.abspath(dirs[0])), "e2_stats.csv")
out.round(4).to_csv(out_path, index=False)
print(out.round(4).to_string(index=False))
print("\nSaved", out_path, "(effect = mean_A - mean_B direction; Holm within each profile x metric)")