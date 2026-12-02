import json
import os
import re
import signal
import sys
from pathlib import Path

data = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))

FLAG = os.environ.get("GZCTF_FLAG", "").strip()

R, G, Y, C, B, X = "\033[91m", "\033[92m", "\033[93m", "\033[96m", "\033[1m", "\033[0m"


def norm(s):
    return re.sub(r"\s+", "_", str(s).strip().lower())


def get_answer(q):
    a = q["answer"]
    if a.startswith("@"):
        return data.get(a[1:], "")
    return a


def main():
    sys.stdin.reconfigure(errors="ignore")
    signal.alarm(300)

    if not FLAG:
        print(f"{B}{R}[!] The Flag didn't set, please contact support Admin{X}", flush=True)
        return

    title = data.get("challenge_title", "Challenge")
    print(f"{B}{C}WELCOME! to LappungCTF vol 3.0 ({title}) {X}{B}{R}*MIND THE MALWARE!!!*{X}")
    print()

    for i, q in enumerate(data["questions"], 1):
        print(f"{B}{Y}[{i}]{X}")
        print(q["question"])
        try:
            line = input(f"{C}> {X}")
        except EOFError:
            return
        if norm(line) != norm(get_answer(q)):
            print(f"{R}wrong{X}")
            return
        print(f"{G}correct!{X}")
        print()

    print(f"{B}{G}=== ALL CORRECT ==={X}")
    print(f"{B}FLAG: {X}{G}{FLAG}{X}", flush=True)


main()
