import hashlib

def hash_message(msg: bytes):
    return int.from_bytes(hashlib.sha256(msg).digest(), 'big')