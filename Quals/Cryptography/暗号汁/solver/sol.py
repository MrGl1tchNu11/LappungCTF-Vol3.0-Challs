import argparse
import json
from pwn import *
import zlib
from hashlib import sha256
from math import gcd

from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from Crypto.Util.number import inverse, long_to_bytes

ドメインGCM鍵 = "暗号汁::v1::AES-GCM::鍵".encode('utf-8')
ドメインCBC鍵  = "暗号汁::v1::AES-CBC::鍵".encode('utf-8')
ドメインGCMノンス = "暗号汁::v1::AES-GCM::ノンス".encode('utf-8')

def derive(seed: bytes):
    gcm_key = sha256(seed + ドメインGCM鍵).digest()[:16]
    cbc_key = sha256(seed + ドメインCBC鍵).digest()[:16]
    gcm_nonce = sha256(seed + ドメインGCMノンス).digest()[:12]
    return gcm_key, cbc_key, gcm_nonce

def recover(public_data, vault_data):
    e = int(public_data["指数"])
    moduli = {k: int(v, 16) for k, v in public_data["法"].items()}
    rsa_blob = int(vault_data["RSA暗号データ"], 16)
    aad = bytes.fromhex(vault_data["追加認証データ"])
    metadata_ct = bytes.fromhex(vault_data["メタデータ暗号文"])
    metadata_tag = bytes.fromhex(vault_data["メタデータ認証タグ"])
    inner_ct = bytes.fromhex(vault_data["内部暗号文"])
    
    # log.info(f"E = {e}")
    # log.info(f"moduli = {moduli}")
    # log.info(f"RSA Blob = {rsa_blob}")
    # log.info(f"add = {aad}")
    # log.info(f"Metadata CT = {metadata_ct}")
    # log.info(f"Metadata TAG= {metadata_tag}")

    shared = []
    items = list(moduli.items())
    for i, (id1, n1) in enumerate(items):
        for id2, n2 in items[i + 1:]:
            g = gcd(n1, n2)
            if 1 < g < n1 and 1 < g < n2:
                shared.append((id1, id2, g))

    if not shared:
        raise ValueError("no shared prime found")

    candidates = []
    if "対象の鍵ID" in public_data:
        target = public_data["対象の鍵ID"]
        for id1, id2, p in shared:
            if target in (id1, id2):
                candidates.append((target, p))
    else:
        for id1, id2, p in shared:
            candidates.extend([(id1, p), (id2, p)])

    last_error = None
    for key_id, p in candidates:
        n = moduli[key_id]
        q = n // p
        phi = (p - 1) * (q - 1)
        d = inverse(e, phi)
        seed_int = pow(rsa_blob, d, n)
        seed = long_to_bytes(seed_int).rjust(32, b"\x00")

        gcm_key, cbc_key, gcm_nonce = derive(seed)
        try:
            gcm = AES.new(gcm_key, AES.MODE_GCM, nonce=gcm_nonce)
            gcm.update(aad)
            metadata_compressed = gcm.decrypt_and_verify(metadata_ct, metadata_tag)
            metadata_raw = zlib.decompress(metadata_compressed).decode()
            fields = {}
            for part in metadata_raw.split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    fields[k] = v
            cbc_iv = bytes.fromhex(fields["IV"])
            flag = unpad(AES.new(cbc_key, AES.MODE_CBC, cbc_iv).decrypt(inner_ct), 16)
            return flag.decode()
        except Exception as exc:
            last_error = exc

    raise ValueError(f"Failed: {last_error}")

def solve():
    ts = remote("localhost", 1337)
    ts.recvuntil(b"> ")
    
    ts.sendline(b"1")
    public_data = ts.recvuntil("メニュー:".encode(), drop=True)
    public_data = json.loads(public_data.strip())
    # log.info(public_data.decode("utf-8", errors="replace").strip())
    
    ts.recvuntil(b"> ")
    
    ts.sendline(b"2")
    vault_data = ts.recvuntil("メニュー:".encode(), drop=True)
    vault_data = json.loads(vault_data.strip())
    # log.info(vault_data.decode("utf-8", errors="replace").strip())
    
    flag = recover(public_data, vault_data)
    log.success(flag)
    ts.interactive()
    
if __name__ == "__main__":
    solve()