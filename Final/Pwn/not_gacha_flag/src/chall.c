#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>

#define MAX_IN 8

void win(void)
{
    char buf[256];
    int fd = open("./flag.txt", O_RDONLY);
    if (fd < 0) {
        puts("flag.txt not found (admin error)");
        exit(1);
    }
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    if (n > 0) {
        buf[n] = '\0';
        printf(">> you actually beat the gacha! here: %s\n", buf);
    } else {
        puts("flag.txt is empty (admin error)");
    }
    close(fd);
    exit(0);
}

long gacha(void)
{
    unsigned char raw[8];
    unsigned long val = 0;

    int fd = open("/dev/urandom", O_RDONLY);
    if (fd < 0) {
        puts("urandom unavailable");
        exit(1);
    }

    close(fd);

    memcpy(&val, raw, sizeof(val));
    return (long)(val & 0x7fffffffffffffffUL);
}

void banner(void)
{
    puts("==============================================");
    puts("        NOT A GACHA SIMULATOR v0.99b          ");
    puts("==============================================");
    puts("Rules: input 8 numbers. If your 'your score'");
    puts("matches the jackpot score, the flag is yours.");
    puts("----------------------------------------------");
}

void play(void)
{
    int nums[MAX_IN];

    printf("[?] enter your %d lucky numbers:\n", MAX_IN);
    for (int i = 0; i < MAX_IN; i++) {
        printf("[%d/%d] > ", i + 1, MAX_IN);
        /* bug: 8-byte double writes into a 4-byte int array -> overflow */
        scanf("%lf", (double *)nums + i);
    }

    unsigned long luck = 0;
    int count = 0;
    for (int i = 0; i < MAX_IN / 2; i++) {
        luck += ((unsigned long *)nums)[i];
        count++;
    }
    if (count)
        luck /= count;

    long roll = gacha();

    printf("[*] your score : %ld\n", luck);
    printf("[*] jackpot score : %ld\n", roll);

    if ((long)luck == roll) {
        puts("[!] jackpot?! IMPOSSIBLE...");
        win();
    }
}

int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);

    while (1) {
        banner();
        play();
    }
}
