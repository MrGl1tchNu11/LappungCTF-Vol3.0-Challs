#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-

import sys
import os
import subprocess
import platform

STOCKFISH_PATH = '/usr/games/stockfish'
def read_flag():
    # the entrypoint writes this team's flag (GZCTF_FLAG) here
    try:
        with open('/home/ctf/flag.txt') as f:
            return f.read().strip()
    except IOError:
        return os.environ.get("GZCTF_FLAG", "LappungCTF{test_flag}")

FLAG = read_flag()

class ChessBot:
    def __init__(self):
        self.proc = subprocess.Popen(
            [STOCKFISH_PATH],
            universal_newlines=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT
        )

        self.write("uci")
        self.wait_until("uciok")

        self.write("setoption name Skill Level value 20")
        self.write("isready")
        self.wait_until("readyok")

    def write(self, cmd):
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()

    def wait_until(self, keyword):
        while True:
            l = self.proc.stdout.readline().strip()
            if keyword in l:
                return

    def show_board(self, history):
        self.write("position startpos moves " + " ".join(history))
        self.write("d")

        print("")

        while True:
            l = self.proc.stdout.readline().strip("\r\n")
            print(l)
            if "Checkers:" in l:
                break

        print("")

    def think(self, history):
        self.write("position startpos moves " + " ".join(history))
        self.write("go depth 15")

        while True:
            l = self.proc.stdout.readline().strip()
            if l.startswith("bestmove"):
                return l.split(" ")[1]


def main():
    print("Version: %s" % sys.version.split()[0])
    print("Defeat me then you will get the flag haha!")
    print("Example input: 'e2e4'\ndont forget use \' btw in your input")

    try:
        bot = ChessBot()
    except Exception as e:
        print("Failed to load engine.")
        return

    history = []

    while 1:
        bot.show_board(history)
        print("Moves so far:", " ".join(history) if history else "None")

        try:
            mv = input("Your move: ").strip()

            if not mv:
                continue

            if len(mv) < 4 or len(mv) > 5:
                print("\nInvalid UCI format.")
                continue

            history.append(mv)
            print("Bot is thinking...")

            reply = bot.think(history)

            if reply == "(none)":
                print("Congratulations! You have defeated me!")
                print("Flag: %s" % FLAG)
                break

            print("Bot plays:", reply)
            print("=" * 40)

            history.append(reply)

        except EOFError:
            print("\nConnection closed.")
            break
        except Exception as e:
            print("\nError processing move.")
            print("=" * 40)


if __name__ == "__main__":
    main()
