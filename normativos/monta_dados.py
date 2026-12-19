"""
monta_dados.py — junta os resultados dos lotes na tabela usada pelo modelo normativo.

Uso: python3 monta_dados.py <pasta_resultados> <pasta_saida>
  <pasta_resultados> contém lote_*/resumo.csv (do guarda_lote.py) e, quando a leitura visual foi feita, lote_*/qc_visual.csv.
Saída em <pasta_saida>:
  bulbo_normativo.csv  um exame por pessoa (manifesto principal), com a coluna incluir (1/0) e motivo_exclusao
  reteste.csv          todos os exames das pessoas com mais de um T2 (inclui o exame principal de cada uma)
  exclusoes.csv        contagem por motivo

Regras de exclusão, fixadas antes de olhar os volumes (a primeira que se aplicar dá o motivo):
  1. sem_bulbo_rotulado     volume total igual a zero (o pipeline não rotulou nada)
  2. rotulo_na_borda        a segmentação encosta na borda do recorte de 96³
  3. desfiguracao_no_bulbo  há bloco zerado (desfiguração) a menos de 2,4 mm (3 voxels) do bulbo rotulado
  4. qc_visual_falha        a leitura visual deu nota "falha" (local errado, lado sem rótulo com bulbo visível,
                            desfiguração ou movimento na região dos bulbos)
O tamanho da cabeça (vic_ml) fica vazio quando a medida gerou alerta; esses exames continuam valendo para o modelo
sem tamanho da cabeça.
"""
import csv
import glob
import os
import sys
from collections import Counter


def le(f):
    return list(csv.DictReader(open(f, newline='')))


def motivo(r, qc):
    try:
        tot = float(r['OB_total_vol_mm3'])
    except ValueError:
        return 'sem_resultado'
    if tot <= 0:
        return 'sem_bulbo_rotulado'
    if r.get('bulbo_toca_borda') == 'True':
        return 'rotulo_na_borda'
    d = r.get('bulbo_dist_bloco_zero_mm', '')
    if d not in ('', None) and float(d) < 2.4:
        return 'desfiguracao_no_bulbo'
    if qc and qc.get('nota') == 'falha':
        return 'qc_visual_falha'
    return ''


def main():
    res, saida = sys.argv[1], sys.argv[2]
    os.makedirs(saida, exist_ok=True)
    rows, qcs = {}, {}
    for f in sorted(glob.glob(os.path.join(res, 'lote_*', 'resumo.csv'))):
        lote = os.path.basename(os.path.dirname(f))
        for r in le(f):
            r['lote'] = lote
            rows[r['id']] = r
        q = os.path.join(os.path.dirname(f), 'qc_visual.csv')
        if os.path.exists(q):
            for x in le(q):
                qcs[x['id'].strip()] = {k: (v or '').strip() for k, v in x.items()}
    principal, reteste, conta = [], [], Counter()
    for sid, r in sorted(rows.items()):
        qc = qcs.get(sid)
        m = motivo(r, qc)
        r['qc_local'], r['qc_E'], r['qc_D'], r['qc_imagem'], r['qc_nota'], r['qc_obs'] = [(qc or {}).get(k, '') for k in ('local', 'bulbo_E', 'bulbo_D', 'imagem', 'nota', 'obs')]
        r['incluir'] = 0 if m else 1
        r['motivo_exclusao'] = m
        if r.get('cabeca_alertas'):
            r['vic_ml_com_alerta'], r['vic_ml'] = r['vic_ml'], ''
        else:
            r['vic_ml_com_alerta'] = ''
        if r.get('grupo') == 'reteste':
            reteste.append(r)
        else:
            principal.append(r)
            conta[m or 'incluido'] += 1
    # o exame principal de cada pessoa com reteste também entra na tabela de reteste
    pessoas = {r['id'].rsplit('_', 1)[0] for r in reteste}
    for r in principal:
        if r['id'] in pessoas:
            reteste.append(dict(r))
    for r in reteste:
        base = r['id'] if r.get('grupo') != 'reteste' else r['id'].rsplit('_', 1)[0]
        r['pessoa'] = base
    cols = list(principal[0].keys()) if principal else ['id']
    with open(os.path.join(saida, 'bulbo_normativo.csv'), 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(principal)
    if reteste:
        reteste.sort(key=lambda r: (r['pessoa'], r['id']))
        with open(os.path.join(saida, 'reteste.csv'), 'w', newline='') as fo:
            w = csv.DictWriter(fo, fieldnames=['pessoa'] + [c for c in cols if c != 'pessoa'], extrasaction='ignore')
            w.writeheader()
            w.writerows(reteste)
    with open(os.path.join(saida, 'exclusoes.csv'), 'w', newline='') as fo:
        w = csv.writer(fo)
        w.writerow(['motivo', 'n'])
        for k, v in conta.most_common():
            w.writerow([k, v])
    print(f'{len(principal)} exames principais ({conta["incluido"]} incluídos), {len(reteste)} linhas de reteste')
    for k, v in conta.most_common():
        print(f'  {k}: {v}')


if __name__ == '__main__':
    main()
