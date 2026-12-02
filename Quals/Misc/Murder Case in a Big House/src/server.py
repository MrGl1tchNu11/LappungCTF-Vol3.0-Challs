import os
import socket
import sys
import threading

HOST = '0.0.0.0'
PORT = 1337

FLAG = os.environ.pop("GZCTF_FLAG", "").strip()


def recv_line(conn):
    data = conn.recv(1024)
    if not data:
        raise ConnectionError("client disconnected")
    return data.decode(errors="ignore").strip()


def handle_client(conn, addr):
    print(f"[+] Koneksi diterima dari {addr}", flush=True)
    conn.settimeout(60)
    temp = 2

    try:
        while temp > 0:
            conn.sendall(b"=== Brangkas Yang ditinggalkan Pelaku ===\n")
            conn.sendall(b"Sistem terkunci. Masukkan data verifikasi dari peta.\n")
            conn.sendall(b"Masukan koordinat dan kode pada kotak hasil koordinat\n\n")

            conn.sendall(b"Masukkan Koordinat X: ")
            x_input = recv_line(conn)

            conn.sendall(b"Masukkan Koordinat Y: ")
            y_input = recv_line(conn)

            conn.sendall(b"Masukkan Kode Kotak: ")
            code_input = recv_line(conn).upper()

            if x_input == "24" and y_input == "18" and code_input == "X9Q":
                success_msg = f"\n[!] AKSES DITERIMA! Brankas Terbuka.\n[!] FLAG: {FLAG}\n"
                conn.sendall(success_msg.encode())
                print(f"[!] {addr} berhasil mendapatkan flag!", flush=True)
                return

            conn.sendall(b"\n[X] AKSES DITOLAK!\n")
            print(f"[X] {addr} gagal login (Input: X={x_input}, Y={y_input}, Code={code_input})", flush=True)

            temp -= 1
            if temp > 0:
                conn.sendall(f"[i] Sisa percobaan: {temp}\n\n".encode())
            else:
                conn.sendall(b"[!] Kesempatan habis. Koneksi diputus.\n")

    except Exception as e:
        print(f"[-] Error dari {addr}: {e}", flush=True)
    finally:
        conn.close()


def start_server():
    if not FLAG:
        print("[!] GZCTF_FLAG kosong, server tidak dijalankan.", file=sys.stderr, flush=True)
        sys.exit(1)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server.bind((HOST, PORT))
    server.listen(5)

    print(f"[*] Vault Server berjalan di {HOST}:{PORT}", flush=True)
    print("[*] Menunggu koneksi...", flush=True)

    while True:
        conn, addr = server.accept()
        client_thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        client_thread.start()


if __name__ == "__main__":
    start_server()
