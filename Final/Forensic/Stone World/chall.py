import sys

# Unbuffered output is enforced by Docker, but we flush manually just in case
def send(msg):
    print(msg, flush=True)

def ask(prompt, expected_answer):
    send(f"\n{prompt}")
    try:
        # Prompt the user for input
        answer = input("> ").strip()
        if answer == expected_answer:
            send("[+] Correct!")
            return True
        else:
            send("[-] Incorrect. Connection closed.")
            return False
    except EOFError:
        return False

def main():
    try:
        with open("flag.txt", "r") as f:
                FLAG = f.read().strip()
        except FileNotFoundError:
            send("[-] Error: please contact the author.")
            sys.exit(1)

    send("=== Welcome to the Incident Response Terminal ===")
    send("Answer the questions to reconstruct the incident and reveal the flag.\n")

    questions = [
        (
            "1. Which service was exploited to gain initial access? Provide the answer in lowercase (format: service)",
            "smb"
        ),
        (
            "2. What file name was downloaded during the initial access compromise? (format: File_Name.ext)",
            "Tale_042_The_Mountain_Secret.zip"
        ),
        (
            "3. What is the password of the leaked file? (format: as it is)",
            "inheritance"
        ),
        (
            "4. The leaked file contains a list of users and a secret word. What is the secret word? (format: as it is)",
            "StoneW0rld"
        ),
        (
            "5. The attacker performed a password spray using the secret word and successfully compromised multiple accounts. Which users were compromised during this phase? Provide the answer in lowercase and alphabetical order (format: user.abc,user.cde).",
            "ogawa.yuzuriha,oki.taiju"
        ),
        (
            "6. Using one of the compromised user accounts, the attacker gained remote access to WS01. Which service and user was used to achieve this? Provide the answer in lowercase (format: servicename,user.aaa)",
            "winrm,ogawa.yuzuriha"
        ),
        (
            "7. After gaining access, the attacker conducted internal directory service enumeration, identified a path for lateral movement, and changed the password of the target user. Which user account was compromised during this phase? Provide the answer in lowercase. (Format: user)",
            "kohaku"
        ),
        (
            "8. After taking over this account, the attacker found another path for lateral movement by injecting a fake Service Principal Name (SPN) into a highly privileged target. What is the username of the targeted account? Provide the answer in lowercase. (Format: user.aaa)",
            "ishigami.senku"
        ),
        (
            "9. What was the exact fake SPN added to the target user? Provide the answer in lowercase (format: spn/name)",
            "back/door"
        ),
        (
            "10. The attacker successfully cracked the ticket offline and used the compromised privileged account to execute a DCSync attack. Which protocol was used to perform this attack? Provide the answer in lowercase (format: protocol)",
            "drsuapi"
        )
    ]

    for q, a in questions:
        if not ask(q, a):
            sys.exit(0)

    send("\n========================================================")
    send(f"This is exhilarating!:\n{FLAG}")
    send("========================================================\n")

if __name__ == "__main__":
    main()
