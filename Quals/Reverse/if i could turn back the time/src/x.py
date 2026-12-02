from pwn import *
from sage.all import PolynomialRing, GF

p = process("./chall")
# context.log_level = 'debug'
p.recvuntil(b'p: ')
prime = int(p.recvline().strip())
p.recvuntil(b'x: ')
x = int(p.recvline().strip())
p.recvuntil(b'seed: ')
seed = int(p.recvline().strip(), 16)
p.recvuntil(b'Secret: ')
secret = p.recvline().strip()

print(prime, x, seed, secret)
mask = 2**32 - 1
coefisient = []
state = seed
for i in range(6):
    state = (1664525 * state + 1013904223) & mask
    coefisient.append(state)

# print(coefisient)

F = GF(prime)
R = PolynomialRing(F, "X")
X = R.gen()
poly = sum(F(coef) * X**i for i, coef in enumerate(coefisient))
# print(X)
print(poly)
solve = int(poly(F(x)))
print(solve)
p.sendline(f"{solve:016x}".encode())
p.interactive()