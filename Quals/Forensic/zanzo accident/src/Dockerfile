FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends socat \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m ctf

ENV PYTHONUNBUFFERED=1

WORKDIR /app
COPY server.py questions.json ./

USER ctf
EXPOSE 9999

CMD ["socat", "TCP-LISTEN:9999,reuseaddr,fork", "EXEC:python3 /app/server.py,stderr"]