import sys
from processo import Processo

meu_id = int(sys.argv[1])
p = Processo(meu_id)
p.iniciar()
print(f"Processo {meu_id} pronto. Digite mensagens para difundir:")

while True:
    texto = input()
    p.difundir(texto)