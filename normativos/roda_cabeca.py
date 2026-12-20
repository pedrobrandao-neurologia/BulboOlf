"""
roda_cabeca.py — mede só o tamanho da cabeça (volume intracraniano, js/cabeca.js) e a pose da cabeça na grade
(arfagem do eixo maior da cavidade craniana) nos exames de um manifesto.
Serve para refazer a medida da cabeça sem repetir a segmentação dos bulbos (segundos por exame, em vez de minutos).

Uso: python3 roda_cabeca.py <manifesto.csv>[,<manifesto2.csv>] <saida.csv> [--paralelo 3] [--tmp pasta] [--fatia K/N]
Pode ser interrompido e relançado: os exames que já estão em <saida.csv> são pulados.
As imagens vêm de https://s3.amazonaws.com/openneuro.org/<t2_key> e são apagadas depois de medidas.
"""
import concurrent.futures as cf
import csv
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
B = 'https://s3.amazonaws.com/openneuro.org/'
COLS = ['id', 'vic_ml', 'largura_mm', 'comprimento_mm', 'altura_mm', 'limiar', 'otsu', 'queda_limiar_pct', 'arfagem_cavidade_graus',
        'razao_eixos_sagital', 'reamostrado', 'alertas', 'versao', 'erro']


def um(args):
    sid, key, tmp = args
    row = {'id': sid}
    f = os.path.join(tmp, sid + ('.nii.gz' if key.endswith('.gz') else '.nii'))
    try:
        for tentativa in range(3):
            try:
                urllib.request.urlretrieve(B + urllib.parse.quote(key), f)
                break
            except Exception:  # noqa
                if tentativa == 2:
                    raise
        r = subprocess.run(['node', os.path.join(AQUI, 'so_cabeca.mjs'), f], capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or '').strip().splitlines()[-1][:160] if r.stderr else 'falhou')
        J = json.loads(r.stdout.strip().splitlines()[-1])
        row.update({k: J.get(k, '') for k in ('vic_ml', 'largura_mm', 'comprimento_mm', 'altura_mm', 'limiar', 'otsu', 'queda_limiar_pct',
                                       'arfagem_cavidade_graus', 'razao_eixos_sagital', 'reamostrado', 'versao')})
        row['alertas'] = '; '.join(J.get('alertas', []))
    except Exception as e:  # noqa
        row['erro'] = str(e)[:160]
    finally:
        if os.path.exists(f):
            os.remove(f)
    return row


def main():
    manifestos, saida = sys.argv[1].split(','), sys.argv[2]
    arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d  # noqa: E731
    par, tmp, fatia = int(arg('--paralelo', '3')), arg('--tmp', tempfile.mkdtemp(prefix='cabeca_')), arg('--fatia', '')
    os.makedirs(tmp, exist_ok=True)
    feitos = set()
    if os.path.exists(saida):
        feitos = {r['id'] for r in csv.DictReader(open(saida, newline='')) if not r.get('erro')}
        linhas = [r for r in csv.DictReader(open(saida, newline='')) if not r.get('erro')]
    else:
        linhas = []
    tarefas = []
    for m in manifestos:
        for r in csv.DictReader(open(m, newline='')):
            if r['id'] not in feitos:
                tarefas.append((r['id'], r['t2_key'], tmp))
    if fatia:
        k, n = (int(x) for x in fatia.split('/'))
        tarefas = [t for i, t in enumerate(tarefas) if i % n == k]
    falhas = 0
    with open(saida, 'w', newline='') as fo, cf.ThreadPoolExecutor(par) as ex:
        w = csv.DictWriter(fo, fieldnames=COLS, extrasaction='ignore')
        w.writeheader()
        w.writerows(linhas)
        fo.flush()
        for i, row in enumerate(ex.map(um, tarefas), 1):
            w.writerow(row)
            fo.flush()
            falhas += 1 if row.get('erro') else 0
            print(i, len(tarefas), row['id'], row.get('vic_ml', ''), row.get('queda_limiar_pct', ''), row.get('alertas', ''), row.get('erro', ''), flush=True)
    print(f'FALHARAM {falhas} de {len(tarefas)} (relance para tentar de novo)', flush=True)


if __name__ == '__main__':
    main()
