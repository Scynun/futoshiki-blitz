# Futoshiki solver: bitmask domains, queue propagation (singleton peer
# elimination + inequality arc trimming), hidden singles tracked
# incrementally per unit/value in cx (count*8 + xor of cell positions,
# so a count dropping to 1 names the sole cell in O(1)), MRV search.
import os
import sys

_CACHE = {}
_SUCC = [0] * 256
_PRED = [0] * 256
for _d in range(1, 256):
    _lo = (_d & -_d).bit_length()
    _hi = _d.bit_length()
    _SUCC[_d] = 0xFF & ~((1 << _lo) - 1)
    _PRED[_d] = (1 << (_hi - 1)) - 1
_BITIDX = [0] * 256
for _v in range(8):
    _BITIDX[1 << _v] = _v
_HIBIT = [1 << (_d.bit_length() - 1) if _d else 0 for _d in range(256)]


def _structs(n):
    s = _CACHE.get(n)
    if s is None:
        full = (1 << n) - 1
        peers = []
        row_of = []
        col_of = []
        rbase = []
        cbase = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple([r * n + cc for cc in range(n) if cc != c] +
                                   [rr * n + c for rr in range(n) if rr != r]))
                row_of.append(r)
                col_of.append(c)
                rbase.append(r * n)
                cbase.append((n + c) * n)
        s = (full, peers, row_of, col_of, rbase, cbase)
        _CACHE[n] = s
    return s


def solve_one(n, nums, gp, kp, k):
    m = n * n
    full, peers, row_of, col_of, rbase, cbase = _structs(n)
    dom = [full] * m
    # cx[unit*n+vi] = count*8 + xor of positions of cells in unit containing value vi+1
    xor_all = 0
    for i in range(n):
        xor_all ^= i
    cx = [n * 8 + xor_all] * (2 * n * n)
    queue = []
    inq = bytearray(m)
    for i in range(m):
        v = nums[gp + i]
        if v:
            bit = 1 << (v - 1)
            dom[i] = bit
            queue.append(i)
            inq[i] = 1
            lost = full & ~bit
            rb = rbase[i]
            cb = cbase[i]
            r = row_of[i]
            c = col_of[i]
            while lost:
                b = lost & -lost
                lost ^= b
                vi = _BITIDX[b]
                cx[rb + vi] = (cx[rb + vi] - 8) ^ c
                cx[cb + vi] = (cx[cb + vi] - 8) ^ r
    adj = [[] for _ in range(m)]
    for t in range(k):
        a = nums[kp + 4 * t] * n + nums[kp + 4 * t + 1]
        b = nums[kp + 4 * t + 2] * n + nums[kp + 4 * t + 3]
        adj[a].append(b)
        adj[b].append(a + m)
        if not inq[a]:
            inq[a] = 1
            queue.append(a)
        if not inq[b]:
            inq[b] = 1
            queue.append(b)

    def propagate(dom, cx, queue, inq, hs, init_cell=-1, init_bit=0):
        succ_t = _SUCC
        pred_t = _PRED
        peers_l = peers
        adj_l = adj
        rbase_l = rbase
        cbase_l = cbase
        row_l = row_of
        col_l = col_of
        bitidx = _BITIDX
        hibit = _HIBIT
        if init_cell >= 0:
            p = init_cell
            old = dom[p]
            if old != init_bit:
                dom[p] = init_bit
                lost = old & ~init_bit
                rb = rbase_l[p]
                cb = cbase_l[p]
                r = row_l[p]
                c = col_l[p]
                while lost:
                    b = lost & -lost
                    lost ^= b
                    vi = bitidx[b]
                    idx = rb + vi
                    val = (cx[idx] - 8) ^ c
                    cx[idx] = val
                    if val < 16:
                        if val < 8:
                            return None
                        s2 = r * n + (val & 7)
                        if dom[s2] != b:
                            hs.append((s2 << 3) | vi)
                    idx = cb + vi
                    val = (cx[idx] - 8) ^ r
                    cx[idx] = val
                    if val < 16:
                        if val < 8:
                            return None
                        s2 = (val & 7) * n + c
                        if dom[s2] != b:
                            hs.append((s2 << 3) | vi)
                if not inq[p]:
                    inq[p] = 1
                    queue.append(p)
        while queue or hs:
            while hs:
                code = hs.pop()
                s = code >> 3
                b = 1 << (code & 7)
                old = dom[s]
                if old != b:
                    if b == 0:
                        return None
                    dom[s] = b
                    lost = old & ~b
                    edge_lost = lost & ((old & -old) | hibit[old])
                    rb = rbase_l[s]
                    cb = cbase_l[s]
                    r = row_l[s]
                    c = col_l[s]
                    while lost:
                        b = lost & -lost
                        lost ^= b
                        vi = bitidx[b]
                        idx = rb + vi
                        val = (cx[idx] - 8) ^ c
                        cx[idx] = val
                        if val < 16:
                            if val < 8:
                                return None
                            s2 = r * n + (val & 7)
                            if dom[s2] != b:
                                hs.append((s2 << 3) | vi)
                        idx = cb + vi
                        val = (cx[idx] - 8) ^ r
                        cx[idx] = val
                        if val < 16:
                            if val < 8:
                                return None
                            s2 = (val & 7) * n + c
                            if dom[s2] != b:
                                hs.append((s2 << 3) | vi)
                    if not inq[s]:
                        inq[s] = 1
                        queue.append(s)
            if not queue:
                break
            i = queue.pop()
            inq[i] = 0
            d = dom[i]
            if d == 0:
                return None
            if d & (d - 1) == 0:
                nd = ~d
                vi = bitidx[d]
                for p in peers_l[i]:
                    dp = dom[p]
                    if dp & d:
                        new = dp & nd
                        if new == 0:
                            return None
                        dom[p] = new
                        r = row_l[p]
                        c = col_l[p]
                        idx = rbase_l[p] + vi
                        val = (cx[idx] - 8) ^ c
                        cx[idx] = val
                        if val < 16:
                            if val < 8:
                                return None
                            s2 = r * n + (val & 7)
                            if dom[s2] != d:
                                hs.append((s2 << 3) | vi)
                        idx = cbase_l[p] + vi
                        val = (cx[idx] - 8) ^ r
                        cx[idx] = val
                        if val < 16:
                            if val < 8:
                                return None
                            s2 = (val & 7) * n + c
                            if dom[s2] != d:
                                hs.append((s2 << 3) | vi)
                        if not inq[p] and (new & (new - 1) == 0
                                           or d == (dp & -dp)
                                           or d == hibit[dp]):
                            inq[p] = 1
                            queue.append(p)
            sm = succ_t[d]
            pm = pred_t[d]
            for e in adj_l[i]:
                if e < m:
                    dj = dom[e]
                    nj = dj & sm
                    if nj != dj:
                        if nj == 0:
                            return None
                        dom[e] = nj
                        lost = dj & ~nj
                        edge_lost = lost & ((dj & -dj) | hibit[dj])
                        rb = rbase_l[e]
                        cb = cbase_l[e]
                        r = row_l[e]
                        c = col_l[e]
                        while lost:
                            b = lost & -lost
                            lost ^= b
                            vi = bitidx[b]
                            idx = rb + vi
                            val = (cx[idx] - 8) ^ c
                            cx[idx] = val
                            if val < 16:
                                if val < 8:
                                    return None
                                s2 = r * n + (val & 7)
                                if dom[s2] != b:
                                    hs.append((s2 << 3) | vi)
                            idx = cb + vi
                            val = (cx[idx] - 8) ^ r
                            cx[idx] = val
                            if val < 16:
                                if val < 8:
                                    return None
                                s2 = (val & 7) * n + c
                                if dom[s2] != b:
                                    hs.append((s2 << 3) | vi)
                        if not inq[e] and (nj & (nj - 1) == 0 or edge_lost):
                            inq[e] = 1
                            queue.append(e)
                else:
                    j = e - m
                    dj = dom[j]
                    nj = dj & pm
                    if nj != dj:
                        if nj == 0:
                            return None
                        dom[j] = nj
                        lost = dj & ~nj
                        edge_lost = lost & ((dj & -dj) | hibit[dj])
                        rb = rbase_l[j]
                        cb = cbase_l[j]
                        r = row_l[j]
                        c = col_l[j]
                        while lost:
                            b = lost & -lost
                            lost ^= b
                            vi = bitidx[b]
                            idx = rb + vi
                            val = (cx[idx] - 8) ^ c
                            cx[idx] = val
                            if val < 16:
                                if val < 8:
                                    return None
                                s2 = r * n + (val & 7)
                                if dom[s2] != b:
                                    hs.append((s2 << 3) | vi)
                            idx = cb + vi
                            val = (cx[idx] - 8) ^ r
                            cx[idx] = val
                            if val < 16:
                                if val < 8:
                                    return None
                                s2 = (val & 7) * n + c
                                if dom[s2] != b:
                                    hs.append((s2 << 3) | vi)
                        if not inq[j] and (nj & (nj - 1) == 0 or edge_lost):
                            inq[j] = 1
                            queue.append(j)
        return dom

    def search(dom, cx, queue, inq, hs, init_cell=-1, init_bit=0):
        dom = propagate(dom, cx, queue, inq, hs, init_cell, init_bit)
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
        while d:
            bit = d & -d
            d ^= bit
            r = search(dom.copy(), cx.copy(), queue, inq, hs, best, bit)
            if r is None:
                for qi in queue:
                    inq[qi] = 0
                queue.clear()
                hs.clear()
            if r is not None:
                return r
        return None

    sol = search(dom, cx, queue, inq, [])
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
        sol = solve_one(n, nums, p, p + m, k)
        p += m + 4 * k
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
