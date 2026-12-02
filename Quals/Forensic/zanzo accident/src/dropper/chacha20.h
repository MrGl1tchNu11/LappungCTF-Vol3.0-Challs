#ifndef CHACHA20_H
#define CHACHA20_H

#include <string.h>

static unsigned int le32(const unsigned char *p) {
    return (unsigned int)p[0]
         | ((unsigned int)p[1] << 8)
         | ((unsigned int)p[2] << 16)
         | ((unsigned int)p[3] << 24);
}

static unsigned int rotl32(unsigned int v, int c) {
    return (v << c) | (v >> (32 - c));
}

#define CHACHA_QR(a, b, c, d)      \
    a += b; d ^= a; d = rotl32(d, 16); \
    c += d; b ^= c; b = rotl32(b, 12); \
    a += b; d ^= a; d = rotl32(d, 8);  \
    c += d; b ^= c; b = rotl32(b, 7);

static void chacha20_block(const unsigned int in[16], unsigned int out[16]) {
    unsigned int x[16];
    int i;

    for (i = 0; i < 16; i++) x[i] = in[i];

    for (i = 0; i < 10; i++) {
        CHACHA_QR(x[0], x[4], x[8],  x[12])
        CHACHA_QR(x[1], x[5], x[9],  x[13])
        CHACHA_QR(x[2], x[6], x[10], x[14])
        CHACHA_QR(x[3], x[7], x[11], x[15])
        CHACHA_QR(x[0], x[5], x[10], x[15])
        CHACHA_QR(x[1], x[6], x[11], x[12])
        CHACHA_QR(x[2], x[7], x[8],  x[13])
        CHACHA_QR(x[3], x[4], x[9],  x[14])
    }

    for (i = 0; i < 16; i++) out[i] = x[i] + in[i];
}

static volatile unsigned char sigma_blob[16] = {
    0x08, 0x15, 0x1D, 0x0C, 0x03, 0x09, 0x4D, 0x5E,
    0x5F, 0x40, 0x0F, 0x14, 0x19, 0x08, 0x4D, 0x06
};

static void chacha20_xor(unsigned char *data, unsigned int len,
                         const unsigned char key[32],
                         const unsigned char nonce[12]) {
    unsigned int state[16];
    unsigned int block[16];
    unsigned char *ks = (unsigned char *)block;
    unsigned char sigma[16];
    unsigned int off = 0, i;
    int w;

    for (w = 0; w < 16; w++) sigma[w] = (unsigned char)(sigma_blob[w] ^ 0x6D);

    state[0] = le32(sigma);
    state[1] = le32(sigma + 4);
    state[2] = le32(sigma + 8);
    state[3] = le32(sigma + 12);

    for (w = 0; w < 8; w++) state[4 + w] = le32(key + 4 * w);

    state[12] = 0;
    state[13] = le32(nonce);
    state[14] = le32(nonce + 4);
    state[15] = le32(nonce + 8);

    while (off < len) {
        chacha20_block(state, block);
        state[12]++;

        for (i = 0; i < 64 && off < len; i++, off++) {
            data[off] ^= ks[i];
        }
    }
}

#endif
