#include <stdio.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>

void init() {
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);
    setvbuf(stdin, NULL, _IONBF, 0);
}

void win(char *a, long arg1, long arg2, long arg3, long arg4, char *arg5) {
    if (arg1 == 0xdeadbeef && 
        arg2 == 0xcafebabe &&
        arg3 == 0xbabecafe &&
        arg4 == 0xbeefdead &&
        strcmp(arg5, "ezzzkann") == 0) { 
            execve(a,0,0); 
        }
}

void vuln() {
    char buf[0x10];
    read(0, buf, 0x1000);
}

int main() {
    init();
    vuln();
    return 0;
}
