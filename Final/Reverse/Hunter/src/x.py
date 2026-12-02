import base64

hp, atk, defense, stage, cleared = 100, 67676767, 5, 3, 2
key = [0x37, 0x12, 0xA9, 0x55, 0x20, 0xF1, 0x6C, 0x03, 0x42]

data = bytearray(f"{hp}|{atk}|{defense}|{stage}|{cleared}".encode())

for i in range(len(data)):
    shift = i % 5 + 1
    value = data[i] ^ key[i % len(key)]
    data[i] = ((value << shift) | (value >> (8 - shift))) & 0xFF

for i in range(1, len(data)):
    data[i] ^= data[i - 1]

for i in range(0, len(data), 2):
    data[i] = ((data[i] << 4) | (data[i] >> 4)) & 0xFF

print(base64.b64encode(data).decode())
