import os
import sys

_CACHE = {}
# For a domain mask d (bits of values 1..8): _SUCC[d] = values > min(d),
# _PRED[d] = values < max(d). Arc revision for a < b in one table lookup.
_SUCC = [0] * 256
_PRED = [0] * 256
for _d in range(1, 256):
    _lo = (_d & -_d).bit_length()
    _hi = _d.bit_length()
    _SUCC[_d] = 0xFF & ~((1 << _lo) - 1)
    _PRED[_d] = (1 << (_hi - 1)) - 1


def _structs(n):
    s = _CACHE.get(n)
    if s is None:
        full = (1 << n) - 1
        peers = []
        cell_units = []
        for r in range(n):
            for c in range(n):
                p = tuple([r * n + cc for cc in range(n) if cc != c] +
                          [rr * n + c for rr in range(n) if rr != r])
                peers.append(p)
                cell_units.append((r, n + c))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        s = (full, peers, units, cell_units)
        _CACHE[n] = s
    return s


def solve_one(n, grid, ineq):
    m = n * n
    full, peers, units, cell_units = _structs(n)
    dom = [full] * m
    queue = []
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)
            queue.append(i)
    # adj[a] holds (b, True) for a < b and (a, False) on b's list.
    adj = [[] for _ in range(m)]
    seen = bytearray(m)
    for i in queue:
        seen[i] = 1
    for a, b in ineq:
        adj[a].append((b, True))
        adj[b].append((a, False))
        if not seen[a]:
            seen[a] = 1
            queue.append(a)
        if not seen[b]:
            seen[b] = 1
            queue.append(b)

    def propagate(dom, queue, dirty):
        # dirty: bytearray(2n) of units needing a hidden-single sweep.
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1
        succ_t = _SUCC
        pred_t = _PRED
        while True:
            while queue:
                i = queue.pop()
                inq[i] = 0
                d = dom[i]
                if d == 0:
                    return None
                if d & (d - 1) == 0:
                    nd = ~d
                    for p in peers[i]:
                        dp = dom[p]
                        if dp & d:
                            dp &= nd
                            if dp == 0:
                                return None
                            dom[p] = dp
                            ru, cu = cell_units[p]
                            dirty[ru] = 1
                            dirty[cu] = 1
                            if not inq[p]:
                                inq[p] = 1
                                queue.append(p)
                for j, is_succ in adj[i]:
                    dj = dom[j]
                    nj = dj & (succ_t[d] if is_succ else pred_t[d])
                    if nj != dj:
                        if nj == 0:
                            return None
                        dom[j] = nj
                        ru, cu = cell_units[j]
                        dirty[ru] = 1
                        dirty[cu] = 1
                        if not inq[j]:
                            inq[j] = 1
                            queue.append(j)
            # Hidden singles, only in units where a domain shrank.
            for u in range(2 * n):
                if not dirty[u]:
                    continue
                dirty[u] = 0
                unit = units[u]
                once = 0
                twice = 0
                for i in unit:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                if once != full:
                    return None
                hs = once & ~twice
                while hs:
                    bit = hs & -hs
                    hs ^= bit
                    for i in unit:
                        if dom[i] & bit:
                            if dom[i] != bit:
                                dom[i] = bit
                                ru, cu = cell_units[i]
                                dirty[ru] = 1
                                dirty[cu] = 1
                                if not inq[i]:
                                    inq[i] = 1
                                    queue.append(i)
                            break
            if not queue:
                return dom

    def search(dom, queue, dirty):
        dom = propagate(dom, queue, dirty)
        if dom is None:
            return None
        best = -1
        best_cnt = n + 1
        for i in range(m):
            c = dom[i].bit_count()
            if 1 < c < best_cnt:
                best_cnt = c
                best = i
                if c == 2:
                    break
        if best < 0:
            return dom
        d = dom[best]
        ru, cu = cell_units[best]
        while d:
            bit = d & -d
            d ^= bit
            nd = dom[:]
            nd[best] = bit
            dirty = bytearray(2 * n)
            dirty[ru] = 1
            dirty[cu] = 1
            r = search(nd, [best], dirty)
            if r is not None:
                return r
        return None

    sol = search(dom, queue, bytearray(b"\x01") * (2 * n))
    return [d.bit_length() for d in sol]


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    p = 1
    out = []
    for _ in range(nums[0]):
        n = nums[p]
        k = nums[p + 1]
        p += 2
        m = n * n
        grid = nums[p:p + m]
        p += m
        ineq = []
        for _ in range(k):
            ineq.append((nums[p] * n + nums[p + 1],
                         nums[p + 2] * n + nums[p + 3]))
            p += 4
        sol = solve_one(n, grid, ineq)
        for r in range(n):
            out.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    return ("\n".join(out) + "\n").encode()


def main():
    names = []
    if os.path.isdir("/input"):
        names = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    if names:
        os.makedirs("/output", exist_ok=True)
        for name in names:
            with open(os.path.join("/input", name), "rb") as f:
                data = f.read()
            with open(os.path.join("/output", name[:-3] + ".out"), "wb") as f:
                f.write(solve(data))
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
