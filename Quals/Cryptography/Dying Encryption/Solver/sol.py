from pwn import *
import hashlib
# from tyvra import hash_message, inv_mod, multiply_point, Q, N, B, A, P, Qx, Qy, add_points

# context.log_level = 'debug'

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = -3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551

Qx = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
Qy = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
Q = (Qx, Qy)

_DEBUG_E = 0x190b4f34dbadc0ffee

def hash_message(msg: bytes):
    return int.from_bytes(hashlib.sha256(msg).digest(), 'big')

def inv_mod(k, p):
    if k == 0:
        raise ZeroDivisionError("TYVRA: Division by zero")
    return pow(k, -1, p)

def add_points(p1, p2):
    if p1 is None: return p2
    if p2 is None: return p1
    x1, y1 = p1
    x2, y2 = p2

    if x1 == x2 and y1 != y2:
        return None
    if x1 == x2:
        m = (3 * x1 * x1 + A) * inv_mod(2 * y1, P) % P
    else:
        m = (y1 - y2) * inv_mod(x1 - x2, P) % P

    x3 = (m * m - x1 - x2) % P
    y3 = (m * (x1 - x3) - y1) % P
    return (x3, y3)


def multiply_point(k, point):
    result = None
    addend = point
    while k:
        if k & 1:
            result = add_points(result, addend)
        addend = add_points(addend, addend)
        k >>= 1
    return result

ts = remote("103.176.79.174", 32784)

ts.recvuntil(b" Your token is: ")
session_token = int(ts.recvline().decode(), 16)

ts.recvuntil(b"r:")
server_r = int(ts.recvline().decode(), 16)
ts.recvuntil(b"s:")
server_s = int(ts.recvline().decode(), 16)

x = session_token
rhs = (pow(x, 3, P) + A * x + B) % P
y = pow(rhs, (P + 1) // 4, P)
R = (x, y) 
    
next_state_point = multiply_point(_DEBUG_E, R)
if next_state_point is None:
    raise ValueError("Point at infinity")
    
s3 = next_state_point[0]
log.info(hex(s3))
    
k_point = multiply_point(s3, Q)
if k_point is None:
    raise ValueError("Point at infinity")
        
k = k_point[0]
log.info(f"NONCE: {hex(k)}")

z_hello = hash_message(b"Hello Mr.Gl1tchNu11, Welcome Back, Sir")
d = (server_s * k - z_hello) * inv_mod(server_r, N) % N
log.info(hex(d))
    
target_msg = b"I_Love_You"
z_target = hash_message(target_msg)
    
k_forge = 0x190b4f342806 

R_forge = multiply_point(k_forge, Q)
if R_forge is None:
    raise ValueError("Point at infinity")
    
r_forge = R_forge[0] % N
s_forge = (inv_mod(k_forge, N) * (z_target + r_forge * d)) % N

ts.recvuntil(b"r (hex): ")
ts.sendline(hex(r_forge).encode())
    
ts.recvuntil(b"s (hex): ")
ts.sendline(hex(s_forge).encode())

ts.interactive()
