"""
Sobe o monitor e todos os processos de uma vez e abre a interface no navegador.

Uso:  python3 iniciar_todos.py      (Ctrl + C encerra tudo)

Cada processo continua sendo um programa separado (um processo do sistema
operacional), igual a rodar `python3 main.py <id>` em terminais diferentes.
"""
import os
import subprocess
import sys
import time
import webbrowser

import config

PASTA = os.path.dirname(os.path.abspath(__file__))

filhos = [subprocess.Popen([sys.executable, "monitor.py"], cwd=PASTA)]
time.sleep(0.5)
for pid in config.PROCESSOS:
    # stdin=PIPE: o input() do main.py fica esperando sem travar este terminal
    filhos.append(subprocess.Popen([sys.executable, "main.py", str(pid)], cwd=PASTA, stdin=subprocess.PIPE))

time.sleep(0.5)
webbrowser.open(f"http://localhost:{config.PORTA_WEB}")

try:
    while all(p.poll() is None for p in filhos):
        time.sleep(0.5)
    print("Algum processo terminou; encerrando os demais.")
except KeyboardInterrupt:
    pass
finally:
    for p in filhos:
        p.terminate()
    for p in filhos:
        p.wait()
    print("Tudo encerrado.")
