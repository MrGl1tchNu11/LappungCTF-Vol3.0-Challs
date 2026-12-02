from pwn import *
from randcrack import RandCrack
import time

# context.log_level = 'debug'
P = 0xFFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7EDEE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3BE39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6955817183995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF
G = 0x2

ts = remote("localhost", 1337)
rc = RandCrack()

time.sleep(10)

ts.recvuntil(b"Public Key DEBUG: ")
Y = int(ts.recvline().split(b'm')[1].split(b' ')[0],16)
log.info(f"Y = {Y}")

ts.sendlineafter(b"Select action: ", b"1")

ts.recvuntil(b"Diagnostic Data: ")
data = ts.recvline().decode().strip().split()
log.info(data)

for hex_val in data:
    rc.submit(int(hex_val, 16))
    
ts.sendlineafter(b"Select action: ", b"2")

for round_num in range(1, 4):
    predicted_c = rc.predict_getrandbits(32)
    s = 28200806
    
    R = (pow(G, s, P) * pow(Y, -predicted_c, P)) % P
    ts.sendlineafter(b"(R in hex): ", hex(R).encode())
    
    ts.recvuntil(b"(c): ")
    actual_c = int(ts.recvline().strip(), 16)
    
    ts.sendlineafter(b"(s in hex): ", hex(s).encode())
    
ts.interactive()