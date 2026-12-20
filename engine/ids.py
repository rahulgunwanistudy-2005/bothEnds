"""Resolve mistyped EPA facility IDs. Returns None (abstains) when the best match is a tie or too far away."""
import re
VALID = re.compile(r"^[A-Z]{2}[A-Z0-9]\d{9}$")
def osa(a, b):
    d = [[max(i, j) if min(i, j) == 0 else 0 for j in range(len(b)+1)] for i in range(len(a)+1)]
    for i in range(1, len(a)+1):
        for j in range(1, len(b)+1):
            d[i][j] = min(d[i-1][j]+1, d[i][j-1]+1, d[i-1][j-1]+(a[i-1] != b[j-1]))
            if i > 1 and j > 1 and a[i-1] == b[j-2] and a[i-2] == b[j-1]: d[i][j] = min(d[i][j], d[i-2][j-2]+1)
    return d[-1][-1]
def resolve(bad, known, max_dist=3):
    best, hits = max_dist+1, []
    for k in known:
        if k == bad: continue
        x = osa(bad, k)
        if x < best: best, hits = x, [k]
        elif x == best: hits.append(k)
    return (hits[0], best) if best <= max_dist and len(hits) == 1 else (None, best)
