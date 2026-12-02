sbox = [0xA, 0x5, 0xC, 0x3, 0x7, 0xE, 0x1, 0x9, 0xF, 0x2, 0xD, 0x0, 0x8, 0xB, 0x4, 0x6]
MASK32 = 0xFFFFFFFF
delta = 1640531527  

def a(a1: int) -> int:
    v7 = 0
    for i in range(8):
        nibble = (a1 >> (4 * i)) & 0xF
        v7 |= sbox[nibble] << (4 * i)
    return v7 & MASK32

def b(a1, a2, a3):
    v8 = 0
    for i in range(32):
        a1 = (a1 + ((a3[v8 & 3] + v8) ^ a(a2 + ((a2 >> 5) ^ (16 * a2))))) & MASK32
        v8 = (v8 - delta) & MASK32
        a2 = (a2 + ((a3[(v8 >> 11) & 3] + v8) ^ a(a1 + ((a1 >> 5) ^ (16 * a1))))) & MASK32
    return a1, a2

def b_inv(v0, v1, key):
    v8 = (-32 * delta) & MASK32
    for _ in range(32):
        v1 = (v1 - ((key[(v8 >> 11) & 3] + v8) ^ a(v0 + ((v0 >> 5) ^ (16 * v0))))) & MASK32
        v8 = (v8 + delta) & MASK32
        v0 = (v0 - ((key[v8 & 3] + v8) ^ a(v1 + ((v1 >> 5) ^ (16 * v1))))) & MASK32
    return v0, v1

def c(a1, a2, a3):
    v0 = int.from_bytes(a1[0:4], "little")
    v1 = int.from_bytes(a1[4:8], "little")
    return b(v0, v1, a3)

def c_inv(block8: bytes, key) -> bytes:
    v0 = int.from_bytes(block8[0:4], "little")
    v1 = int.from_bytes(block8[4:8], "little")
    v0, v1 = b_inv(v0, v1, key)
    return v0.to_bytes(4, "little") + v1.to_bytes(4, "little")

key = [0xcafebabe, 0x67676767, 0xdeadbeef, 0x76767676]
cp = bytes.fromhex("3865B313DA891C2054FFBC38D1D0347A59023B44F5F12D5C63756607BC0FFFDC342731E2677B64782305B4FDD844CA728CF2A5220B33D151")
flag = b""
for i in range(0, len(cp), 8):
    block = cp[i:i+8]
    flag += c_inv(block, key)
    # print(flag)

print(flag.decode())