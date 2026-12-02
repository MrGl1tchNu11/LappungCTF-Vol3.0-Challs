FROM ubuntu:24.04

RUN apt-get update && apt-get install -y \
    socat \
    libseccomp2 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m ctf

WORKDIR /home/ctf

COPY chall .
COPY run.sh .
COPY entrypoint.sh /entrypoint.sh

RUN chmod +x chall run.sh /entrypoint.sh

EXPOSE 9999

ENTRYPOINT ["/entrypoint.sh"]
