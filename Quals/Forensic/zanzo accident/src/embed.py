import struct
import sys
from pathlib import Path

KEY = bytes.fromhex(
    "8f3a1c7e5b9d2406fa71c3e58b2d69047e2b5c8d1f4a6309bc7d2e5a8f1b4c63"
)
NONCE = b"dnt0uchth3ma" 
MASK = 0xFFFFFFFF


def _rotl(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & MASK


def _qr(s: list, a: int, b: int, c: int, d: int) -> None:
    s[a] = (s[a] + s[b]) & MASK
    s[d] = _rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & MASK
    s[b] = _rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & MASK
    s[d] = _rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & MASK
    s[b] = _rotl(s[b] ^ s[c], 7)


def _block(key: bytes, nonce: bytes, counter: int) -> bytes:
    st = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
    st += list(struct.unpack("<8I", key))
    st += [counter & MASK]
    st += list(struct.unpack("<3I", nonce))

    x = st[:]
    for _ in range(10):
        _qr(x, 0, 4, 8, 12)
        _qr(x, 1, 5, 9, 13)
        _qr(x, 2, 6, 10, 14)
        _qr(x, 3, 7, 11, 15)
        _qr(x, 0, 5, 10, 15)
        _qr(x, 1, 6, 11, 12)
        _qr(x, 2, 7, 8, 13)
        _qr(x, 3, 4, 9, 14)

    return struct.pack("<16I", *[(x[i] + st[i]) & MASK for i in range(16)])


def chacha20_xor(data: bytes, key: bytes = KEY, nonce: bytes = NONCE) -> bytes:
    out = bytearray(len(data))
    for off in range(0, len(data), 64):
        ks = _block(key, nonce, off // 64)
        chunk = data[off:off + 64]
        for i, b in enumerate(chunk):
            out[off + i] = b ^ ks[i]
    return bytes(out)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: embed.py <input> <output>")
        return 1

    src = Path(sys.argv[1]).read_bytes()
    enc = chacha20_xor(src)
    dec = chacha20_xor(enc)

    assert dec[:2] == b"MZ", f"Round-trip failed! First 2 bytes: {dec[:2].hex()}"

    Path(sys.argv[2]).write_bytes(enc)
    print(f"OK: {len(src)} bytes -> {len(enc)} bytes encrypted -> {sys.argv[2]}")
    print(f"    ChaCha20 key   (hex): {KEY.hex()}")
    print(f"    ChaCha20 nonce (hex): {NONCE.hex()}")
    print("    counter awal        : 0 (IETF, 12-byte nonce)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
