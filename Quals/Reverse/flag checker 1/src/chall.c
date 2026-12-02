#include <stdint.h>

#define WASI(name) __attribute__((__import_module__("wasi_snapshot_preview1"), \
                                  __import_name__(#name)))

typedef struct { const void *buf; uint32_t len; } iovec_t;

WASI(fd_read)   uint32_t fd_read(uint32_t fd, const iovec_t *iov, uint32_t n, uint32_t *nread);
WASI(fd_write)  uint32_t fd_write(uint32_t fd, const iovec_t *iov, uint32_t n, uint32_t *nw);
WASI(proc_exit) _Noreturn void proc_exit(uint32_t code);

static inline uint32_t rotl(uint32_t x, int r) { return (x << r) | (x >> ((32 - r) & 31)); }

static uint32_t mk(uint32_t j) {
    uint32_t x = j * 0x9E3779B1u + 0x6D2B79F5u;
    x ^= x >> 15;
    x *= 0x2C1B3C6Du;
    x ^= x >> 12;
    x *= 0x297A2D39u;
    x ^= x >> 15;
    return x;
}

typedef uint32_t (*step_fn)(uint32_t, uint32_t, uint32_t);

static __attribute__((noinline)) uint32_t f0(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0x98D8CF27u; v += 0x23405DF4u; v += 0x64729FCCu; v *= 0x289CE8E1u; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f1(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0x9EC88967u; v ^= 0x9AE6D1A7u; v += c * 0x9E9131B9u; v += c * 0x1581654Fu; return v; }
static __attribute__((noinline)) uint32_t f2(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0xD56065F2u; v += i * 0x5691DCEFu; v ^= v >> 5; v ^= c; v += 0xF14F9BA8u; return v; }
static __attribute__((noinline)) uint32_t f3(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 6; v += 0x7D1A49BAu; v ^= c << 1; v = rotl(v, 10); v ^= c << 1; return v; }
static __attribute__((noinline)) uint32_t f4(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0xC30EC955u; v += i * 0xE6A485EFu; v += 0x088F702Du; v ^= c; v = rotl(v, 5); v *= 0xD4A92FB1u; return v; }
static __attribute__((noinline)) uint32_t f5(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x954E3A03u; v ^= i; v += c * 0xF66E38FBu; return v; }
static __attribute__((noinline)) uint32_t f6(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0x5FB645E6u; v ^= v >> 20; v += c * 0x48D874CFu; return v; }
static __attribute__((noinline)) uint32_t f7(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v += i * 0xCBDE374Bu; v += c * 0x4F3084B9u; v += i * 0xB215B459u; v += 0x2573BDE3u; return v; }
static __attribute__((noinline)) uint32_t f8(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= i; v ^= c << 11; v ^= i; return v; }
static __attribute__((noinline)) uint32_t f9(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 21; v = rotl(v, 26); v ^= c; v ^= v >> 9; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f10(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0xF4291B67u; v ^= 0x41547147u; v += c * 0xFD59ACA5u; v ^= v >> 25; v ^= 0x85B89B53u; v += i * 0xD4BD0819u; return v; }
static __attribute__((noinline)) uint32_t f11(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v += i * 0x0A87BE6Fu; v ^= 0x1921F117u; v += 0x455D3A0Bu; return v; }
static __attribute__((noinline)) uint32_t f12(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0x0823BBBFu; v = rotl(v, 26); v ^= c << 3; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f13(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 6; v ^= c; v *= 0xF035FAFBu; v ^= i; v += 0xD766732Cu; v ^= c << 14; return v; }
static __attribute__((noinline)) uint32_t f14(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 11; v *= 0xB4AC07E9u; v = rotl(v, 5); v += i * 0xBE135D81u; v += c * 0x8B5A1811u; v *= 0xF176D703u; return v; }
static __attribute__((noinline)) uint32_t f15(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= c << 14; v ^= i; v += 0x77516EF9u; return v; }
static __attribute__((noinline)) uint32_t f16(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x1FB6A283u; v *= 0x5F4D094Du; v ^= c; v = rotl(v, 30); v += i * 0xB8EA10F5u; return v; }
static __attribute__((noinline)) uint32_t f17(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v = rotl(v, 31); v *= 0xB35307AFu; v ^= i; v += 0xD73A0A0Bu; v ^= c << 20; return v; }
static __attribute__((noinline)) uint32_t f18(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 15; v *= 0x28903DBDu; v ^= c; v += c * 0x83AC1CABu; v ^= i; v ^= i; return v; }
static __attribute__((noinline)) uint32_t f19(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 9; v ^= c; v ^= v >> 19; return v; }
static __attribute__((noinline)) uint32_t f20(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0xEC7E6D31u; v ^= i; v += c * 0x2B295A09u; v ^= i; v += 0xAF612B6Cu; return v; }
static __attribute__((noinline)) uint32_t f21(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0xD0F8F957u; v ^= c; v += i * 0x885C7287u; v *= 0x2DCD1C11u; v = rotl(v, 26); return v; }
static __attribute__((noinline)) uint32_t f22(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v = rotl(v, 31); v ^= c << 7; v += 0x7EF8969Bu; v ^= 0x90C1DEB7u; v += i * 0x0AC22E6Fu; return v; }
static __attribute__((noinline)) uint32_t f23(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 7; v ^= c << 19; v = rotl(v, 11); v += 0xD9926FD7u; return v; }
static __attribute__((noinline)) uint32_t f24(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 17; v ^= c << 3; v += i * 0x07175CF1u; v ^= i; return v; }
static __attribute__((noinline)) uint32_t f25(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v = rotl(v, 30); v += 0xAAE3FE5Eu; v ^= c; v += 0x619C5EB4u; v += i * 0x9595A6CBu; return v; }
static __attribute__((noinline)) uint32_t f26(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += c * 0x7BD8C605u; v += i * 0x54E8B217u; v += c * 0x3150018Fu; v *= 0x6E0F1913u; return v; }
static __attribute__((noinline)) uint32_t f27(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0x0EFCE5D3u; v = rotl(v, 28); v += 0xE1803A80u; v ^= i; return v; }
static __attribute__((noinline)) uint32_t f28(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x02625096u; v = rotl(v, 11); v *= 0x46D1F1EDu; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f29(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x8840D101u; v ^= i; v += i * 0x4F4B47A9u; v *= 0x6F5F880Du; v ^= i; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f30(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 6; v += 0x4718FD34u; v ^= v >> 23; return v; }
static __attribute__((noinline)) uint32_t f31(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x136630BCu; v *= 0x1296D577u; v = rotl(v, 31); v += i * 0x18F43423u; v += c * 0x029BABA7u; return v; }
static __attribute__((noinline)) uint32_t f32(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 19; v *= 0xCDB02E4Fu; v += 0xE2A44721u; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f33(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += i * 0x8AE23A89u; v += i * 0x3AB2AD5Du; v ^= c << 18; v += i * 0x6BF7C4FFu; return v; }
static __attribute__((noinline)) uint32_t f34(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0xB4EB4703u; v ^= c << 8; v += i * 0xFB1904ADu; return v; }
static __attribute__((noinline)) uint32_t f35(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += i * 0x1A4D33DBu; v += c * 0x15852A5Fu; return v; }
static __attribute__((noinline)) uint32_t f36(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x22C00AA5u; v ^= c << 16; v += i * 0xF710F7F7u; v ^= v >> 9; return v; }
static __attribute__((noinline)) uint32_t f37(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0x7591FEBBu; v += c * 0x54E65435u; v += i * 0x001B9425u; return v; }
static __attribute__((noinline)) uint32_t f38(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0xF130915Bu; v ^= v >> 18; v ^= c; v += c * 0xB69D681Fu; return v; }
static __attribute__((noinline)) uint32_t f39(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 21; v += i * 0x3C276109u; v ^= c; v ^= v >> 15; v ^= c << 19; return v; }
static __attribute__((noinline)) uint32_t f40(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v += i * 0xFDF23613u; v ^= c << 5; v ^= c << 16; v ^= 0xED068231u; v = rotl(v, 22); return v; }
static __attribute__((noinline)) uint32_t f41(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0xA24F4F63u; v += c * 0xB3E16A05u; v ^= i; v = rotl(v, 12); v += c * 0xEA46C2CDu; v ^= 0xE3DBA447u; return v; }
static __attribute__((noinline)) uint32_t f42(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 19; v *= 0x5F2B0377u; v ^= c; v ^= v >> 16; return v; }
static __attribute__((noinline)) uint32_t f43(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0x4E1AB135u; v += c * 0x24DA1E91u; v ^= 0xA583562Au; return v; }
static __attribute__((noinline)) uint32_t f44(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v ^= v >> 21; v ^= c << 14; v += i * 0x6F3A3EDDu; v += i * 0x1E97C819u; v = rotl(v, 15); return v; }
static __attribute__((noinline)) uint32_t f45(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= 0x16F50B9Fu; v += c * 0x6198B791u; v ^= c; v *= 0x620CDBE7u; v = rotl(v, 25); return v; }
static __attribute__((noinline)) uint32_t f46(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += 0x6DB944E6u; v += 0x3CCE5D67u; v += c * 0x3E80685Bu; v += c * 0x7DCD77C9u; v *= 0x31465E81u; return v; }
static __attribute__((noinline)) uint32_t f47(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 22; v *= 0x104AB651u; v ^= c << 23; v ^= i; v += c * 0xE816895Bu; return v; }
static __attribute__((noinline)) uint32_t f48(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= i; v ^= i; v += i * 0xAD177FF7u; v += i * 0xA40F6329u; return v; }
static __attribute__((noinline)) uint32_t f49(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0xFC81C305u; v ^= v >> 18; v += i * 0x68F82015u; v += 0x9C76F036u; v *= 0x8CD9C155u; return v; }
static __attribute__((noinline)) uint32_t f50(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += c * 0xD25E47BBu; v ^= i; v ^= c << 6; return v; }
static __attribute__((noinline)) uint32_t f51(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0xAFB2F945u; v += c * 0xF022A837u; v ^= v >> 27; return v; }
static __attribute__((noinline)) uint32_t f52(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0xCB69FCB6u; v ^= 0x512D05D1u; v += i * 0x27835B6Bu; v ^= c; v ^= i; return v; }
static __attribute__((noinline)) uint32_t f53(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x8709954Au; v += c * 0xFEEAAC37u; v ^= c; v += 0x914B4869u; v *= 0x55352C1Bu; return v; }
static __attribute__((noinline)) uint32_t f54(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x287A585Eu; v ^= i; v *= 0x3BFB77D7u; v ^= c; v ^= c; v *= 0x2E06C82Fu; return v; }
static __attribute__((noinline)) uint32_t f55(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x76AEAF3Eu; v ^= c; v ^= 0xC302998Cu; v ^= v >> 23; v = rotl(v, 18); v ^= c; return v; }
static __attribute__((noinline)) uint32_t f56(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v = rotl(v, 22); v *= 0x92882547u; v ^= v >> 15; return v; }
static __attribute__((noinline)) uint32_t f57(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 26; v ^= 0x552D45A9u; v = rotl(v, 2); v += c * 0x14C9B90Bu; return v; }
static __attribute__((noinline)) uint32_t f58(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x838A6A21u; v = rotl(v, 6); v = rotl(v, 28); v += c * 0x68ADDED5u; return v; }
static __attribute__((noinline)) uint32_t f59(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 2; v += 0x94912A91u; v = rotl(v, 31); return v; }
static __attribute__((noinline)) uint32_t f60(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0xD576F426u; v ^= 0xDCFFD7C9u; v ^= v >> 19; v ^= c; v ^= c << 13; return v; }
static __attribute__((noinline)) uint32_t f61(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 19; v ^= 0xF4504D88u; v += c * 0xAFFC2119u; return v; }
static __attribute__((noinline)) uint32_t f62(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x9C958096u; v = rotl(v, 20); v ^= c << 4; return v; }
static __attribute__((noinline)) uint32_t f63(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v ^= c << 15; v ^= 0xE5874B1Au; v ^= c << 24; v ^= c << 22; return v; }
static __attribute__((noinline)) uint32_t f64(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= 0x2D5AE602u; v ^= v >> 27; v ^= c << 13; return v; }
static __attribute__((noinline)) uint32_t f65(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 26; v *= 0xA6906EDDu; v *= 0xC5AD3EA5u; v ^= v >> 24; v ^= c; return v; }
static __attribute__((noinline)) uint32_t f66(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0x202CA487u; v = rotl(v, 23); v += i * 0xBA179ED7u; v += c * 0xB0510A7Fu; v += i * 0x4E98A83Fu; return v; }
static __attribute__((noinline)) uint32_t g0(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0xE0A13DD7u; v += i * 0x08274D8Du; v ^= v >> 8; v += c * 0x88AB31A5u; v ^= c << 19; v = rotl(v, 27); return v; }
static __attribute__((noinline)) uint32_t g1(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= v >> 18; v += c * 0x70464039u; v += 0x0F1AB139u; v ^= 0x8DE20E0Du; v = rotl(v, 21); v += c * 0x4010EE43u; v ^= v >> 27; v ^= i; v *= 0xC6388115u; v ^= c << 12; return v; }
static __attribute__((noinline)) uint32_t g2(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 4; v ^= i; v ^= i; v += i * 0x7B316D31u; v ^= v >> 5; v ^= c << 12; v ^= i; v ^= c << 22; v = rotl(v, 28); v ^= c; return v; }
static __attribute__((noinline)) uint32_t g3(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x3EF797FBu; v ^= 0x2FE71132u; v ^= 0x09D68EB6u; v ^= c; v += 0x2F43E049u; v += 0x535DD5AFu; v ^= c << 21; v = rotl(v, 23); return v; }
static __attribute__((noinline)) uint32_t g4(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += i * 0x837ED395u; v = rotl(v, 30); v ^= v >> 17; v ^= 0x6570C4E8u; v ^= c << 15; v ^= c << 22; v += c * 0x6B8D05EDu; return v; }
static __attribute__((noinline)) uint32_t g5(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0x88463AB5u; v += c * 0x19FB41A1u; v *= 0x97C30995u; v = rotl(v, 27); v ^= v >> 17; return v; }
static __attribute__((noinline)) uint32_t g6(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v += 0xBBA72C57u; v *= 0x8BDEFFE5u; v ^= c; v ^= c << 19; v ^= i; v *= 0x140D2739u; v ^= i; return v; }
static __attribute__((noinline)) uint32_t g7(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v = rotl(v, 10); v += i * 0xD5FD9A57u; v ^= c << 18; v += i * 0xF78D959Du; v ^= 0x79FB3C96u; v += i * 0xE33006AFu; v ^= i; return v; }
static __attribute__((noinline)) uint32_t g8(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v += 0xEF0C8A3Fu; v *= 0x7D8B3EB9u; v = rotl(v, 25); v += 0x54FC1796u; return v; }
static __attribute__((noinline)) uint32_t g9(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0xF99242E4u; v = rotl(v, 28); v *= 0x851C9BDFu; v ^= 0x85FF4462u; v ^= i; v ^= c; v = rotl(v, 10); v = rotl(v, 13); return v; }
static __attribute__((noinline)) uint32_t g10(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0xD579C033u; v ^= i; v += 0xDF575D36u; v = rotl(v, 29); v = rotl(v, 19); v ^= 0xCEBB8F8Cu; v ^= v >> 11; return v; }
static __attribute__((noinline)) uint32_t g11(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 7; v ^= i; v ^= i; v += c * 0x0B496C99u; v += c * 0xE1D5B4A3u; v += c * 0x12282763u; v = rotl(v, 10); v ^= i; v ^= 0x6C87D0CDu; v += c * 0x714374E9u; return v; }
static __attribute__((noinline)) uint32_t g12(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0x4E098BACu; v ^= v >> 21; v ^= c << 19; v ^= 0xAECF8B5Eu; v += i * 0x962412E5u; return v; }
static __attribute__((noinline)) uint32_t g13(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0xFB6700B7u; v ^= 0xB091C2CFu; v ^= c; v = rotl(v, 21); v = rotl(v, 25); v += 0xF6A6C0EBu; v = rotl(v, 28); return v; }
static __attribute__((noinline)) uint32_t g14(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 24; v = rotl(v, 13); v ^= c << 19; v += i * 0x625D71EDu; v *= 0x77274627u; v += 0x7B8C3432u; v ^= i; return v; }
static __attribute__((noinline)) uint32_t g15(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v += c * 0x862124FBu; v ^= 0x7B9A6A02u; v += c * 0x8313AF3Du; v ^= v >> 6; v += c * 0x7B7CDD5Bu; v = rotl(v, 18); v += c * 0x6C3517B3u; return v; }
static __attribute__((noinline)) uint32_t g16(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= 0x218AA290u; v ^= c; v ^= v >> 14; v ^= c; v ^= i; v ^= c << 12; v += 0xBB93C762u; v += i * 0x743A255Du; return v; }
static __attribute__((noinline)) uint32_t g17(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0xBEBC7FFDu; v += c * 0x74C96DF9u; v ^= 0xBF148B70u; v += c * 0x39395EB5u; v ^= c << 15; return v; }
static __attribute__((noinline)) uint32_t g18(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x67953F87u; v += c * 0x40464355u; v ^= c; v += 0xF5F8C727u; v ^= i; v = rotl(v, 27); v ^= c << 11; return v; }
static __attribute__((noinline)) uint32_t g19(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v = rotl(v, 21); v += c * 0xC810A4FDu; v ^= c; v += i * 0x26DC1BE1u; v += 0x4CE91236u; v ^= c; v += i * 0x7B58B837u; v ^= v >> 25; return v; }
static __attribute__((noinline)) uint32_t g20(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += c * 0xB26B225Fu; v *= 0xF23B90C1u; v ^= 0xD9960ACDu; v ^= i; v += c * 0x7560C751u; return v; }
static __attribute__((noinline)) uint32_t g21(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += 0x1742F945u; v ^= c << 2; v += i * 0x27EAA00Fu; v ^= i; v += c * 0x3388608Fu; v ^= 0x116A14F6u; return v; }
static __attribute__((noinline)) uint32_t g22(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c; v ^= v >> 12; v ^= v >> 11; v *= 0xBB289CA9u; v ^= v >> 15; v ^= c << 6; v += 0x0E40C622u; return v; }
static __attribute__((noinline)) uint32_t g23(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 3; v += i * 0x9F46F563u; v ^= i; v += c * 0x4727CCDBu; v += 0xF1238523u; return v; }
static __attribute__((noinline)) uint32_t g24(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= i; v ^= v >> 6; v = rotl(v, 8); v += c * 0xF55C28D9u; v += 0x82B5072Du; v ^= c; v *= 0x42F73733u; return v; }
static __attribute__((noinline)) uint32_t g25(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 5; v ^= c; v ^= c << 20; v += i * 0x1B774D7Du; v ^= c << 21; return v; }
static __attribute__((noinline)) uint32_t g26(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v *= 0x900C7891u; v += c * 0x47D02EC7u; v += i * 0x1743A3C5u; v *= 0x0E177529u; v ^= i; v ^= 0x47219D94u; v ^= i; return v; }
static __attribute__((noinline)) uint32_t g27(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0x8EA42B25u; v *= 0x5B62684Fu; v ^= c << 4; v ^= v >> 23; v ^= i; v ^= i; v += 0x96C0F454u; v += i * 0x928968A3u; v ^= 0xF199AD42u; v ^= v >> 19; return v; }
static __attribute__((noinline)) uint32_t g28(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 1; v ^= v >> 12; v ^= c << 1; v ^= c; v ^= i; v ^= i; v ^= i; v ^= 0x9033FAABu; v *= 0xCA88A85Du; v ^= i; return v; }
static __attribute__((noinline)) uint32_t g29(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v = rotl(v, 9); v *= 0xD1A12B7Du; v += 0x19D626E6u; v ^= c << 7; v ^= c; v += 0xBA85BD16u; v += 0xC97016B6u; return v; }
static __attribute__((noinline)) uint32_t g30(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v += i * 0xFDCC19F7u; v ^= c; v ^= c << 6; v ^= c << 19; v += c * 0xAA23B4B9u; v = rotl(v, 8); return v; }
static __attribute__((noinline)) uint32_t g31(uint32_t s, uint32_t c, uint32_t i) { uint32_t v = s; v ^= c << 11; v += c * 0xE25A1E2Fu; v ^= c; v ^= c; v ^= c << 12; v += i * 0xEC851C71u; v = rotl(v, 4); v += c * 0x9BA77283u; v ^= 0xA3A52C5Bu; return v; }

#define FLAG_LEN 75
#define SEED 0x1337C0DEu
#define STRIDE 3
#define NTAB 67
#define NJUNK 32
static const volatile uint8_t SEL_ENC[75] = {242, 243, 124, 102, 93, 46, 67, 39, 212, 14, 218, 226, 155, 148, 234, 157, 43, 143, 99, 6, 206, 46, 34, 202, 235, 44, 71, 93, 79, 54, 236, 152, 41, 254, 2, 181, 85, 116, 138, 66, 134, 165, 117, 25, 58, 70, 142, 85, 184, 92, 136, 71, 16, 49, 109, 103, 77, 151, 46, 22, 149, 38, 187, 233, 95, 124, 13, 161, 85, 111, 109, 4, 220, 31, 208};
static const volatile uint32_t EXP_ENC[25] = {0xB033DD01u, 0x7E77B300u, 0x8737397Cu, 0x850C7831u, 0xD25F23ABu, 0x4E8947C7u, 0x50F62F8Fu, 0xDEF87870u, 0x69C0B51Du, 0xF3B0E87Eu, 0xCB21F001u, 0x42C9757Au, 0xB6411709u, 0xE2921E7Fu, 0x025970E0u, 0xD220C569u, 0xACF043D2u, 0xA36F1B2Bu, 0x3D3F916Cu, 0xCDD048B8u, 0xFE3B9B6Du, 0x36848D53u, 0xD9C751E5u, 0x7956766Bu, 0x1566F414u};
static const step_fn TABLE[NTAB] = {f63, f35, f11, f17, f40, f38, f29, f58, f10, f6, f60, f56, f39, f49, f57, f15, f0, f61, f44, f4, f27, f46, f62, f8, f55, f45, f32, f5, f48, f28, f53, f34, f36, f16, f64, f66, f30, f18, f21, f37, f43, f12, f52, f23, f59, f13, f2, f42, f14, f20, f47, f24, f65, f50, f41, f9, f1, f26, f22, f19, f51, f33, f31, f54, f25, f7, f3};
static const step_fn JUNKTAB[NJUNK] = {g0, g1, g2, g3, g4, g5, g6, g7, g8, g9, g10, g11, g12, g13, g14, g15, g16, g17, g18, g19, g20, g21, g22, g23, g24, g25, g26, g27, g28, g29, g30, g31};

static volatile uint32_t gate;

static int check(const uint8_t *in, uint32_t n) {
    uint32_t s = SEED, j = 0;
    for (uint32_t i = 0; i < n; i++) {
        uint32_t k = ((SEL_ENC[i] ^ mk(i + 256)) & 0xFF) % NTAB;
        s = TABLE[k](s, in[i], i);
        if (gate) s = JUNKTAB[gate % NJUNK](s, in[i], i);
        if (i % STRIDE == STRIDE - 1 || i + 1 == n) {
            if (s != (EXP_ENC[j] ^ mk(j))) return 0;
            j++;
        }
    }
    return 1;
}

static void print(const char *p) {
    uint32_t len = 0, w;
    while (p[len]) len++;
    iovec_t v = { p, len };
    fd_write(1, &v, 1, &w);
}

static uint8_t inbuf[128];

__attribute__((export_name("_start")))
void _start(void) {
    print("flag> ");
    iovec_t v = { inbuf, sizeof inbuf - 1 };
    uint32_t nread = 0;
    if (fd_read(0, &v, 1, &nread)) proc_exit(2);

    uint32_t n = nread;
    while (n && (inbuf[n - 1] == '\n' || inbuf[n - 1] == '\r')) n--;

    if (n == FLAG_LEN && check(inbuf, n)) {
        print("correct!\n");
        proc_exit(0);
    }
    print("nope.\n");
    proc_exit(1);
}
