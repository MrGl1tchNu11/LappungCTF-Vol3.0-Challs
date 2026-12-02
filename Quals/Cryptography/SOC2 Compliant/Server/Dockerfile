FROM python:3.11-slim

RUN apt-get update && \
    apt-get install -y socat && \
    rm -rf /var/lib/apt/lists/*

RUN useradd -d /home/ctf/ -m -p ctf -s /bin/bash ctf
RUN echo "5y4t:5y4t" | chpasswd

WORKDIR /home/ctf

COPY server.py .
COPY secret.py .

RUN chown -R root:root /home/ctf && \
    chmod -R 555 /home/ctf

USER 5y4t

EXPOSE 1337
CMD ["socat", "TCP-LISTEN:1337,reuseaddr,fork", "EXEC:'python3 -u server.py',pty,stderr,echo=0"]