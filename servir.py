#!/usr/bin/env python3
"""
servir.py - Nieve Roja
Servidor local para probar la pagina: sin cache, con soporte de video (Range) y .wasm.
USO: copia este archivo DENTRO de la carpeta NieveRoja_Web (junto a index.html) y ejecuta:
        py servir.py
"""
import os, re, sys, glob, webbrowser, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
PUERTO = 8080

def mb(p): return round(os.path.getsize(p) / 1048576, 1)

print("=" * 60)
print("CARPETA QUE SE ESTA SIRVIENDO:\n ", BASE)
if not os.path.isfile("index.html"):
    sys.exit("\nERROR: aqui no hay index.html. Copia servir.py dentro de la carpeta NieveRoja_Web.")
t = "trailer.mp4"
if os.path.isfile(t):
    print("\nTRAILER:", t, "-", mb(t), "MB - modificado:", time.strftime("%d/%m/%Y %H:%M", time.localtime(os.path.getmtime(t))))
else:
    print("\nERROR: no existe trailer.mp4 en esta carpeta")
print("\nJUEGO (juego/Build):")
b = glob.glob("juego/Build/*")
for p in sorted(b): print("  ", os.path.basename(p), "-", mb(p), "MB")
if not b: print("   (VACIA: falta copiar juego_listo como juego)")
if any("JuegoFinal" in p for p in b): print("   AVISO: hay archivos viejos 'JuegoFinal'. Borra la carpeta juego y pon juego_listo.")
if os.path.isfile("juego/index.html"):
    txt = open("juego/index.html", encoding="utf-8").read()
    for p in re.findall(r"'(Build/[^']+)'", txt):
        if not os.path.isfile(os.path.join("juego", p)): print("   FALTA el archivo que pide juego/index.html:", p)
print("=" * 60)

class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".mp4": "video/mp4", ".js": "text/javascript"}
    _resta = None
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()
    def send_head(self):
        rng = self.headers.get("Range"); path = self.translate_path(self.path)
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if not (m and os.path.isfile(path)): return super().send_head()
        size = os.path.getsize(path)
        if m.group(1) == "":
            ini = max(0, size - int(m.group(2))); fin = size - 1
        else:
            ini = int(m.group(1)); fin = int(m.group(2)) if m.group(2) else size - 1
        fin = min(fin, size - 1)
        if ini > fin:
            self.send_error(416); return None
        f = open(path, "rb"); f.seek(ini); self._resta = fin - ini + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (ini, fin, size))
        self.send_header("Content-Length", str(self._resta))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        return f
    def copyfile(self, src, dst):
        if self._resta is None: return super().copyfile(src, dst)
        n, self._resta = self._resta, None
        while n > 0:
            d = src.read(min(1 << 20, n))
            if not d: break
            dst.write(d); n -= len(d)
    def do_GET(self):
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
    def log_message(self, *a): pass

srv = ThreadingHTTPServer(("127.0.0.1", PUERTO), H)
url = "http://localhost:%d/" % PUERTO
print("\nABRIENDO:", url, "\n(deja esta ventana abierta; Ctrl+C para detener)\n")
webbrowser.open(url)
try: srv.serve_forever()
except KeyboardInterrupt: print("\nDetenido.")
