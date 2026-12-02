import os 
import time
import random
from secret import spinner, boot_chall, FLAG, menu, clearTerminal

BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"
CYAN = "\033[96m"

P = 0xFFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7EDEE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3BE39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6955817183995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF
G = 0x2

class EntropySessionGuard:
    def __init__(self):
        seed = int.from_bytes(os.urandom(16), 'big')
        self.prng = random.Random(seed)
        
    def get_telemetry_buffer(self):
        return [self.prng.getrandbits(32) for _ in range(624)]
    
    def get_zkp(self):
        return self.prng.getrandbits(32)
    
def main():
    x = int.from_bytes(os.urandom(32), 'big') % (P - 1)
    Y = pow(G, x, P)
    
    guard = EntropySessionGuard()
    boot_chall()
    clearTerminal()
    menu("main")
    print(f">> Public Key DEBUG: {GREEN}{hex(Y)} {RESET}<<")
    while True:    
        print("")
        print(f"{BLUE}| {YELLOW}1 {BLUE}| {RESET}Run Entropy Telemetry Diagnostics (Audit Log)")
        print(f"{BLUE}| {YELLOW}2 {BLUE}| {RESET}Initiate Zero-Knowledge Authentication")
        print(f"{BLUE}| {YELLOW}3 {BLUE}| {RESET}Exit")
        choice = input("\nSelect action: ").strip()
        
        if choice == '1':
            spinner("Harvesting last 624 entropy cycles from PRNG buffer...", 5.0)
            
            buffer = guard.get_telemetry_buffer()
            hex_buffer = [f"{val:08x}" for val in buffer]
            
            print(f"\n>> Diagnostic Data: {' '.join(hex_buffer)}")
            print(f"\nEntropy health check: {BOLD}{GREEN}PASSED. {RESET}Buffer synchronized.\n\n\n")
        
        elif choice == '2':
            success = True
            clearTerminal()
            menu("auth")
            for round_sum in range(1, 4):
                print(f">> Round {round_sum}/3 << ")
                try:
                    R_hex = input(f"{BOLD}{YELLOW}[ < ] Send your Commitment (R in hex): ").strip()
                    R = int(R_hex, 16)
                    if R <= 0 or R >= P:
                        print(f"{BOLD}{RED}[ ! ] Invalid commitment bounds {BOLD}{RED}[ ! ]")
                        success = False
                        break
                        
                    c = guard.get_zkp()
                    print(f"{BOLD}{BLUE}[ > ] Server Challenge (c): {hex(c)}")
                    
                    s_hex = input(f"{BOLD}{YELLOW}[ < ] Send your Response (s in hex): ").strip()
                    s = int(s_hex, 16)
                    
                    lhs = pow(G, s, P)
                    rhs = (R * pow(Y, c, P)) % P
                    
                    if lhs != rhs:
                        print(f"{BOLD}{RED}[ ! ] {RESET}Proof mismatch! Access denied. {BOLD}{RED}[ ! ]")
                        time.sleep(1)
                        clearTerminal()
                        success = False
                        break
                    print(f"{BOLD}{BLUE}Round Verified!")
                    
                except ValueError:
                    print("{BOLD}{RED}[ ! ] {RESET}Error: Hex value expected. {BOLD}{RED}[ ! ] {RESET}")
                    success = False
                    break
                
            if success:
                print(f"{BOLD}{GREEN}ACCESS GRANTED! {RESET}Welcome {RED}Admin. {RESET}")
                print(f"Your Flag: {FLAG}")
                return

        elif choice == '3':
            print("Goodbye.")
            return
        else:
            print(f"{BOLD}{RED}[ ! ] {RESET}Invalid option. {BOLD}{RED}[ ! ] {RESET}")
            
if __name__ == "__main__":
    main()