# Difusão Confiável baseada em ACK

Grupo 9 — Sistemas Distribuídos.

Implementação em Python de difusão confiável (*reliable broadcast*) sobre UDP:
o remetente envia a mensagem a todos os processos, cada receptor responde com
um ACK, mensagens não confirmadas são retransmitidas após um timeout e
duplicatas são detectadas pelo identificador `(origem, seq)`.

## Como executar

Requer Python 3 (sem dependências externas).

```
python3 iniciar_todos.py
```

Sobe os 3 processos e a interface web em http://localhost:8000.

Também é possível rodar cada processo em um terminal separado:

```
python3 monitor.py      # interface (opcional)
python3 main.py 0
python3 main.py 1
python3 main.py 2
```

## Estrutura

| Arquivo | Responsabilidade |
|---|---|
| `config.py` | processos do grupo, timeout e probabilidade de perda |
| `mensagem.py` | formato das mensagens DATA e ACK (JSON) |
| `rede.py` | envio/recebimento UDP com simulação de perda |
| `processo.py` | algoritmo: difusão, ACKs, retransmissão e duplicatas |
| `main.py` | inicia um processo |
| `eventos.py`, `monitor.py`, `interface/` | interface web de visualização |
| `iniciar_todos.py` | inicia tudo de uma vez |
