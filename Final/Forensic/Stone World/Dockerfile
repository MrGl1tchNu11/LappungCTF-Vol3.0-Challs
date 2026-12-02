FROM python:3.10-alpine

# Install socat to handle TCP connections
RUN apk add --no-cache socat

# Create a non-root user to run the challenge securely
RUN adduser -D ctfuser

WORKDIR /app
COPY chall.py /app/chall.py
COPY flag.txt /app/flag.txt

# Ensure script is executable and owned by the non-root user
RUN chown -R ctfuser:ctfuser /app && chmod +x /app/chall.py

USER ctfuser

# Expose the port the challenge will run on
EXPOSE 1337

# Run socat.
# TCP-LISTEN:1337 - listen on port 1337
# reuseaddr - allow the port to be reused immediately
# fork - spawn a new process for every connecting user
# EXEC:"python3 -u chall.py" - run the script. The -u flag forces Python to not buffer output!
CMD ["socat", "TCP-LISTEN:1337,reuseaddr,fork", "EXEC:\"python3 -u chall.py\""]
