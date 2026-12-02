FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    python2.7 \
    socat \
    stockfish \
    util-linux \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m ctf

WORKDIR /home/ctf

COPY server.py ./chall
COPY entrypoint.sh .

RUN chown root:ctf /home/ctf && \
    chmod 750 /home/ctf && \
    chmod +x chall entrypoint.sh

EXPOSE 1337

ENTRYPOINT ["./entrypoint.sh"]
