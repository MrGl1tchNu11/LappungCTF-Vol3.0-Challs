#define _GNU_SOURCE
#include <dlfcn.h>
#include <link.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <time.h>

extern char **environ;
int main(void);

static int find_ld(struct dl_phdr_info *info, size_t size, void *out) {
    (void)size;

    if (strstr(info->dlpi_name, "ld-linux") != NULL) {
        *(void **)out = (void *)info->dlpi_addr;
        return 1;
    }

    return 0;
}

static void *get_ld_base(void) {
    void *base = NULL;
    dl_iterate_phdr(find_ld, &base);
    return base;
}

static uintptr_t read_canary(void) {
    uintptr_t canary;

    __asm__ volatile ("movq %%fs:0x28, %0" : "=r"(canary));

    return canary;
}

static uintptr_t make_junk(void) {
    uint64_t r = ((uint64_t)(unsigned)rand() << 32)
               | (uint64_t)(unsigned)rand();

    return 0xdead000000000000ULL | (r & 0x0000ffffffffffffULL);
}

static void init(void) {
    setbuf(stdin, NULL);
    setbuf(stdout, NULL);
    setbuf(stderr, NULL);
}

static void gacha(void *heap_chunk, uintptr_t startup_ret) {
    int stack_marker = 0;
    uintptr_t candidates[13];
    size_t count = 0;
    void *ld_base = get_ld_base();

#define GACHA(value)                \
    do {                                     \
        uintptr_t v = (uintptr_t)(value);    \
        if (v != 0)                          \
            candidates[count++] = v;         \
    } while (0)

    GACHA((void *)main);                            
    GACHA((void *)init);                           
    GACHA((void *)puts);                           
    GACHA((void *)printf);                        
    GACHA(&stdout);                                
    GACHA(&stack_marker);                         
    GACHA(environ);                                 
    GACHA(heap_chunk);                             
    GACHA(getauxval(AT_SYSINFO_EHDR));              
    GACHA(ld_base);                                
    GACHA(read_canary());                           
    GACHA(dlsym(RTLD_DEFAULT, "__libc_start_main"));
    GACHA(startup_ret);                            

#undef GACHA

    uintptr_t result;

    if (rand() % 100 < 90)
        result = make_junk();
    else
        result = candidates[rand() % count];

    printf("Gacha result: 0x%016lx\n", (unsigned long)result);
}

__attribute__((noinline))
static void shoot(void) {
    char buf[0x100];

    printf("shoot: ");
    fgets(buf, 0x1000, stdin); 
    puts("done");
}

int main(void) {
    uintptr_t startup_ret =
        (uintptr_t)__builtin_return_address(0);

    int choice;
    void *heap_chunk = malloc(0x40);

    init();
    srand((unsigned)time(NULL));

    if (heap_chunk == NULL) {
        puts("malloc failed");
        return 1;
    }

    while (1) {
        puts("\nAction Roullete.");
        puts("1. Gacha");
        puts("2. shoot");
        printf("> ");

        if (scanf("%d", &choice) != 1)
            break;

        int ch;
        while ((ch = getchar()) != '\n' && ch != EOF) {}

        if (choice == 1) {
            gacha(heap_chunk, startup_ret);
        } else if (choice == 2) {
            shoot();
        } else {
            puts("invalid action");
            break;
        }
    }

    free(heap_chunk);
    return 0;
}
