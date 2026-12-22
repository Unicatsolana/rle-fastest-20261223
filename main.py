import os

TBL = [None] * 256
for _c in range(97, 123):
    TBL[_c] = [bytes([_c]) + str(_i).encode() for _i in range(32)]


def pair(c, n):
    return TBL[c][n] if n < 32 else bytes([c]) + str(n).encode()


def has_double(s):
    # SWAR: high bit of each byte of mask is set where s[i] != s[i-1]
    # (byte 0 counts as a boundary). All high bits set means no repeats.
    n = len(s)
    if n < 2:
        return False
    x = int.from_bytes(s, "little")
    diff = x ^ (x << 8)
    low7 = int.from_bytes(b"\x7f" * n, "little")
    highs = int.from_bytes(b"\x80" * n, "little")
    mask = (((diff & low7) + low7) | diff) & highs
    return mask != highs


def loop_encode(d):
    parts = []
    ap = parts.append
    prev = d[0]
    n = 1
    for c in d[1:]:
        if c == prev:
            n += 1
        else:
            ap(TBL[prev][n] if n < 32 else bytes([prev]) + str(n).encode())
            prev = c
            n = 1
    ap(TBL[prev][n] if n < 32 else bytes([prev]) + str(n).encode())
    return b"".join(parts)


def chunk_encode(d):
    # Two-letter alphabets repeat the same 8-byte chunks; cache each
    # chunk's run structure and merge the pending run across chunks.
    cache = {}
    parts = []
    ap = parts.append
    pend_c = -1
    pend_n = 0
    full = len(d) // 8 * 8
    for q in memoryview(d)[:full].cast("Q"):
        v = cache.get(q)
        if v is None:
            b = q.to_bytes(8, "little")
            runs = []
            pc = b[0]
            pn = 1
            for c in b[1:]:
                if c == pc:
                    pn += 1
                else:
                    runs.append((pc, pn))
                    pc = c
                    pn = 1
            runs.append((pc, pn))
            if len(runs) == 1:
                v = (runs[0][0], runs[0][1], None, runs[0][0], runs[0][1])
            else:
                mid = b"".join(pair(c, n) for c, n in runs[1:-1])
                v = (runs[0][0], runs[0][1], mid, runs[-1][0], runs[-1][1])
            cache[q] = v
        fc, fn, mid, lc, ln = v
        if mid is None:
            if fc == pend_c:
                pend_n += fn
            else:
                if pend_n:
                    ap(pair(pend_c, pend_n))
                pend_c, pend_n = fc, fn
        else:
            if fc == pend_c:
                ap(pair(pend_c, pend_n + fn))
            else:
                if pend_n:
                    ap(pair(pend_c, pend_n))
                ap(pair(fc, fn))
            if mid:
                ap(mid)
            pend_c, pend_n = lc, ln
    for c in d[full:]:
        if c == pend_c:
            pend_n += 1
        else:
            if pend_n:
                ap(pair(pend_c, pend_n))
            pend_c, pend_n = c, 1
    if pend_n:
        ap(pair(pend_c, pend_n))
    return b"".join(parts)


def encode(d):
    n = len(d)
    if n > 64 and d[:64] == d[0:1] * 64 and d == d[0:1] * n:
        return pair(d[0], n)
    if not has_double(d[:8192]) and not has_double(d):
        out = bytearray(2 * n)
        out[0::2] = d
        out[1::2] = b"1" * n
        return bytes(out)
    if len(set(d[:8192])) <= 2:
        return chunk_encode(d)
    return loop_encode(d)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = [f for f in os.listdir(in_dir) if f.endswith(".in")][0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        d = fh.read().rstrip(b"\r\n")
    out = encode(d) if d else b""
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
        fh.write(out)


main()
