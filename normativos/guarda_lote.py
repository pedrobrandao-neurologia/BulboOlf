"""
guarda_lote.py — copia para o repositório o que um lote do roda_lote.py já terminou.
Uso: python3 guarda_lote.py <pasta_saida_do_roda_lote> <pasta_no_repositorio> <manifesto.csv>
Copia json/, labels/, qc/ e erros/ e escreve resumo.csv (uma linha por exame).
"""
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    origem, destino, manifesto = sys.argv[1], sys.argv[2], sys.argv[3]
    for d in ('json', 'labels', 'qc', 'erros'):
        os.makedirs(os.path.join(destino, d), exist_ok=True)
        for f in os.listdir(os.path.join(origem, d)):
            shutil.copy2(os.path.join(origem, d, f), os.path.join(destino, d, f))
    # erro antigo de exame que depois deu certo não fica
    for f in os.listdir(os.path.join(destino, 'erros')):
        if os.path.exists(os.path.join(destino, 'json', f[:-4] + '.json')):
            os.remove(os.path.join(destino, 'erros', f))
    subprocess.run([sys.executable, os.path.join(AQUI, 'junta_resultados.py'), manifesto, os.path.join(destino, 'resumo.csv'),
                    os.path.join(destino, 'json')], check=True)


if __name__ == '__main__':
    main()
