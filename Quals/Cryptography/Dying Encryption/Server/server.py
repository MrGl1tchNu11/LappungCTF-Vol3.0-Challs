import os 
import sys
from tyvra import TyvraPRNG, TyvraECDSA
from tyvra.utils import hash_message

try:
    FLAG = os.environ['GZ_CTF']
except KeyError:
    FLAG = "LAPPUNGCTF{190b4f34}"
    
    
def menu():
    print("")
    print(" Welcome to the Dying Encryption Demo Server! ")
    print(" Tyvra is a new encryption scheme, inspired by the girl I love. What could possibly go wrong?")
    print("")
    
def main():
    menu()
    
    private_key = int.from_bytes(os.urandom(32), 'big')
    seed = int.from_bytes(os.urandom(32), 'big')
    
    prng = TyvraPRNG(seed)
    ecdsa = TyvraECDSA(private_key, prng)
    
    token = prng.get_random()
    
    print(" Your token is:", hex(token))

    msg_sample = b"Hello Mr.Gl1tchNu11, Welcome Back, Sir"
    r, s = ecdsa.sign(msg_sample)
    print(f" Sample signature for the message: '{msg_sample.decode()}'")
    print(f" r: {hex(r)}")
    print(f" s: {hex(s)}")
    print("\n")
    
    target = b"I_Love_You"
    
    print("Try To Forge a signature for the message: ", target.decode())
    try:
        u_r = int(input("r (hex): "), 16)
        u_s = int(input("s (hex): "), 16)
        
        if ecdsa.verify(target, u_r, u_s):
            print("VALIDD")
            print(FLAG)
        else: 
            print("TETOTT!! Invalid, Try again later :)")
    except ValueError:
        print(" Invalid signature. Please try again.")
        # sys.exit(1)
    except Exception as e:
        print(f" An error occurred: {e}")
        # sys.exit(1)
        
if __name__ == "__main__":
    main()