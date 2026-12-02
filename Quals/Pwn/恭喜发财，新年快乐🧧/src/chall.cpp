#include <iostream>
#include <seccomp.h>
#include <string>
#include <cstddef>

void setup_seccomp()
{
    scmp_filter_ctx ctx = seccomp_init(SCMP_ACT_ALLOW);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(execve), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(execveat), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fork), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(clone), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(clone3), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(vfork), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(open), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(openat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(openat2), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(name_to_handle_at), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(open_by_handle_at), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(read), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(preadv), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(readv), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pread64), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(preadv2), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(write), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(writev), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pwrite64), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pwritev2), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pwritev), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(sendfile), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(socket), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(connect), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(sendto), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(sendmmsg), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(sendmsg), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(process_vm_readv), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(ptrace), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(process_vm_writev), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(io_uring_enter), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(io_uring_setup), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(io_uring_register), 0);

    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(exit_group), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mprotect), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pkey_mprotect), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pkey_alloc), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(pkey_free), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(nanosleep), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(brk), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(clock_nanosleep), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fstat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(futex), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(alarm), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(dup2), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(dup), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fcntl64), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(syscall), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(dup3), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(ioctl), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(chmod), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fchmod), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fchmodat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(chown), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fchown), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(fchownat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(sysinfo), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(newfstatat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(madvise), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mkdir), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mkdirat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mknod), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mmap), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mmap2), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mknodat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(uname), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(vmsplice), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(copy_file_range), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(mremap), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(shmat), 0);
    seccomp_rule_add(ctx, SCMP_ACT_KILL, SCMP_SYS(shmget), 0);

    seccomp_attr_set(ctx, SCMP_FLTATR_ACT_BADARCH, SCMP_ACT_KILL);
    seccomp_load(ctx);
    seccomp_release(ctx);
};

__attribute__((naked, used, noinline)) void init()
{
    asm volatile("pop %rax; ret; syscall; ret");
}

struct Hongbao
{
    char message[0x40];
    char greeting[8];
};

static int hongbao_count = 0;
static char choice[8];

static bool read_line(char *dst, std::size_t cap)
{
    if (cap == 0)
        return false;
    std::size_t n = 0;
    char ch;
    while (std::cin.get(ch))
    {
        if (ch == '\n')
            break;
        if (n + 1 < cap)
            dst[n++] = ch;
    }
    if (!std::cin && std::cin.eof())
        return false;
    dst[n] = '\0';
    return true;
}

static int read_index()
{
    std::cout << "红包编号：" << std::flush;
    std::string line;
    if (!std::getline(std::cin, line))
        return -1000;
    try
    {
        std::size_t parsed = 0;
        long value = std::stol(line, &parsed, 10);
        if (parsed != line.size() || value < -32 || value > 64)
            return -1000;
        return static_cast<int>(value);
    }
    catch (...)
    {
        return -1000;
    }
}

static void create_hongbao(Hongbao *hongbaos)
{
    int i = read_index();
    if (i < 0 || i >= 7 || i != hongbao_count)
    {
        std::cout << "无效的红包编号\n"
                  << std::flush;
        return;
    }
    std::cout << "祝福：" << std::flush;
    if (!read_line(hongbaos[i].greeting, sizeof(hongbaos[i].greeting)))
        return;
    std::cout << "贺词：" << std::flush;
    if (!read_line(hongbaos[i].message, sizeof(hongbaos[i].message)))
        return;
    ++hongbao_count;
    std::cout << "红包已收好！\n"
              << std::flush;
}

static void open_hongbao(Hongbao *hongbaos)
{
    int i = read_index();
    if (i < 0 || i >= 7)
    {
        std::cout << "无效的红包编号\n"
                  << std::flush;
        return;
    }
    if (i >= hongbao_count)
    {
        std::cout << "这里还没有红包\n"
                  << std::flush;
        return;
    }
    std::cout << "[ " << std::flush;
    std::cout << hongbaos[i].greeting << " ]\n" << std::flush;
    std::cout.write(hongbaos[i].message, sizeof(hongbaos[i].message)).flush();
    std::cout << "\n" << std::flush;
}

static void edit_greeting(Hongbao *hongbaos)
{
    int i = read_index();
    if (i < 0 || i >= 7)
    {
        std::cout << "无效的红包编号\n"
                  << std::flush;
        return;
    }
    if (i >= hongbao_count)
    {
        std::cout << "这里还没有红包\n"
                  << std::flush;
        return;
    }
    std::cout << "祝福：" << std::flush;
    std::cin.read(hongbaos[i].greeting, sizeof(hongbaos[i].greeting) + 1);
    if (std::cin.gcount() != static_cast<std::streamsize>(sizeof(hongbaos[i].greeting) + 1))
        return;
    char newline;
    if (!std::cin.get(newline) || newline != '\n')
        return;
    std::cout << "祝福已更新\n"
              << std::flush;
}

static void edit_hongbao(Hongbao *hongbaos)
{
    int i = read_index();
    if (i < 0 || i >= 7 || i >= hongbao_count)
    {
        std::cout << "无效的红包编号\n"
                  << std::flush;
        return;
    }
    char field[8];
    std::cout << "字段（祝福/贺词）：" << std::flush;
    if (!read_line(field, sizeof(field)))
        return;
    const std::string kind(field);
    char *dst;
    if (kind == "祝福")
        dst = hongbaos[i].greeting;
    else if (kind == "贺词")
        dst = hongbaos[i].message;
    else
    {
        std::cout << "字段无效\n"
                  << std::flush;
        return;
    }
    std::cout << "请输入新内容：" << std::flush;
    if (kind == "祝福")
    {
        if (!read_line(dst, sizeof(hongbaos[i].greeting)))
            return;
    }
    else
    {
        std::cin.read(dst, 0x500);
        if (std::cin.gcount() != 0x500)
            return;
    }
    std::cout << "贺词已更新\n"
              << std::flush;
}

int main()
{
    Hongbao hongbaos[7]{};

    std::cout << "==============================\n"
              << std::flush;
    std::cout << "=      🥳🥳新年快乐🧧🎇      =\n"
              << std::flush;
    std::cout << "==============================\n"
              << std::flush;

    for (;;)
    {
        std::cout << "1. 送出红包\n2. 查看红包\n3. 修改祝福\n4. 修改贺词\n5. 退出\n> " << std::flush;
        if (!read_line(choice, sizeof(choice)))
        {
            setup_seccomp();
            return 0;
        }
        switch (choice[0])
        {
        case '1':
            create_hongbao(hongbaos);
            break;
        case '2':
            open_hongbao(hongbaos);
            break;
        case '3':
            edit_greeting(hongbaos);
            break;
        case '4':
            edit_hongbao(hongbaos);
            break;
        case '5':
            std::cout << "收下红包，恭喜发财！\n"
                      << std::flush;
            setup_seccomp();
            return 0;
        default:
            std::cout << "无效选项\n"
                      << std::flush;
            break;
        }
    }
}
