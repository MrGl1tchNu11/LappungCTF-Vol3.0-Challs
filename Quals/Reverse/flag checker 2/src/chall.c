#include <stdio.h>
#include <string.h>

static const unsigned char enc[] = {
    0x7b, 0x57, 0x45, 0x44, 0x46, 0x5c, 0x56, 0x73, 0x6b, 0x78, 0x46, 0x54, 0x08,
    0x48, 0x0a, 0x67, 0x06, 0x45, 0x6a, 0x43, 0x07, 0x40, 0x5c, 0x6f, 0x4a, 0x4e,
    0x62, 0x5a, 0x0b, 0x48, 0x66, 0x41, 0x07, 0x43, 0x48
};


int check(const char *input) {
    size_t n = sizeof(enc);
    if (strlen(input) != n)
        return 0;
    for (size_t i = 0; i < n; i++) {
        unsigned char c = (unsigned char)input[i] ^ 0x37 ^ (i & 0xf);
        if (c != enc[i])
            return 0;
    }
    return 1;
}

int main(void) {
    char buf[128];
    printf("flag> ");
    fflush(stdout);
    if (!fgets(buf, sizeof(buf), stdin))
        return 1;
    buf[strcspn(buf, "\n")] = 0;

    if (check(buf))
        puts("correct!");
    else
        puts("nope.");
    return 0;
}
