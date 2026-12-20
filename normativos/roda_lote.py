"""
roda_lote.py — processa um manifesto de T2w públicos: baixa cada imagem do bucket do OpenNeuro, roda o pipeline do
BulboOlf (roda_sujeito.mjs), gera a figura de controle de qualidade e apaga a imagem. Pode ser interrompido e retomado.

Uso:
  python3 roda_lote.py <manifesto.csv> <pasta_saida> --modelos <pasta dos modelos otimizados>
                       [--paralelo 1] [--threads 4] [--fatia i/n] [--subfatia j/m] [--limite N] [--todos]
                       [--pose cabeca.csv --so-fora | --so-dentro]
--so-fora processa só os exames cuja pose (inclinação da cabeça) está fora da faixa de POSE_PARAMS, isto é, os que a
correção de inclinação do pipeline altera; --so-dentro, só os demais. O filtro vem depois da fatia.
--subfatia j/m divide a fatia em m partes e processa a parte j (para repartir uma fatia entre máquinas).
Por padrão só processa linhas com ok_protocolo=1; com --todos, processa todas as linhas.
Saída: <pasta_saida>/json/<id>.json, labels/<id>_labels.nii.gz, qc/<id>.jpg, erros/<id>.txt
"""
import argparse
import concurrent.futures as cf
import csv
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
B = 'https://s3.amazonaws.com/openneuro.org/'


def faixa_pose():
    """Faixa de pose (graus) em que o pipeline não corrige a inclinação: lida de POSE_PARAMS em js/pipeline.js."""
    txt = open(os.path.join(AQUI, '..', 'js', 'pipeline.js'), encoding='utf-8').read()
    m = re.search(r'POSE_PARAMS\s*=\s*\{[^}]*minGraus:\s*(-?[\d.]+)[^}]*maxGraus:\s*(-?[\d.]+)', txt)
    return float(m.group(1)), float(m.group(2))


def ident(row):
    if row.get('id'):
        return row['id']
    return f"{row['conjunto']}_{row['participant_id'].replace('sub-', '')}"


def baixa(key, dest, nbytes, tries=4):
    err = None
    for t in range(tries):
        try:
            urllib.request.urlretrieve(B + urllib.parse.quote(key), dest)
            if nbytes and os.path.getsize(dest) != int(nbytes):
                raise IOError(f'tamanho {os.path.getsize(dest)} != {nbytes}')
            return
        except Exception as e:  # noqa
            err = e
            time.sleep(3 * (t + 1))
    raise err


def um(row, a):
    sid = ident(row)
    jf = os.path.join(a.saida, 'json', sid + '.json')
    if os.path.exists(jf):
        return sid, 'ja_feito'
    tmp = os.path.join(a.saida, 'tmp', sid)
    os.makedirs(tmp, exist_ok=True)
    try:
        f = os.path.join(tmp, 't2.nii.gz' if row['t2_key'].endswith('.gz') else 't2.nii')
        baixa(row['t2_key'], f, row.get('t2_bytes'))
        qcraw = os.path.join(a.saida, 'qc_raw')
        jp = os.path.join(tmp, sid + '.json')
        r = subprocess.run(['node', os.path.join(AQUI, 'roda_sujeito.mjs'), f, jp, '--labels', os.path.join(a.saida, 'labels', sid + '_labels.nii.gz'),
                            '--qc', qcraw, '--models', a.modelos, '--threads', str(a.threads)], capture_output=True, text=True, timeout=3600)
        if r.returncode != 0 or not os.path.exists(jp):
            raise RuntimeError((r.stderr or r.stdout)[-800:])
        shutil.move(jp, jf)
        if os.path.exists(os.path.join(a.saida, 'erros', sid + '.txt')):
            os.remove(os.path.join(a.saida, 'erros', sid + '.txt'))
        subprocess.run([sys.executable, os.path.join(AQUI, 'figura_qc.py'), jf, qcraw, os.path.join(a.saida, 'qc', sid + '.jpg')], capture_output=True, timeout=300)
        if not a.guarda_recorte:
            for suf in ('_crop_u8.raw', '_lab_u8.raw'):
                os.remove(os.path.join(qcraw, sid + suf))
        return sid, 'ok'
    except Exception as e:  # noqa
        open(os.path.join(a.saida, 'erros', sid + '.txt'), 'w').write(str(e)[-2000:])
        return sid, 'ERRO ' + str(e)[-200:].replace('\n', ' ')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifesto')
    ap.add_argument('saida')
    ap.add_argument('--modelos', required=True)
    ap.add_argument('--paralelo', type=int, default=1)
    ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--fatia', default='0/1')
    ap.add_argument('--subfatia', default='0/1', help='parte j de m da fatia (j/m)')
    ap.add_argument('--limite', type=int, default=0)
    ap.add_argument('--todos', action='store_true')
    ap.add_argument('--guarda-recorte', dest='guarda_recorte', action='store_true', help='mantém os recortes 96³ crus (0,9 MB por sujeito)')
    ap.add_argument('--pose', help='tabela com a pose de cada exame (id, arfagem_cavidade_graus), para --so-fora e --so-dentro')
    ap.add_argument('--so-fora', dest='so_fora', action='store_true', help='só os exames com pose fora da faixa de POSE_PARAMS (os que a correção de inclinação altera)')
    ap.add_argument('--so-dentro', dest='so_dentro', action='store_true', help='só os exames com pose dentro da faixa (resultado igual com ou sem a correção)')
    a = ap.parse_args()
    for d in ('json', 'labels', 'qc', 'qc_raw', 'erros', 'tmp'):
        os.makedirs(os.path.join(a.saida, d), exist_ok=True)
    rows = list(csv.DictReader(open(a.manifesto, newline='')))
    if not a.todos:
        rows = [r for r in rows if str(r.get('ok_protocolo', '1')) == '1']
    i, n = (int(x) for x in a.fatia.split('/'))
    rows = [r for k, r in enumerate(rows) if k % n == i]
    j, m = (int(x) for x in a.subfatia.split('/'))
    rows = [r for k, r in enumerate(rows) if k % m == j]
    if a.so_fora or a.so_dentro:  # filtro aplicado depois da fatia, para que as fatias sejam as mesmas da primeira passada
        lo, hi = faixa_pose()
        pose = {r['id']: r.get('arfagem_cavidade_graus', '') for r in csv.DictReader(open(a.pose, newline=''))}

        def fora(r):
            v = pose.get(ident(r), '')
            return v == '' or not (lo <= float(v) <= hi)  # sem medida: vai com os de fora (o pipeline decide)
        rows = [r for r in rows if fora(r) == bool(a.so_fora)]
    if a.limite:
        rows = rows[: a.limite]
    print(f'{len(rows)} sujeitos nesta fatia', flush=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.paralelo) as ex:
        for k, (sid, st) in enumerate(ex.map(lambda r: um(r, a), rows), 1):
            print(f'[{k}/{len(rows)}] {sid}: {st}  ({(time.time() - t0) / 60:.1f} min)', flush=True)
    falta = [ident(r) for r in rows if not os.path.exists(os.path.join(a.saida, 'json', ident(r) + '.json'))]
    print(f'FALTAM {len(falta)} de {len(rows)}' + (': ' + ' '.join(falta[:20]) if falta else ''), flush=True)


if __name__ == '__main__':
    main()
