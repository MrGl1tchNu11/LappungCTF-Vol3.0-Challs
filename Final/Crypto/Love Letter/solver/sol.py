import json
import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from document_maker import doc_inplace

def decrypt(aes_key, iv):
    def decrypt_text(enc_text):
        if not enc_text or not enc_text.strip():
            return enc_text
        
        encrypted_bytes = base64.b64decode(enc_text.encode('utf-8'))
        cipher = AES.new(aes_key, AES.MODE_CBC, iv)
        return unpad(cipher.decrypt(encrypted_bytes), 32).decode('utf-8')
    
    return decrypt_text

def linear(A, b, p):
    rows = len(A)
    cols = len(A[0])
    
    M = [row[:] + [val] for row, val in zip(A, b)]
    
    pivot_row = 0
    for col in range(cols):
        if pivot_row >= rows:
            break
            
        r = pivot_row
        while r < rows and M[r][col] % p == 0:
            r += 1
            
        if r == rows:
            continue
            
        M[pivot_row], M[r] = M[r], M[pivot_row]
        
        inv = pow(M[pivot_row][col], -1, p)
        M[pivot_row] = [(val * inv) % p for val in M[pivot_row]]
        
        for r_other in range(rows):
            if r_other != pivot_row:
                factor = M[r_other][col]
                if factor != 0:
                    M[r_other] = [(val - factor * p_val) % p 
                                  for val, p_val in zip(M[r_other], M[pivot_row])]
                    
        pivot_row += 1
        
    return [M[i][cols] % p for i in range(cols)]

with open("output.json", "r") as f:
    data = json.load(f)
    
# print(data)    
p = int(data["parameters"]["p"])
n = int(data["parameters"]["n"])

# print(p)
# print(n)
# print(transcripts)

A = []
b = []

for g in data["grouped_transcripts"]:
    row_coeffs = [0] * (n * n)
    for pair in g["pairs"]:
        x = [int(v) for v in pair["x"]]
        y = [int(v) for v in pair["y"]]
            
        for i in range(n):
            for j in range(n):
                idx = i * n + j
                row_coeffs[idx] = (row_coeffs[idx] + x[i] * y[j]) % p
                    
    A.append(row_coeffs)
    b.append(int(g["sigma"]))
    
k = linear(A, b, p)

K = [k[i*n : (i+1)*n] for i in range(n)]

x_star = [int(v) for v in data["challenge_target"]["x_star"]]
y_star = [int(v) for v in data["challenge_target"]["y_star"]]
    
shared_secret = 0
for i in range(n):
    inner = 0
    for j in range(n):
        inner = (inner + K[i][j] * y_star[j]) % p
    shared_secret = (shared_secret + x_star[i] * inner) % p

aes_key = hashlib.sha256(str(shared_secret).encode()).digest()[:16]
iv = bytes.fromhex(data["document_encryption"]["iv"])

print(f"key: {aes_key}")
print(f"iv: {iv}")

func = decrypt(aes_key, iv)
doc_inplace("love_enc.docx", "love_dec.docx", func)