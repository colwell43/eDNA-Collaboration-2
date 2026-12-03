"""
Ed25519 signatures in pure Python (RFC 8032, section 5.1), so the program stays standard-library only.

Why it is here (Terminal Goal v12.0, E4): floor definitions and entrenched bounds are signed with keys
held by several board members, and the enforcer checks the signatures with PUBLIC keys only. The
governed system never holds a private key, so it cannot re-sign a configuration it has altered
(for example, one that would allow q = 1.0).

This follows the RFC's reference code. It is correct but slow and NOT constant-time: fine for signing
a configuration a few times and verifying it at start-up and at intervals, not for a hostile shared
machine. A deployment should use a vetted library (for example PyNaCl or `cryptography`), which
produces the same signatures.
"""
from __future__ import annotations

import hashlib
from typing import Optional, Tuple

_p = 2 ** 255 - 19
_q = 2 ** 252 + 27742317777372353535851937790883648493          # group order
_d = -121665 * pow(121666, _p - 2, _p) % _p
_SQRT_M1 = pow(2, (_p - 1) // 4, _p)

Point = Tuple[int, int, int, int]                                # extended coordinates (X, Y, Z, T)


def _sha512(b: bytes) -> bytes:
    return hashlib.sha512(b).digest()


def _sha512_modq(b: bytes) -> int:
    return int.from_bytes(_sha512(b), "little") % _q


def _inv(x: int) -> int:
    return pow(x, _p - 2, _p)


def _add(P: Point, Q: Point) -> Point:
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s: int, P: Point) -> Point:
    Q: Point = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _equal(P: Point, Q: Point) -> bool:
    return (P[0] * Q[2] - Q[0] * P[2]) % _p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _recover_x(y: int, sign: int) -> Optional[int]:
    if y >= _p:
        return None
    x2 = (y * y - 1) * _inv(_d * y * y + 1)
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0:
        x = x * _SQRT_M1 % _p
    if (x * x - x2) % _p != 0:
        return None
    if (x & 1) != sign:
        x = _p - x
    return x


_gy = 4 * _inv(5) % _p
_gx = _recover_x(_gy, 0)
_G: Point = (_gx, _gy, 1, _gx * _gy % _p)


def _compress(P: Point) -> bytes:
    zi = _inv(P[2])
    x, y = P[0] * zi % _p, P[1] * zi % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s: bytes) -> Optional[Point]:
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _p)


def _expand(secret: bytes) -> Tuple[int, bytes]:
    if len(secret) != 32:
        raise ValueError("an Ed25519 private key (seed) is 32 bytes")
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret: bytes) -> bytes:
    """The 32-byte public key for a 32-byte private seed."""
    a, _ = _expand(secret)
    return _compress(_mul(a, _G))


def sign(secret: bytes, message: bytes) -> bytes:
    """A 64-byte signature of `message`."""
    a, prefix = _expand(secret)
    A = _compress(_mul(a, _G))
    r = _sha512_modq(prefix + message)
    Rs = _compress(_mul(r, _G))
    h = _sha512_modq(Rs + A + message)
    return Rs + int.to_bytes((r + h * a) % _q, 32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """True only if `signature` is a valid signature of `message` under `public`. Never raises on bad input."""
    try:
        if len(public) != 32 or len(signature) != 64:
            return False
        A = _decompress(public)
        R = _decompress(signature[:32])
        if A is None or R is None:
            return False
        s = int.from_bytes(signature[32:], "little")
        if s >= _q:
            return False
        h = _sha512_modq(signature[:32] + public + message)
        return _equal(_mul(s, _G), _add(R, _mul(h, A)))
    except Exception:          # malformed input is simply an invalid signature
        return False


def seed_from_passphrase(passphrase: str) -> bytes:
    """A deterministic 32-byte seed for demos and tests only. Real keys come from os.urandom(32)."""
    return hashlib.sha256(("eDNA demo key: " + passphrase).encode()).digest()
