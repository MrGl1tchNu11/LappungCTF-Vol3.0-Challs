FROM ubuntu:25.10 AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY chall.c .

RUN gcc -o chall chall.c \
    -fstack-protector-strong \
    -pie -fPIE \
    -Wl,-z,relro,-z,now

FROM ubuntu:25.10

RUN apt-get update && apt-get install -y --no-install-recommends \
    socat \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -s /bin/false ctf

WORKDIR /home/ctf
COPY --from=builder /build/chall .
COPY readme.md readmepls
COPY entrypoint.sh /entrypoint.sh
RUN cp /lib/x86_64-linux-gnu/libc.so.6 ./libc.so.6 \
    && cp /lib64/ld-linux-x86-64.so.2 ./ld-linux-x86-64.so.2 \
    && chown -R ctf:ctf /home/ctf \
    && chmod 755 chall /entrypoint.sh

EXPOSE 9999

ENTRYPOINT ["/entrypoint.sh"]
