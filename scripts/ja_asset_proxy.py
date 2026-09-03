#!/usr/bin/env python3
"""稼働中の docspell restserver(:18369, v0.43.0)の前に立ち、webapp のJS/CSSだけを
日本語ビルド(upstream-0.43 の成果物)に差し替えて配信する逆プロキシ。他は素通し。
使い方: python3 ja_asset_proxy.py <port> <docspell-app.js> <docspell.css>"""
import sys, http.server, urllib.request, urllib.error, socketserver
PORT=int(sys.argv[1]); JS=sys.argv[2]; CSS=sys.argv[3]; UP="http://127.0.0.1:18369"
class H(http.server.BaseHTTPRequestHandler):
    def _serve(self, path, ctype):
        data=open(path,'rb').read(); self.send_response(200); self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(data)
    def _proxy(self):
        body=None
        if 'Content-Length' in self.headers: body=self.rfile.read(int(self.headers['Content-Length']))
        req=urllib.request.Request(UP+self.path, data=body, method=self.command)
        for k,v in self.headers.items():
            if k.lower() not in ('host','accept-encoding','connection'): req.add_header(k,v)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                self.send_response(r.status)
                for k,v in r.getheaders():
                    if k.lower() not in ('transfer-encoding','connection','content-encoding'): self.send_header(k,v)
                data=r.read(); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        except urllib.error.HTTPError as e:
            data=e.read(); self.send_response(e.code)
            for k,v in e.headers.items():
                if k.lower() not in ('transfer-encoding','connection','content-encoding','content-length'): self.send_header(k,v)
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path.endswith('/docspell-app.js'): return self._serve(JS,'application/javascript')
        if self.path.endswith('/docspell.css'): return self._serve(CSS,'text/css')
        return self._proxy()
    def do_POST(self): return self._proxy()
    def do_PUT(self): return self._proxy()
    def do_DELETE(self): return self._proxy()
    def log_message(self,*a): pass
class TS(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads=True
TS(("127.0.0.1",PORT),H).serve_forever()
