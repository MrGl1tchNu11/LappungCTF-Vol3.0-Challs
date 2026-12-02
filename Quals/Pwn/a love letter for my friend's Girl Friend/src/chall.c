#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

void setup() {
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);
}

void spanduk() {
    printf("=============================================================");
    printf("\n   Makes Your Friend's Girl Friend Fall in Love With You   \n");
    printf("=============================================================");
    printf("\n                      (〃￣︶￣)人(￣︶￣〃)                  \n");
    printf("\nNOTE *DON'T LET YOUR FRIEND KNOW THIS 🤫\n");
}

void Write_Text_for_Your_Friends_GF() {
    char buf[128];

    printf("😘 FLIRT WORDS: %p\n", buf);
    printf("[?] CONFESS TO YOUR FRIEND'S GIRL FRIEND'S >> ");
    read(0, buf, 127);

    buf[126] = '\0';
    printf(buf);
    printf("\n\n");

    printf("[!] COME ON MORE CONFESSIONS >> ");
    read(0, buf, 256);
}

int main() {
    setup();
    spanduk();
    Write_Text_for_Your_Friends_GF();
    return 0;
