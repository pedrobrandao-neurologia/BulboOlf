"""
compara_modelos.py — confere, num exame real, se as cópias dos modelos otimizadas para CPU (otimiza_modelos.py) dão a
mesma segmentação que os modelos originais do app (models/). Roda o pipeline duas vezes e compara voxel a voxel.
Uso: python3 compara_modelos.py <chave_T2w_no_bucket_do_OpenNeuro> <pasta_tmp> <saida.json> [--threads 4]
A rodada com os modelos originais é lenta em CPU (pesos denormais): conte com 1 a 2 horas por exame.
"""
import gzip
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
B = 'https://s3.amazonaws.com/openneuro.org/'


def rotulos(f):
    raw = gzip.open(f, 'rb').read()
    vox = int(np.frombuffer(raw[108:112], dtype='<f4')[0])
    dims = np.frombuffer(raw[42:48], dtype='<i2')
    return np.frombuffer(raw[vox:vox + int(dims.prod())], dtype=np.uint8), [int(d) for d in dims]


def main():
    key, tmp, saida = sys.argv[1:4]
    th = sys.argv[sys.argv.index('--threads') + 1] if '--threads' in sys.argv else '4'
    os.makedirs(tmp, exist_ok=True)
    t2 = os.path.join(tmp, 't2.nii.gz' if key.endswith('.gz') else 't2.nii')
    if not os.path.exists(t2):
        urllib.request.urlretrieve(B + urllib.parse.quote(key), t2)
    out = {'t2_key': key}
    for nome, modelos in (('otimizado', os.path.join(AQUI, '.modelos_cpu')), ('original', os.path.join(AQUI, '..', 'models'))):
        jf, lf = os.path.join(tmp, nome + '.json'), os.path.join(tmp, nome + '_labels.nii.gz')
        if not os.path.exists(jf):
            t0 = time.time()
            r = subprocess.run(['node', os.path.join(AQUI, 'roda_sujeito.mjs'), t2, jf, '--labels', lf, '--models', modelos, '--threads', th],
                               capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit(f'{nome}: {(r.stderr or r.stdout)[-800:]}')
            print(nome, f'{time.time() - t0:.0f} s', flush=True)
        J = json.load(open(jf))
        out[nome] = {k: J[k] for k in ('OB_E_vol_mm3', 'OB_D_vol_mm3', 'OB_total_vol_mm3', 'OB_total_cv', 'OB_total_entropia', 'OB_total_vol_por_modelo',
                                       'loc_xyz_08', 'segundos')}
    a, da = rotulos(os.path.join(tmp, 'otimizado_labels.nii.gz'))
    b, db = rotulos(os.path.join(tmp, 'original_labels.nii.gz'))
    inter = int(((a > 0) & (b > 0) & (a == b)).sum())
    out['comparacao'] = {'dims_iguais': da == db, 'voxels_rotulados_otimizado': int((a > 0).sum()), 'voxels_rotulados_original': int((b > 0).sum()),
                         'voxels_diferentes': int((a != b).sum()), 'dice': round(2 * inter / max(1, int((a > 0).sum()) + int((b > 0).sum())), 5)}
    json.dump(out, open(saida, 'w'), indent=1)
    print(json.dumps(out['comparacao']))


if __name__ == '__main__':
    main()
