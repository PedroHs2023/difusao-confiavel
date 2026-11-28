"""
Monitor da difusão confiável: a interface web.

Ele NÃO participa do algoritmo. Só faz três coisas:
  1. recebe por UDP os eventos que os processos relatam (eventos.py);
  2. repassa esses eventos ao navegador (Server-Sent Events);
  3. encaminha ao processo certo os comandos do navegador
     (difundir, simular falha, mudar perda/timeout).

Uso:  python3 monitor.py    e abra  http://localhost:8000
"""
import json
import os
import queue
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config

PAGINA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "interface", "index.html")

trava = threading.Lock()
visto_em = {}          # pid -> último instante em que o processo deu sinal de vida
pausados = set()       # processos com falha simulada
parametros = {"perda": config.PROB_PERDA, "timeout": config.TIMEOUT}
navegadores = set()    # uma fila de eventos por aba conectada

sock_cmd = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def enviar_comando(pid, cmd):
    try:
        sock_cmd.sendto(json.dumps({"tipo": "cmd", **cmd}).encode(), config.PROCESSOS[pid])
    except OSError:
        pass


def repassar(evento):
    with trava:
        filas = list(navegadores)
    for fila in filas:
        fila.put(evento)


def foto_do_estado():
    agora = time.time()
    with trava:
        return {
            "evento": "estado",
            "processos": sorted(config.PROCESSOS),
            "online": sorted(p for p, t in visto_em.items() if agora - t < 3),
            "pausados": sorted(pausados),
            **parametros,
        }


def pingar_todos():
    # O ping também leva perda/timeout atuais: assim todos ficam sincronizados.
    with trava:
        p = dict(parametros)
    for pid in config.PROCESSOS:
        enviar_comando(pid, {"acao": "ping", **p})


def escutar_processos():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(config.MONITOR)
    while True:
        dados, _ = sock.recvfrom(65535)
        try:
            ev = json.loads(dados.decode())
        except ValueError:
            continue
        pid = ev.get("processo", ev.get("de"))
        with trava:
            if pid is not None:
                visto_em[pid] = time.time()
            if ev.get("evento") == "pong":
                if ev.get("pausado"):
                    pausados.add(pid)
                else:
                    pausados.discard(pid)
        if ev.get("evento") != "pong":
            repassar(ev)


def batimento():
    while True:
        pingar_todos()
        time.sleep(1)
        repassar(foto_do_estado())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # sem log de cada requisição no terminal

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(PAGINA, "rb") as f:
                corpo = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/eventos":
            self.transmitir_eventos()
        else:
            self.send_error(404)

    def transmitir_eventos(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        fila = queue.Queue()
        with trava:
            navegadores.add(fila)
        fila.put(foto_do_estado())
        try:
            while True:
                try:
                    linha = f"data: {json.dumps(fila.get(timeout=15))}\n\n"
                except queue.Empty:
                    linha = ": mantendo conexao\n\n"
                self.wfile.write(linha.encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with trava:
                navegadores.discard(fila)

    def do_POST(self):
        if self.path != "/comando":
            return self.send_error(404)
        try:
            cmd = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            acao = cmd["acao"]
            if acao == "config":
                with trava:
                    if "perda" in cmd:
                        parametros["perda"] = min(1.0, max(0.0, float(cmd["perda"])))
                    if "timeout" in cmd:
                        parametros["timeout"] = max(0.2, float(cmd["timeout"]))
                pingar_todos()
                repassar(foto_do_estado())
            elif acao in ("difundir", "pausar", "retomar"):
                pid = int(cmd["processo"])
                if pid not in config.PROCESSOS:
                    raise ValueError("processo inexistente")
                enviar_comando(pid, {"acao": acao, "conteudo": str(cmd.get("texto", ""))[:200]})
            else:
                raise ValueError("acao desconhecida")
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    threading.Thread(target=escutar_processos, daemon=True).start()
    threading.Thread(target=batimento, daemon=True).start()
    servidor = ThreadingHTTPServer(("localhost", config.PORTA_WEB), Handler)
    print(f"Monitor no ar: abra http://localhost:{config.PORTA_WEB} no navegador")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")
