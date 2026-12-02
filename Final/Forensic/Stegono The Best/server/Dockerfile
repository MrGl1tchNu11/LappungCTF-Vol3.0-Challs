FROM python:3.12-slim
RUN useradd -m -s /usr/sbin/nologin ctf
WORKDIR /app
COPY server.py questions.json ./
USER ctf
EXPOSE 1337
CMD ["python3", "-u", "server.py"]
