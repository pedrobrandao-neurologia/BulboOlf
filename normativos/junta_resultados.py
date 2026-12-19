"""
junta_resultados.py — reúne os JSON por exame (saída do roda_lote.py) e o manifesto numa tabela única.
Uso: python3 junta_resultados.py <manifesto.csv>[,<manifesto2.csv>...] <saida.csv> <pasta_json> [<pasta_json> ...]
Cada linha = um exame processado; as colunas do manifesto (idade, sexo, conjunto) entram pelo id.
"""
import csv
import glob
import json
import os
import sys

CAMPOS = ['OB_E_vol_mm3', 'OB_D_vol_mm3', 'OB_total_vol_mm3', 'OB_E_cv', 'OB_D_cv', 'OB_total_cv', 'OB_E_entropia', 'OB_D_entropia',
          'OB_total_entropia', 'OB_E_int', 'OB_D_int', 'dist_loc_seg', 'alerta', 'reamostrado', 'recorte_fora_fov_nvox', 'recorte_frac_zero',
          'bulbo_viz_frac_zero', 'bulbo_dist_bloco_zero_mm', 'bulbo_toca_borda', 'segundos',
          'pose_arfagem_graus', 'pose_giro_graus', 'pose_corrigida', 'pose_motivo', 'pose_versao', 'loc_dist_bloco_zero_mm', 'loc_zero_abaixo_frac']
CABECA = ['vic_ml', 'largura_mm', 'comprimento_mm', 'altura_mm', 'limiar', 'otsu', 'nucleo_ml', 'queda_limiar_pct']


def main():
    manifestos, saida, pastas = sys.argv[1].split(','), sys.argv[2], sys.argv[3:]
    man = {}
    for m in manifestos:
        for r in csv.DictReader(open(m, newline='')):
            man[r.get('id') or f"{r['conjunto']}_{r['participant_id'].replace('sub-', '')}"] = r
    linhas = []
    for p in pastas:
        for f in sorted(glob.glob(os.path.join(p, '*.json'))):
            sid = os.path.basename(f)[:-5]
            J = json.load(open(f))
            m = man.get(sid, {})
            row = {'id': sid, 'conjunto': m.get('conjunto', ''), 'participant_id': m.get('participant_id', ''), 'idade': m.get('idade', ''),
                   'sexo': m.get('sexo', ''), 'grupo': m.get('grupo', '')}
            row['voxel_entrada_mm'] = 'x'.join(f'{v:g}' for v in J.get('voxel_entrada_mm', []))
            for c in CAMPOS:
                row[c] = J.get(c, '')
            cab = J.get('cabeca') or {}
            for c in CABECA:
                row[c] = cab.get(c, '')
            row['cabeca_alertas'] = '; '.join(cab.get('alertas', []))
            linhas.append(row)
    with open(saida, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(linhas[0].keys()) if linhas else ['id'])
        w.writeheader()
        w.writerows(linhas)
    print(f'{len(linhas)} exames em {saida}')


if __name__ == '__main__':
    main()
