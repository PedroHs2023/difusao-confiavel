import json

def criar_data(origem, seq, conteudo):
    return{
        "tipo": "data",
        "origem": origem,
        "seq": seq,
        "conteudo": conteudo
    }

def criar_ack(origem, seq, de):
    return {
        "tipo": "ack",
        "origem": origem,
        "seq": seq,
        "de": de
    }

def serializar(msg):
    return json.dumps(msg).encode()

def desserializar(dados):
    return json.loads(dados.decode())
