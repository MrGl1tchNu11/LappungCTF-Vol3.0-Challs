import time
import random
import sys
import os

BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"
CYAN = "\033[96m"

FLAG = os.getenv("GZ_FLAG", "LappungCTF{DEADBEEF}")

def spinner(task_name, duration):
    spinner = ['|', '/', '-', '\\']
    end_time = time.time() + duration
    idx = 0
    
    while time.time() < end_time:
        sys.stdout.write(f"\r[{YELLOW}{spinner[idx % len(spinner)]}{RESET}] {task_name}...")
        sys.stdout.flush()
        time.sleep(0.1)
        idx += 1
        
    sys.stdout.write(f"\r[{GREEN} OK {RESET}] {task_name}... Done!      \n")
    sys.stdout.flush()

def boot_chall():
    print("\033[2J\033[H", end="", flush=True)
    
    boot_sequence = [
        ("text", f"[{GREEN} OK {RESET}] Reached target Basic System."),
        ("load", "Starting Kernel Logging Service"),
        ("text", f"[{GREEN} OK {RESET}] Mounting Virtual File System..."),
        ("text", f"[{GREEN} OK {RESET}] Initializing WSL Network Bridge..."),    
        ("progress", "Starting Cryptography Subsystem"), 
        ("text", f"[{YELLOW}WARN{RESET}] Entropy pool is low. Generating random seed..."),
        ("text", f"[{GREEN} OK {RESET}] Generated /dev/urandom seed."),
        ("load", "Loading Zero-Knowledge Proof Modules"),
        ("progress", "Establishing secure socket to weartime.my.id"), 
        ("text", f"[{GREEN} OK {RESET}] Reached target CTF Environment Ready.")
    ]

    for action_type, content in boot_sequence:
        if action_type == "text":
            print(content, flush=True)
            time.sleep(random.uniform(0.1, 0.4))
        elif action_type == "load":
            load_time = random.uniform(1.0, 2.5)
            spinner(content, duration=load_time)
        elif action_type == "progress": 
            load_time = random.uniform(1.0, 3.0) 
            progress_bar(content, duration=load_time)
            
    time.sleep(1)

def progress_bar(task_name, duration=1.0, total_steps=20):
    sys.stdout.write(f"{CYAN}Starting {task_name}...{RESET}\n")
    step_delay = duration / total_steps
    
    for i in range(total_steps + 1):
        percent = int((i / total_steps) * 100)
        
        bar_fill = '█' * i
        bar_empty = ' ' * (total_steps - i)
        
        sys.stdout.write(f"\r[{GREEN}{bar_fill}{bar_empty}{RESET}] {percent}%")
        sys.stdout.flush()
        
        time.sleep(step_delay)
        
    sys.stdout.write("\n") 
    
def menu(type):
    if type == "main":
        print(fr"""
    {BOLD}{RED}  ██████  ▄████▄   ██░ ██  ███▄    █  ▒█████   ██▀███   ██▀███      ██▓███   ▒█████   ██▀███  ▄▄▄█████▓ ▄▄▄       ██▓    
    {BOLD}{RED}▒██    ▒ ▒██▀ ▀█  ▓██░ ██▒ ██ ▀█   █ ▒██▒  ██▒▓██ ▒ ██▒▓██ ▒ ██▒   ▓██░  ██▒▒██▒  ██▒▓██ ▒ ██▒▓  ██▒ ▓▒▒████▄    ▓██▒    
    {BOLD}{RED}░ ▓██▄   ▒▓█    ▄ ▒██▀▀██░▓██  ▀█ ██▒▒██░  ██▒▓██ ░▄█ ▒▓██ ░▄█ ▒   ▓██░ ██▓▒▒██░  ██▒▓██ ░▄█ ▒▒ ▓██░ ▒░▒██  ▀█▄  ▒██░    
    {BOLD}{RED}  ▒   ██▒▒▓▓▄ ▄██▒░▓█ ░██ ▓██▒  ▐▌██▒▒██   ██░▒██▀▀█▄  ▒██▀▀█▄     ▒██▄█▓▒ ▒▒██   ██░▒██▀▀█▄  ░ ▓██▓ ░ ░██▄▄▄▄██ ▒██░    
    {BOLD}{RED}▒██████▒▒▒ ▓███▀ ░░▓█▒░██▓▒██░   ▓██░░ ████▓▒░░██▓ ▒██▒░██▓ ▒██▒   ▒██▒ ░  ░░ ████▓▒░░██▓ ▒██▒  ▒██▒ ░  ▓█   ▓██▒░██████▒
    {BOLD}{RED}▒ ▒▓▒ ▒ ░░ ░▒ ▒  ░ ▒ ░░▒░▒░ ▒░   ▒ ▒ ░ ▒░▒░▒░ ░ ▒▓ ░▒▓░░ ▒▓ ░▒▓░   ▒▓▒░ ░  ░░ ▒░▒░▒░ ░ ▒▓ ░▒▓░  ▒ ░░    ▒▒   ▓▒█░░ ▒░▓  ░
    {BOLD}{RED}░ ░▒  ░ ░  ░  ▒    ▒ ░▒░ ░░ ░░   ░ ▒░  ░ ▒ ▒░   ░▒ ░ ▒░  ░▒ ░ ▒░   ░▒ ░       ░ ▒ ▒░   ░▒ ░ ▒░    ░      ▒   ▒▒ ░░ ░ ▒  ░
    {BOLD}{RED}░  ░  ░  ░         ░  ░░ ░   ░   ░ ░ ░ ░ ░ ▒    ░░   ░   ░░   ░    ░░       ░ ░ ░ ▒    ░░   ░   ░        ░   ▒     ░ ░   
    {BOLD}{RED}      ░  ░ ░       ░  ░  ░         ░     ░ ░     ░        ░                     ░ ░     ░                    ░  ░    ░  ░
    {BOLD}{RED}         ░                                                                                                               
                {RESET}
                """)
    elif type == "auth":
        print(fr"""
        {BOLD}{GREEN} $$$$$$\              $$\     $$\                            $$\     $$\                     $$\     $$\                     
        {BOLD}{GREEN}$$  __$$\             $$ |    $$ |                           $$ |    \__|                    $$ |    \__|                    
        {BOLD}{GREEN}$$ /  $$ |$$\   $$\ $$$$$$\   $$$$$$$\   $$$$$$\  $$$$$$$\ $$$$$$\   $$\  $$$$$$$\ $$$$$$\ $$$$$$\   $$\  $$$$$$\  $$$$$$$\  
        {BOLD}{GREEN}$$$$$$$$ |$$ |  $$ |\_$$  _|  $$  __$$\ $$  __$$\ $$  __$$\\_$$  _|  $$ |$$  _____|\____$$\\_$$  _|  $$ |$$  __$$\ $$  __$$\ 
        {BOLD}{GREEN}$$  __$$ |$$ |  $$ |  $$ |    $$ |  $$ |$$$$$$$$ |$$ |  $$ | $$ |    $$ |$$ /      $$$$$$$ | $$ |    $$ |$$ /  $$ |$$ |  $$ |
        {BOLD}{GREEN}$$ |  $$ |$$ |  $$ |  $$ |$$\ $$ |  $$ |$$   ____|$$ |  $$ | $$ |$$\ $$ |$$ |     $$  __$$ | $$ |$$\ $$ |$$ |  $$ |$$ |  $$ |
        {BOLD}{GREEN}$$ |  $$ |\$$$$$$  |  \$$$$  |$$ |  $$ |\$$$$$$$\ $$ |  $$ | \$$$$  |$$ |\$$$$$$$\\$$$$$$$ | \$$$$  |$$ |\$$$$$$  |$$ |  $$ |
        {BOLD}{GREEN}\__|  \__| \______/    \____/ \__|  \__| \_______|\__|  \__|  \____/ \__| \_______|\_______|  \____/ \__| \______/ \__|  \__|
        {RESET}
        """)

def clearTerminal():
    print("\033[2J\033[H", end="")