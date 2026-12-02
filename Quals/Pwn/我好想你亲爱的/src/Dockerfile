FROM ubuntu:24.04

RUN apt-get update && \
    apt-get install -y --no-install-recommends socat && \
    rm -rf /var/lib/apt/lists/* && \
    useradd -m -s /usr/sbin/nologin ctf

WORKDIR /home/ctf
COPY chall ./chall
COPY entrypoint.sh /entrypoint.sh

RUN chmod 755 ./chall /entrypoint.sh

EXPOSE 1337

ENTRYPOINT ["/entrypoint.sh"]
