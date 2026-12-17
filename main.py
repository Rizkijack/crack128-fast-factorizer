"""Crack 128 Big Numbers: a fast 64-bit integer factorizer.

Reads one case from /input/<id>.in: N (1..128), then N integers X (2 <= X <= 2^62-1).
Writes one line per X to /output/<id>.out: its prime factors in non-decreasing
order, space separated, each repeated as often as it divides X.

Strategy: strip small primes by trial division, prove what is left prime with a
deterministic Miller-Rabin test (the seven bases that decide every n < 2^64), and
split composites with Pollard's rho, Brent's cycle search with the gcd batched.
"""
import os
import sys
from math import gcd, isqrt

_MR_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)
_MR_MAX = max(_MR_BASES)
_TD_LIMIT = 1000


def _sieve(limit):
    flags = bytearray([1]) * (limit + 1)
    flags[0:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if flags[i]:
            start = i * i
            flags[start::i] = bytes(len(flags[start::i]))
    return tuple(i for i in range(2, limit + 1) if flags[i])


_TD_PRIMES = _sieve(_TD_LIMIT)


def _icbrt(n):
    r = int(round(n ** (1.0 / 3.0)))
    while r * r * r > n:
        r -= 1
    while (r + 1) * (r + 1) * (r + 1) <= n:
        r += 1
    return r


def _is_prime(n):
    """Deterministic Miller-Rabin for n < 2^64 (seven magic bases)."""
    if n < 2:
        return False
    if n < 4:
        return True
    d = n - 1
    s = 0
    while not d & 1:
        d >>= 1
        s += 1
    bases = _MR_BASES if n > _MR_MAX else tuple(a % n for a in _MR_BASES if a % n)
    for a in bases:
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _find_factor(n):
    """A non-trivial factor of the composite n.

    Perfect powers first, then a short rho probe, then Pollard's p-1 (cheap in
    C-level pow and often splits a hard semiprime), then Brent's rho in full.
    """
    r = isqrt(n)
    if r * r == n:
        return r
    q3 = _icbrt(n)
    if q3 * q3 * q3 == n:
        return q3
    # Fermat: products of two close primes fall out in a few steps.
    a = r + 1 if r * r < n else r
    for _ in range(24):
        b2 = a * a - n
        b = isqrt(b2)
        if b * b == b2:
            return a - b
        a += 1
    g = _brent(n, 1, 512)
    if g:
        return g
    if n > 1 << 32:
        g = _pminus1(n)
        if g:
            return g
    c = 1
    while True:
        g = _brent(n, c, 1 << 62)
        if g:
            return g
        c += 1


def _brent(n, c, rmax):
    """Brent's cycle search for a factor of n, the gcd batched; 0 if none."""
    y = 2
    m = 128
    g = 1
    r = 1
    q = 1
    x = ys = y
    while g == 1 and r <= rmax:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(m if m < r - k else r - k):
                y = (y * y + c) % n
                q = q * (x - y) % n
            g = gcd(q, n)
            k += m
        r <<= 1
    if g == n:
        g = 1
        while g == 1:
            ys = (ys * ys + c) % n
            g = gcd(x - ys, n)
    return g if 1 < g < n else 0


_PM1_PRIMES = None


def _pminus1(n, b1=10000):
    """Pollard's p-1, stage 1; 0 when it finds nothing."""
    global _PM1_PRIMES
    primes = _PM1_PRIMES
    if primes is None:
        primes = _PM1_PRIMES = _sieve(b1)
    a = 2
    for p in primes:
        pk = p
        while pk * p <= b1:
            pk *= p
        a = pow(a, pk, n)
    g = gcd(a - 1, n)
    return g if 1 < g < n else 0


def factorize(n):
    """All prime factors of n >= 2, ascending."""
    out = []
    for p in _TD_PRIMES:
        if p * p > n:
            if n > 1:
                out.append(n)
            return out
        if n % p == 0:
            while n % p == 0:
                out.append(p)
                n //= p
            if n == 1:
                return out
    stack = [n] if n > 1 else []
    while stack:
        m = stack.pop()
        if _is_prime(m):
            out.append(m)
        else:
            d = _find_factor(m)
            stack.append(d)
            stack.append(m // d)
    out.sort()
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        tokens = fh.read().split()
    count = int(tokens[0])
    lines = []
    cache = {}
    for token in tokens[1:1 + count]:
        x = int(token)
        factors = cache.get(x)
        if factors is None:
            factors = factorize(x)
            cache[x] = factors
        lines.append(" ".join(map(str, factors)))
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    payload = "\n".join(lines)
    if lines:
        payload += "\n"
    with open(os.path.join(out_dir, out_name), "wb") as fh:
        fh.write(payload.encode())


if __name__ == "__main__":
    main()
