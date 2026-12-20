"""
monta_dados.py — junta os resultados dos lotes na tabela usada pelo modelo normativo.

Uso: python3 monta_dados.py <pasta_resultados> <pasta_saida> [manifesto1.csv,manifesto2.csv] [correcoes.csv] [cabeca.csv]
                                [pessoas_repetidas.csv] [inclinacao.csv]
  <pasta_resultados> contém lote_*/resumo.csv (do guarda_lote.py), lote_*/erros/ e, quando a leitura visual foi feita,
  lote_*/qc_visual.csv. Com os manifestos, os exames sem resultado também entram na tabela (excluídos, com o motivo).
  correcoes.csv (id,campo,valor,fonte): correções vindas da verificação independente; campo "excluir" retira o exame
  (o valor é o motivo), qualquer outro campo substitui o valor da coluna (idade, sexo...).
  cabeca.csv (id,vic_ml,alertas,arfagem_cavidade_graus,...): medida da cabeça refeita à parte (roda_cabeca.py);
  substitui a do lote e traz a pose da cabeça na grade em que o exame foi medido.
  pessoas_repetidas.csv (grupo,id,...,ordem_no_grupo): a mesma pessoa em conjuntos diferentes (confere_repetidos.py grupos).
  De cada grupo fica o primeiro exame, na ordem dos manifestos, que não caiu em outra regra de exclusão; os demais saem
  como pessoa_repetida e vão para a tabela de reteste (tipo entre_estudos). Se o sexo declarado diverge entre os
  exames do grupo, todos saem (sexo_conflitante).
  inclinacao.csv (id,arfagem_graus,...): inclinação da grade de aquisição (mede_inclinacao.py); só acrescenta colunas.
  Os lotes lote_x* (reprocessamento com a correção de inclinação da cabeça) valem sobre os demais; o resultado da
  primeira passada fica nas colunas *_sem_correcao. Havendo lotes lote_x*, só eles valem como medida: o exame que
  não tem resultado neles sai como erro_localizacao, erro_pipeline ou nao_processado, mesmo que a primeira passada
  tenha dado um volume (que fica só nas colunas *_sem_correcao).
Saída em <pasta_saida>:
  bulbo_normativo.csv  um exame por participante de cada conjunto (manifesto principal), com a coluna incluir (1/0) e motivo_exclusao
  reteste.csv          todos os exames das pessoas com mais de um T2 (inclui o exame principal de cada uma)
  exclusoes.csv        contagem por motivo

Regras de exclusão (a primeira que se aplicar dá o motivo). As de 1 a 4 foram fixadas antes de olhar os volumes; as
de 5 a 7 vieram do que a primeira passada mostrou (normativos/README.md) e dependem só da imagem e da concordância
entre os modelos, nunca do volume medido:
  1. sem_bulbo_rotulado        volume total igual a zero (o pipeline não rotulou nada)
  2. rotulo_na_borda           a segmentação encosta na borda do recorte de 96³
  3. desfiguracao_no_bulbo     há bloco zerado (desfiguração) a menos de 2,4 mm (3 voxels) do bulbo rotulado
  4. qc_visual_falha           a leitura visual deu nota "falha" (local errado, lado sem rótulo com bulbo visível,
                               desfiguração ou movimento na região dos bulbos)
  5. inclinacao_nao_corrigida  a pose da cabeça não pôde ser medida com segurança e o exame não foi levado à pose de
                               referência (só nos lotes da passada final)
  6. desfiguracao_sob_a_fossa  a desfiguração apagou a imagem logo abaixo da região dos bulbos (ZERO_ABAIXO_MAX).
                               Desligada (ZERO_ABAIXO_MAX = None): a medida não separou os exames ruins dos bons
  7. medida_instavel           os 12 modelos discordam: CV do volume total acima de CV_MAX. O app aplica o mesmo
                               limite antes de comparar um exame com as normas (o limite vai no arquivo de normas)
Antes delas: erro_localizacao (a rede de localização não achou a região dos bulbos, em geral por desfiguração),
erro_pipeline (outro erro), nao_processado e as exclusões de correcoes.csv. Depois delas: pessoa_repetida e sexo_conflitante.
O tamanho da cabeça (vic_ml) fica vazio quando a medida gerou alerta; esses exames continuam valendo para o modelo
sem tamanho da cabeça.
criterios.json, na pasta de saída, registra os limites usados (o R copia para o arquivo de normas).
"""
import csv
import glob
import json
import os
import statistics
import sys
from collections import Counter


QUEDA_MAX = 5.0  # % — o mesmo limite de CABECA_PARAMS.quedaMaxPct em js/cabeca.js
CV_MAX = 0.25  # CV do volume total entre os 12 modelos acima do qual a medida não entra nas normas (nem é comparada com elas no app)
ZERO_ABAIXO_MAX = None  # fração de voxels zerados na caixa logo abaixo dos bulbos (loc_zero_abaixo_frac); None = regra desligada
POSE = ('pose_arfagem_graus', 'pose_giro_graus', 'pose_corrigida', 'pose_motivo', 'pose_versao')
# colunas que guardam o resultado da primeira passada (sem correção de inclinação) dos exames reprocessados
SEM_CORRECAO = {'vol_total_sem_correcao_mm3': 'OB_total_vol_mm3', 'cv_sem_correcao': 'OB_total_cv', 'vol_sagital_sem_correcao_mm3': 'vol_sagital_mm3',
                'vol_coronal_sem_correcao_mm3': 'vol_coronal_mm3', 'vol_axial_sem_correcao_mm3': 'vol_axial_mm3'}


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
    if r.get('lote', '').startswith('lote_x') and str(r.get('pose_corrigida', '')) in ('0', 'False', 'false'):
        return 'inclinacao_nao_corrigida'
    z = r.get('loc_zero_abaixo_frac', '')
    if ZERO_ABAIXO_MAX is not None and z not in ('', None) and float(z) > ZERO_ABAIXO_MAX:
        return 'desfiguracao_sob_a_fossa'
    cv = r.get('OB_total_cv', '')
    if CV_MAX is not None and cv not in ('', None) and float(cv) > CV_MAX:
        return 'medida_instavel'
    return ''


def acha(d, chave):
    if chave in d:
        return d[chave]
    for v in d.values():
        if isinstance(v, dict) and chave in v:
            return v[chave]
    return None


def main():
    res, saida = sys.argv[1], sys.argv[2]
    manifestos = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else []
    correcoes = le(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] and os.path.exists(sys.argv[4]) else []
    cabeca = {r['id']: r for r in le(sys.argv[5])} if len(sys.argv) > 5 and os.path.exists(sys.argv[5]) else {}
    repetidas = le(sys.argv[6]) if len(sys.argv) > 6 and os.path.exists(sys.argv[6]) else []
    inclinacao = {r['id']: r for r in le(sys.argv[7])} if len(sys.argv) > 7 and os.path.exists(sys.argv[7]) else {}
    os.makedirs(saida, exist_ok=True)
    rows, qcs, erros = {}, {}, {}
    # os lotes lote_x* são o reprocessamento com a correção de inclinação da cabeça: valem sobre os demais, e o
    # resultado anterior (sem correção) fica guardado em colunas próprias
    arqs = sorted(glob.glob(os.path.join(res, 'lote_*', 'resumo.csv')), key=lambda f: (os.path.basename(os.path.dirname(f)).startswith('lote_x'), f))
    for f in arqs:
        lote = os.path.basename(os.path.dirname(f))
        for r in le(f):
            r['lote'] = lote
            ant = rows.get(r['id']) if lote.startswith('lote_x') else None
            for k, c in SEM_CORRECAO.items():
                r[k] = (ant or {}).get(c, '') if ant and not ant.get('lote', '').startswith('lote_x') else (ant or {}).get(k, '')
            # volume médio dos 4 modelos de cada plano (ordem dos modelos: 4 axiais, 4 coronais, 4 sagitais)
            r['vol_axial_mm3'] = r['vol_coronal_mm3'] = r['vol_sagital_mm3'] = r['vol_mediana_modelos_mm3'] = ''
            # pose da cabeça medida pelo pipeline e giro aplicado (vazio nos lotes anteriores à correção de inclinação)
            for k in POSE:
                r.setdefault(k, '')
            jf = os.path.join(os.path.dirname(f), 'json', r['id'] + '.json')
            if os.path.exists(jf):
                J = json.load(open(jf))
                for k in POSE:
                    v = acha(J, k)
                    r[k] = '' if v is None else (int(v) if isinstance(v, bool) else v)
                pm = acha(J, 'OB_total_vol_por_modelo')
                if pm and len(pm) == 12:
                    r['vol_axial_mm3'], r['vol_coronal_mm3'], r['vol_sagital_mm3'] = [round(statistics.mean(pm[k:k + 4]), 2) for k in (0, 4, 8)]
                    r['vol_mediana_modelos_mm3'] = round(statistics.median(pm), 2)
            rows[r['id']] = r
        q = os.path.join(os.path.dirname(f), 'qc_visual.csv')
        if os.path.exists(q):
            for x in le(q):
                qcs[x['id'].strip()] = {**{k: (v or '').strip() for k, v in x.items() if k}, '_lote': lote}
        for e in glob.glob(os.path.join(os.path.dirname(f), 'erros', '*.txt')):
            erros[os.path.basename(e)[:-4]] = open(e, errors='replace').read()
    # a leitura visual vale para a segmentação que foi lida: a de uma primeira passada não serve para o exame reprocessado
    for sid, r in rows.items():
        q = qcs.get(sid)
        r['qc_nota_sem_correcao'] = ''
        if q and r['lote'].startswith('lote_x') and not q['_lote'].startswith('lote_x'):
            r['qc_nota_sem_correcao'] = q.get('nota', '')
            del qcs[sid]
    # depois da passada final só os lotes lote_x* valem como medida: o exame que só tem resultado da primeira passada
    # (falhou ou não foi refeito com a correção de inclinação) guarda esse resultado nas colunas *_sem_correcao e sai
    # como erro_localizacao, erro_pipeline ou nao_processado
    if any(r['lote'].startswith('lote_x') for r in rows.values()):
        erros_x = {os.path.basename(e)[:-4]: open(e, errors='replace').read() for e in glob.glob(os.path.join(res, 'lote_x*', 'erros', '*.txt'))}
        mantem = {'id', 'conjunto', 'participant_id', 'idade', 'sexo', 'grupo', 'voxel_entrada_mm'}
        for sid, r in rows.items():
            if r['lote'].startswith('lote_x'):
                continue
            antes = {k: r.get(c, '') for k, c in SEM_CORRECAO.items()}
            q = qcs.pop(sid, None)
            for k in list(r):
                if k not in mantem:
                    r[k] = ''
            r.update(antes)
            r['qc_nota_sem_correcao'] = (q or {}).get('nota', '')
            txt = erros_x.get(sid)
            r['erro'] = 'nao_processado' if txt is None else ('erro_localizacao' if 'rede de localização não encontrou' in txt else 'erro_pipeline')
    colunas = []
    for r in rows.values():
        for k in r:
            if k not in colunas:
                colunas.append(k)
    for r in rows.values():
        r.setdefault('queda_limiar_pct', '')
    for m in manifestos:
        for r in le(m):
            if r['id'] in rows:
                continue
            txt = erros.get(r['id'])
            v = {c: '' for c in colunas}
            v.update({k: r.get(k, '') for k in ('id', 'conjunto', 'participant_id', 'idade', 'sexo', 'grupo')})
            v['erro'] = 'nao_processado' if txt is None else ('erro_localizacao' if 'rede de localização não encontrou' in txt else 'erro_pipeline')
            rows[r['id']] = v
    for r in rows.values():
        c = cabeca.get(r['id'])
        r['arfagem_cavidade_graus'] = (c or {}).get('arfagem_cavidade_graus', '')
        if c and not c.get('erro'):
            r['vic_ml'], r['cabeca_alertas'] = c.get('vic_ml', ''), c.get('alertas', '')
            for k in ('largura_mm', 'comprimento_mm', 'altura_mm', 'queda_limiar_pct'):
                r[k] = c.get(k, r.get(k, ''))
        # o alerta de instabilidade é refeito a partir do número, com um único limite (QUEDA_MAX), seja qual for a
        # versão do js/cabeca.js que mediu o exame
        outros = [x.strip() for x in (r.get('cabeca_alertas') or '').split(';') if x.strip() and 'medida instável' not in x]
        q = r.get('queda_limiar_pct', '')
        if q not in ('', None) and float(q) > QUEDA_MAX:
            outros.append(f'medida instável (queda de {float(q):.1f}% com o limiar 25% mais alto)')
        r['cabeca_alertas'] = '; '.join(outros)
    for r in rows.values():
        i = inclinacao.get(r['id'], {})
        r['arfagem_graus'], r['inclinacao_total_graus'] = i.get('arfagem_graus', ''), i.get('angulo_total_graus', '')
    forcada = {}
    for c in correcoes:
        if c['id'] not in rows:
            continue
        if c['campo'] == 'excluir':
            forcada[c['id']] = c['valor']
        else:
            rows[c['id']][c['campo']] = c['valor']
    # a mesma pessoa em conjuntos diferentes: fica o primeiro exame do grupo que passa nas outras regras
    grupos, grupo_de = {}, {}
    for x in sorted(repetidas, key=lambda x: (x['grupo'], int(x['ordem_no_grupo']))):
        if x['id'] in rows:
            grupos.setdefault(x['grupo'], []).append(x['id']); grupo_de[x['id']] = x['grupo']
    motivos = {sid: (forcada.get(sid) or r.get('erro') or motivo(r, qcs.get(sid))) for sid, r in rows.items()}
    for g, ids in grupos.items():
        if len({rows[i].get('sexo') for i in ids}) > 1:
            for i in ids:
                motivos[i] = motivos[i] or 'sexo_conflitante'
            continue
        fica = next((i for i in ids if not motivos[i]), None)
        for i in ids:
            if i != fica and not motivos[i]:
                motivos[i] = 'pessoa_repetida'
    principal, reteste, conta = [], [], Counter()
    for sid, r in sorted(rows.items()):
        qc = qcs.get(sid)
        m = motivos[sid]
        r['pessoa_repetida_grupo'] = grupo_de.get(sid, '')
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
        r['tipo_reteste'] = 'mesmo_estudo'
    # pessoas repetidas entre conjuntos: reteste entre estudos (meses ou anos de intervalo, protocolos às vezes diferentes)
    for g, ids in grupos.items():
        for i in ids:
            if rows[i].get('grupo') != 'reteste':
                x = dict(rows[i]); x['pessoa'] = g; x['tipo_reteste'] = 'entre_estudos'
                reteste.append(x)
    cols = []  # união das colunas, na ordem em que aparecem (lotes mais novos trazem colunas que os antigos não têm)
    for r in principal + reteste:
        for k in r:
            if k not in cols:
                cols.append(k)
    cols = cols or ['id']
    with open(os.path.join(saida, 'bulbo_normativo.csv'), 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=[c for c in cols if c not in ('pessoa', 'tipo_reteste')], extrasaction='ignore', restval='')
        w.writeheader()
        w.writerows(principal)
    if reteste:
        reteste.sort(key=lambda r: (r['pessoa'], r['id']))
        with open(os.path.join(saida, 'reteste.csv'), 'w', newline='') as fo:
            w = csv.DictWriter(fo, fieldnames=['pessoa', 'tipo_reteste'] + [c for c in cols if c not in ('pessoa', 'tipo_reteste')], extrasaction='ignore', restval='')
            w.writeheader()
            w.writerows(reteste)
    with open(os.path.join(saida, 'exclusoes.csv'), 'w', newline='') as fo:
        w = csv.writer(fo)
        w.writerow(['motivo', 'n'])
        for k, v in conta.most_common():
            w.writerow([k, v])
    with open(os.path.join(saida, 'criterios.json'), 'w') as fo:
        json.dump({'cv_max': CV_MAX, 'zero_abaixo_max': ZERO_ABAIXO_MAX, 'dist_bloco_zero_min_mm': 2.4,
                   'pose_versao': max((int(r['pose_versao']) for r in principal if str(r.get('pose_versao', '')).isdigit()), default=None)}, fo)
    print(f'{len(principal)} exames principais ({conta["incluido"]} incluídos), {len(reteste)} linhas de reteste')
    for k, v in conta.most_common():
        print(f'  {k}: {v}')


if __name__ == '__main__':
    main()
