import socket
import random
import config
import mensagem
import eventos

class Rede:
    def __init__(self, meu_id):
        self.meu_id = meu_id
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((config.PROCESSOS[meu_id]))

    def enviar(self, destino_id, msg):
        dados_bytes = mensagem.serializar(msg)
        if random.random() < config.PROB_PERDA:
            print(f"[PERDA] mensagem para {destino_id} descartada: {msg}")
            eventos.notificar({"evento": "envio", "de": self.meu_id, "para": destino_id, "msg": msg, "perdida": True})
            return
        eventos.notificar({"evento": "envio", "de": self.meu_id, "para": destino_id, "msg": msg, "perdida": False})
        self.socket.sendto(dados_bytes, config.PROCESSOS[destino_id])

    def receber(self):
        data, _ = self.socket.recvfrom(config.TAM_BUFFER)
        return mensagem.desserializar(data)