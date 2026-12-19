"""
exp_pose.py — experimento de calibração da correção de inclinação da cabeça: o MESMO exame é levado a várias poses
(reamostrado uma única vez a partir dos dados originais, pelo próprio js/pipeline.js) e segmentado em cada uma.
Serve para escolher o alvo e a faixa de POSE_PARAMS com evidência dentro do exame, sem confusão com o conjunto.

Uso:
  python3 exp_pose.py <manifesto1.csv,manifesto2.csv> <id1,id2,...> <alvos, ex.: 8,14,20,26,32,38> <pasta_saida>
                      --modelos <pasta dos modelos otimizados> [--threads 4] [--figura 26]
Cada alvo é a pose final em graus (arfagem do eixo maior da cavidade craniana); "nativo" roda sem correção.
Um alvo seguido de "c" (ex.: 26c) usa a reamostragem cúbica em vez da trilinear; seguido de "l" (26l, 26cl), deixa a
grade corrigida na orientação LAS (a dos exames nativos de 0,8 mm) em vez de RAS.
Saída: <pasta_saida>/exp_<id>.csv (uma linha por alvo) e, com --figura G, <pasta_saida>/qc/<id>__alvoG.jpg.
A imagem baixada é apagada no fim. Pode ser interrompido e retomado (pula as linhas já gravadas).
"""
import argparse
import csv
import json
import os
import shutil
import statistics
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from roda_lote import baixa, ident  # noqa: E402

COLS = ['id', 'alvo', 'pose_nativa_graus', 'giro_graus', 'OB_total_vol_mm3', 'OB_E_vol_mm3', 'OB_D_vol_mm3', 'OB_total_cv', 'vol_axial_mm3',
        'vol_coronal_mm3', 'vol_sagital_mm3', 'OB_total_entropia', 'dist_loc_seg', 'alerta', 'bulbo_toca_borda', 'segundos', 'erro']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifestos'); ap.add_argument('ids'); ap.add_argument('alvos'); ap.add_argument('saida')
    ap.add_argument('--modelos', required=True); ap.add_argument('--threads', default='4'); ap.add_argument('--figura', default=None)
    a = ap.parse_args()
    man = {}
    for m in a.manifestos.split(','):
        for r in csv.DictReader(open(m, newline='')):
            man[ident(r)] = r
    os.makedirs(os.path.join(a.saida, 'qc'), exist_ok=True)
    for sid in a.ids.split(','):
        row = man[sid]
        arq = os.path.join(a.saida, f'exp_{sid}.csv')
        feitos = {r['alvo'] for r in csv.DictReader(open(arq, newline=''))} if os.path.exists(arq) else set()
        faltam = [g for g in a.alvos.split(',') if g not in feitos]
        if not faltam:
            continue
        tmp = os.path.join(a.saida, 'tmp', sid)
        os.makedirs(tmp, exist_ok=True)
        f = os.path.join(tmp, 't2.nii.gz' if row['t2_key'].endswith('.gz') else 't2.nii')
        baixa(row['t2_key'], f, row.get('t2_bytes'))
        novo = not os.path.exists(arq)
        with open(arq, 'a', newline='') as fo:
            w = csv.DictWriter(fo, fieldnames=COLS)
            if novo:
                w.writeheader()
            for g in faltam:
                nome = f'{sid}__alvo{g}'
                jp = os.path.join(tmp, nome + '.json')
                cmd = ['node', os.path.join(AQUI, 'roda_sujeito.mjs'), f, jp, '--models', a.modelos, '--threads', a.threads]
                # "26" = reamostragem trilinear; "26c" = cúbica (Catmull-Rom)
                suf = g.lstrip('-0123456789.')
                cmd += ['--sem-pose'] if g == 'nativo' else ['--pose-alvo', g[:len(g) - len(suf)], '--pose-ordem', '3' if 'c' in suf else '1',
                                                             '--pose-grade', 'LAS' if 'l' in suf else 'RAS']
                fig = a.figura is not None and g == a.figura
                if fig:
                    cmd += ['--qc', os.path.join(tmp, 'qc_raw')]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
                lin = {'id': sid, 'alvo': g}
                if r.returncode != 0 or not os.path.exists(jp):
                    lin['erro'] = (r.stderr or r.stdout or 'erro').strip().splitlines()[-1][:200]
                else:
                    J = json.load(open(jp))
                    pm = J.get('OB_total_vol_por_modelo') or []
                    lin.update({k: J.get(k, '') for k in ('OB_total_vol_mm3', 'OB_E_vol_mm3', 'OB_D_vol_mm3', 'OB_total_cv', 'OB_total_entropia',
                                                          'dist_loc_seg', 'alerta', 'bulbo_toca_borda', 'segundos')})
                    lin['pose_nativa_graus'], lin['giro_graus'] = J.get('pose_arfagem_graus', ''), J.get('pose_giro_graus', '')
                    if len(pm) == 12:
                        lin['vol_axial_mm3'], lin['vol_coronal_mm3'], lin['vol_sagital_mm3'] = [round(statistics.mean(pm[k:k + 4]), 2) for k in (0, 4, 8)]
                    if fig:
                        # o roda_sujeito grava os recortes com o nome do arquivo de saída; a figura usa o mesmo nome
                        subprocess.run([sys.executable, os.path.join(AQUI, 'figura_qc.py'), jp, os.path.join(tmp, 'qc_raw'),
                                        os.path.join(a.saida, 'qc', nome + '.jpg')], capture_output=True, timeout=300)
                w.writerow(lin); fo.flush()
                print(sid, g, lin.get('OB_total_vol_mm3', ''), lin.get('erro', ''), flush=True)
        shutil.rmtree(tmp, ignore_errors=True)
    print('FIM')


if __name__ == '__main__':
    main()
