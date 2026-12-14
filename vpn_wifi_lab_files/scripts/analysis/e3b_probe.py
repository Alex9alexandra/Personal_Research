#!/usr/bin/env python3
"""E3b: interruption after the address change = longest gap between probe replies - 0.2 s."""
import glob, os, re, sys
d = sys.argv[1]
print("cfg,interruption_s,lost_probes,recovered")
for f in sorted(glob.glob(os.path.join(d, "probe_*.txt"))):
    cfg = os.path.basename(f)[6:-4]
    ev = float(open(os.path.join(d, f"event_{cfg}.txt")).read().strip())
    rep = {}
    for line in open(f):
        m = re.match(r"\[(\d+\.\d+)\].*icmp_seq=(\d+).*time=", line)
        if m:
            rep[int(m.group(2))] = float(m.group(1))
    items = sorted((t, s) for s, t in rep.items() if t >= ev - 1)
    if len(items) < 2:
        print(f"{cfg},NA,NA,no"); continue
    ts = [t for t, _ in items]; seqs = [s for _, s in items]
    gap = max(b - a for a, b in zip(ts, ts[1:])) - 0.2
    lost = (max(seqs) - min(seqs) + 1) - len(seqs)
    print(f"{cfg},{max(gap, 0):.1f},{lost},{'yes' if ts[-1] - ev > 30 else 'no'}")