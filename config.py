PROCESSOS = {
    0:("localhost", 6000),
    1:("localhost", 6001),
    2:("localhost", 6002)
}

TIMEOUT = 5
PROB_PERDA = 1.0
TAM_BUFFER = 1024

# --- Interface web (monitor.py) ---
MONITOR = ("localhost", 7000)   # para onde os processos relatam seus eventos
PORTA_WEB = 8000                # abra http://localhost:8000 no navegador
