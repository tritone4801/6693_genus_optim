"""Independent binary AES byte oracle, derived from FIPS 197 (2023)."""
from .frontend import function_hash


def multiply(a, b):
    result = 0
    for _ in range(8):
        result ^= a if b & 1 else 0
        a = ((a << 1) ^ (0x11b if a & 0x80 else 0)) & 255
        b >>= 1
    return result


def _inverse(x):
    result, power = 1, 254
    while power:
        if power & 1:
            result = multiply(result, x)
        x = multiply(x, x)
        power >>= 1
    return result


def _rot(x, k):
    return ((x << k) | (x >> (8-k))) & 255


def forward(x):
    v = _inverse(x)
    return v ^ _rot(v, 1) ^ _rot(v, 2) ^ _rot(v, 3) ^ _rot(v, 4) ^ 0x63


FORWARD = tuple(forward(i) for i in range(256))
INVERSE = tuple(FORWARD.index(i) for i in range(256))
FUNCTIONS = {"forward": FORWARD, "inverse": INVERSE}
FUNCTION_HASHES = {d: function_hash(t) for d, t in FUNCTIONS.items()}
