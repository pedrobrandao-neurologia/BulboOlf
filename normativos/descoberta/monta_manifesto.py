"""
monta_manifesto.py — junta os manifestos por conjunto (descoberta/manifestos/<ds>.csv) na lista de exames a processar.
Regra por linha: saudavel=1, ok_protocolo=1, sexo F ou M, idade numérica de 18 anos ou mais. Regra por conjunto: a
tabela CONJUNTOS abaixo (decisão registrada em normativos/README.md). Um exame por pessoa.
Uso: python3 monta_manifesto.py <pasta_manifestos> <saida.csv> [--so ds1,ds2] [--sem ds3,ds4] [--exceto arquivo_com_ids_ja_listados.csv]
(a primeira leva foi montada com --sem ds004285,ds001740,ds008826; a segunda, com --so ds004285,ds001740;
a terceira, manifesto_onda3.csv, traz ds008826 com o T2 rec-norm, isto é, com Prescan Normalize, da sessão pre)
"""
import csv
import hashlib
import os
import sys

# conjunto -> prioridade (1 = primeira leva; 2 = processado por último em cada fatia)
CONJUNTOS = {
    'ds005595': 1, 'ds002382': 1, 'ds003717': 1, 'ds003653': 1, 'ds001771': 1, 'ds004466': 1, 'ds003465': 1,
    'ds007182': 1, 'ds000113': 1, 'ds004078': 1, 'ds007862': 1, 'ds000224': 1, 'ds003814': 1, 'ds003404': 1,
    'ds003452': 1, 'ds003701': 2,
    # segunda leva (use --so): adultos de meia-idade e idosos; ver ressalvas em normativos/README.md
    'ds004285': 3, 'ds001740': 3, 'ds008826': 3,
}
# pessoas que aparecem em dois conjuntos: fica a do conjunto listado primeiro
DUPLICADOS = [('ds003465', 'ds003452')]
COLS = ['id', 'conjunto', 'participant_id', 'sessao', 'idade', 'sexo', 'grupo', 't2_key', 't2_bytes', 'prioridade', 'ok_protocolo']


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    pasta, saida = sys.argv[1], sys.argv[2]
    so = None
    exceto = set()
    if '--so' in sys.argv:
        so = set(sys.argv[sys.argv.index('--so') + 1].split(','))
    sem = set(sys.argv[sys.argv.index('--sem') + 1].split(',')) if '--sem' in sys.argv else set()
    if '--exceto' in sys.argv:
        exceto = {r['id'] for r in csv.DictReader(open(sys.argv[sys.argv.index('--exceto') + 1], newline=''))}
    linhas, vistos = [], {}
    for ds, pri in CONJUNTOS.items():
        if (so and ds not in so) or ds in sem:
            continue
        f = os.path.join(pasta, ds + '.csv')
        if not os.path.exists(f):
            print('sem manifesto:', ds, file=sys.stderr)
            continue
        n = 0
        for r in csv.DictReader(open(f, newline='')):
            idade = num(r.get('idade'))
            if r.get('saudavel') != '1' or r.get('ok_protocolo') != '1' or r.get('sexo') not in ('F', 'M') or idade is None or idade < 18:
                continue
            pid = r['participant_id']
            if any(ds == b and pid in vistos.get(a, ()) for a, b in DUPLICADOS):
                continue
            vistos.setdefault(ds, set()).add(pid)
            sid = f"{ds}_{pid.replace('sub-', '')}"
            if sid in exceto:
                continue
            linhas.append({'id': sid, 'conjunto': ds, 'participant_id': pid, 'sessao': r.get('sessao', ''), 'idade': r['idade'], 'sexo': r['sexo'],
                           'grupo': r.get('grupo', ''), 't2_key': r['t2_key'], 't2_bytes': r.get('t2_bytes', ''), 'prioridade': pri, 'ok_protocolo': 1})
            n += 1
        print(f'{ds}: {n}', file=sys.stderr)
    # ordem embaralhada e reprodutível (pelo hash do id), para cada fatia ter mistura de conjuntos e idades
    linhas.sort(key=lambda r: (r['prioridade'], hashlib.sha1(r['id'].encode()).hexdigest()))
    with open(saida, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=COLS)
        w.writeheader()
        w.writerows(linhas)
    print(f'{len(linhas)} exames em {saida}', file=sys.stderr)


if __name__ == '__main__':
    main()
