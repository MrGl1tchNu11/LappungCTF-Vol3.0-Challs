"""Question service (Quals template): answer every question in questions.json, then get
this team's flag (GZCTF_FLAG, injected per team by GZCTF)."""
import json
import os
import socketserver
import sys

FLAG = os.environ.pop("GZCTF_FLAG", "").strip()
with open(os.path.join(os.path.dirname(__file__), "questions.json"), encoding="utf-8") as f:
    DATA = json.load(f)
TITLE = DATA.get("challenge_title", "Challenge")
QUESTIONS = DATA["questions"]


def norm(text):
    # free-text answers: case and spacing do not matter
    return " ".join(text.split()).casefold()


class Handler(socketserver.StreamRequestHandler):
    timeout = 300  # seconds without input before the connection is dropped

    def say(self, text):
        self.wfile.write(text.encode())

    def handle(self):
        try:
            self.say(f"=== {TITLE} ===\n")
            self.say(f"Answer all {len(QUESTIONS)} questions.\n\n")
            for q in QUESTIONS:
                while True:
                    self.say(f"[{q['id']}/{len(QUESTIONS)}] {q['question']}\n> ")
                    line = self.rfile.readline(512)
                    if not line:
                        return
                    if norm(line.decode(errors="ignore")) == norm(q["answer"]):
                        self.say("Correct!\n\n")
                        break
                    self.say("Wrong, try again.\n\n")
            self.say(f"All correct!\nFLAG: {FLAG}\n")
        except OSError:
            pass  # client left or timed out


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    if not FLAG:
        sys.exit("GZCTF_FLAG is empty, not starting")
    Server(("0.0.0.0", 1337), Handler).serve_forever()
