"""
valida_vic.py — compara o volume intracraniano medido no T2 (js/cabeca.js) com o eTIV do FreeSurfer publicado junto
de um conjunto do OpenNeuro (derivatives/.../freesurfer/sub-XX/stats/aseg.stats).
Uso: python3 valida_vic.py <ds> <prefixo_freesurfer_no_bucket> <pasta_tmp> <saida.csv> [--paralelo 2] [--limite N]
Ex.: python3 valida_vic.py ds006736 ds006736/derivatives/fmriprep/sourcedata/freesurfer /tmp/vic vic_ds006736.csv
"""
import concurrent.futures as cf
import csv
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'descoberta'))
from lista_t2w import lista_tudo  # noqa: E402

B = 'https://s3.amazonaws.com/openneuro.org/'


def baixa(key, dest=None):
    url = B + urllib.parse.quote(key)
    if dest:
        urllib.request.urlretrieve(url, dest)
        return dest
    return urllib.request.urlopen(url, timeout=60).read().decode('utf-8', 'replace')


def medidas(txt):
    out = {}
    for nome, col in (('EstimatedTotalIntraCranialVol', 'etiv_ml'), ('BrainSeg', 'brainseg_ml'), ('Mask', 'mask_ml')):
        m = re.search(r'# Measure ' + nome + r',[^\n]*?,\s*([0-9.]+),\s*mm\^3', txt)
        if m:
            out[col] = round(float(m.group(1)) / 1000, 1)
    return out


def um(args):
    sub, key, fs, tmp = args
    row = {'sub': sub, 't2_key': key}
    try:
        row.update(medidas(baixa(f'{fs}/sub-{sub}/stats/aseg.stats')))
    except Exception as e:  # noqa
        row['erro'] = 'aseg: ' + str(e)[:80]
        return row
    f = os.path.join(tmp, f'{sub}_t2.nii.gz' if key.endswith('.gz') else f'{sub}_t2.nii')
    try:
        baixa(key, f)
        r = subprocess.run(['node', os.path.join(AQUI, 'so_cabeca.mjs'), f], capture_output=True, text=True, timeout=600)
        J = json.loads(r.stdout.strip().splitlines()[-1])
        row.update({'vic_ml': J['vic_ml'], 'largura_mm': J['largura_mm'], 'comprimento_mm': J['comprimento_mm'], 'altura_mm': J['altura_mm'],
                    'voxel': 'x'.join(str(v) for v in J['voxel_entrada_mm']), 'alertas': '; '.join(J.get('alertas', []))})
    except Exception as e:  # noqa
        row['erro'] = 't2: ' + str(e)[:80]
    finally:
        if os.path.exists(f):
            os.remove(f)
    return row


def main():
    ds, fs, tmp, saida = sys.argv[1:5]
    par = int(sys.argv[sys.argv.index('--paralelo') + 1]) if '--paralelo' in sys.argv else 2
    lim = int(sys.argv[sys.argv.index('--limite') + 1]) if '--limite' in sys.argv else 0
    os.makedirs(tmp, exist_ok=True)
    um_por_sub = {}
    for k, _ in sorted(lista_tudo(ds)):
        sub = re.search(r'/sub-([^/]+)/', k).group(1)
        um_por_sub.setdefault(sub, k)  # primeiro T2w de cada participante
    tarefas = [(s, k, fs, tmp) for s, k in sorted(um_por_sub.items())]
    if lim:
        tarefas = tarefas[:lim]
    cols = ['sub', 't2_key', 'voxel', 'vic_ml', 'etiv_ml', 'brainseg_ml', 'mask_ml', 'largura_mm', 'comprimento_mm', 'altura_mm', 'alertas', 'erro']
    with cf.ThreadPoolExecutor(par) as ex, open(saida, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=cols)
        w.writeheader()
        for i, row in enumerate(ex.map(um, tarefas), 1):
            w.writerow(row)
            fo.flush()
            print(i, len(tarefas), row.get('sub'), row.get('vic_ml'), row.get('etiv_ml'), row.get('erro', ''), flush=True)


if __name__ == '__main__':
    main()
