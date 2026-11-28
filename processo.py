import threading
import time
import config
import mensagem
import eventos
from rede import Rede

class Processo:
    def __init__(self, meu_id):
        self.meu_id = meu_id
        self.rede = Rede(meu_id)
        self.seq = 0
        self.pendentes = {}
        self.entregues = set()
        self.lock = threading.Lock()
        self.pausado = False           # falha simulada (controlada pela interface)

    def registrar_evento(self, tipo, texto):
        print(f"[P{self.meu_id}] {tipo:<10} {texto}")
        eventos.notificar({"evento": "log", "processo": self.meu_id, "tipo": tipo, "texto": texto})

    def iniciar(self):
        t1 = threading.Thread(target=self.escutar, daemon=True)
        t2 = threading.Thread(target=self.retransmitir, daemon=True)
        t1.start()
        t2.start()

    def escutar(self):
        while True:
            msg = self.rede.receber()
            if msg["tipo"] == "cmd":
                self.tratar_comando(msg)
            elif self.pausado:
                continue                   # processo "falho": ignora DATA e ACK
            elif msg["tipo"] == "data":
                self.tratar_data(msg)
            elif msg["tipo"] == "ack":
                self.tratar_ack(msg)

    def tratar_comando(self, msg):
        # Comandos vindos da interface web: NÃO fazem parte do algoritmo.
        acao = msg["acao"]
        if acao == "ping":
            config.PROB_PERDA = msg["perda"]
            config.TIMEOUT = msg["timeout"]
            eventos.notificar({"evento": "pong", "processo": self.meu_id, "pausado": self.pausado})
        elif acao == "difundir" and not self.pausado:
            self.difundir(msg["conteudo"])
        elif acao == "pausar":
            self.pausado = True
            self.registrar_evento("FALHOU", "processo parado (falha simulada)")
        elif acao == "retomar":
            self.pausado = False
            self.registrar_evento("VOLTOU", "processo recuperado")

    def difundir(self, conteudo):
        self.seq += 1
        msg = mensagem.criar_data(self.meu_id, self.seq, conteudo)
        outros = {pid for pid in config.PROCESSOS if pid != self.meu_id}
        with self.lock:
            self.pendentes[self.seq] = {
                "msg": msg,
                "faltam": outros,          # quem ainda precisa confirmar? (no início, todos os outros)
                "enviado_em": time.time(),
            }
        self.registrar_evento("ENVIOU", f"seq={self.seq} '{conteudo}'")
        for pid in config.PROCESSOS:
            if pid == self.meu_id:
                continue
            self.rede.enviar(pid, msg)

    def tratar_data(self, msg):
        self.registrar_evento("RECEBEU", f"de P{msg['origem']} seq={msg['seq']}")
        ack = mensagem.criar_ack( msg["origem"], msg["seq"],self.meu_id, )
        self.rede.enviar(msg["origem"], ack)
        id_msg = (msg["origem"], msg["seq"])
        if id_msg in self.entregues:
            self.registrar_evento("DUPLICADA", f"{id_msg} ignorada")
            return
        else:
            self.entregues.add(id_msg)
        self.entregar(msg)

    def tratar_ack(self, msg):
        self.registrar_evento("ACK", f"de P{msg['de']} para seq={msg['seq']}")
        with self.lock:
            info = self.pendentes.get(msg["seq"])
            if info is None:
                return
            info["faltam"].discard(msg["de"])
            if not info["faltam"]:
                del self.pendentes[msg["seq"]]
                self.registrar_evento("COMPLETA", f"seq={msg['seq']} confirmada por todos")
    
    def entregar(self, msg):
        self.registrar_evento("ENTREGOU", f"(P{msg['origem']}, {msg['seq']}) '{msg['conteudo']}'")

    def retransmitir(self):
        while True:
            time.sleep(0.5)
            if self.pausado:
                continue
            agora = time.time()
            with self.lock:
                for seq, info in self.pendentes.items():
                    if agora - info["enviado_em"] > config.TIMEOUT:
                        self.registrar_evento("RETRANSMITIU", f"seq={seq} para {sorted(info['faltam'])}")
                        for pid in info["faltam"]:
                            self.rede.enviar(pid, info["msg"])
                        info["enviado_em"] = agora