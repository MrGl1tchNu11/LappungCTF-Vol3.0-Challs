#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define MAX_NOTE 14
#define CHUNK_SZ 0x78

static char *notes[MAX_NOTE];

static long read_long(void) {
    char buf[32];
    if (!fgets(buf, sizeof(buf), stdin)) exit(0);
    return strtol(buf, NULL, 10);
}

static void menu(void) {
    puts("============================");
    puts("     yunx1ao. Noto Appto    ");
    puts("============================");
    puts("1) new");
    puts("2) delete");
    puts("3) edit");
    printf("> ");
}

static void new_note(void) {
    int idx = -1;
    for (int i = 0; i < MAX_NOTE; i++) {
        if (notes[i] == NULL) {
            idx = i;
            break;
        }
    }
    if (idx < 0) {
        puts("note table full");
        return;
    }

    notes[idx] = malloc(CHUNK_SZ);
    if (!notes[idx]) {
        puts("alloc failed");
        return;
    }

    printf("length> ");
    long len = read_long();
    if (len < 0 || (size_t)len > CHUNK_SZ) {
        puts("invalid length");
        free(notes[idx]);
        notes[idx] = NULL;
        return;
    }

    printf("data> ");
    printf("content: %s\n", notes[idx]);
    ssize_t n = read(0, notes[idx], (size_t)len);
    if (n < 0) n = 0;

    printf("created note %d\n", idx);
}

static void delete_note(void) {
    printf("index> ");
    long idx = read_long();
    if (idx < 0 || idx >= MAX_NOTE || notes[idx] == NULL) {
        puts("invalid index");
        return;
    }

    char *p = notes[idx];
    free(p);
    printf("deleted note %ld\ncontent: %s\n", idx, p);
}

static void edit_note(void) {
    printf("index> ");
    long idx = read_long();
    if (idx < 0 || idx >= MAX_NOTE || notes[idx] == NULL) {
        puts("invalid index");
        return;
    }

    printf("length> ");
    long len = read_long();
    if (len < 0 || (size_t)len > CHUNK_SZ + 0x10) {
        puts("invalid length");
        return;
    }

    printf("data> ");
    printf("content: %s\n", notes[idx]);
    ssize_t n = read(0, notes[idx], (size_t)len);
    if (n < 0) n = 0;
}

int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stdin, NULL, _IONBF, 0);

    while (1) {
        menu();
        long choice = read_long();
        if (choice == 1) new_note();
        else if (choice == 2) delete_note();
        else if (choice == 3) edit_note();
        else { puts("bye"); return 0; }
    }
}
