"""Shortest path along mesh edges without scipy (Blender's Python has none)."""
import heapq


def shortest(n, edges, cost, src, dst):
    adj = {}
    for (a, b), c in zip(edges, cost): adj.setdefault(a, []).append((b, c)); adj.setdefault(b, []).append((a, c))
    dst = set(dst); best = {s: 0.0 for s in src}; prev = {}; heap = [(0.0, s) for s in src]; heapq.heapify(heap)
    while heap:
        d, a = heapq.heappop(heap)
        if d > best.get(a, 1e30): continue
        if a in dst:
            p = [a]
            while p[-1] in prev: p.append(prev[p[-1]])
            return p[::-1]
        for b, c in adj.get(a, ()):
            if d + c < best.get(b, 1e30): best[b] = d + c; prev[b] = a; heapq.heappush(heap, (d + c, b))
    raise ValueError("no way between the two ends")
