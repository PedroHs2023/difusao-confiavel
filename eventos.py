"""
Ponte entre os processos e a interface web (monitor.py).

Cada processo relata o que acontece com ele. Se o monitor não estiver
rodando, os eventos simplesmente se perdem: o algoritmo não depende disso.
"""
import json
import socket

import config

_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def notificar(evento):
    try:
        _sock.sendto(json.dumps(evento).encode(), config.MONITOR)
    except OSError:
        pass
