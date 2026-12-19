"""
confere_repetidos.py — procura a mesma pessoa em exames diferentes (no mesmo conjunto ou em conjuntos diferentes).

Conjuntos públicos do mesmo laboratório podem trazer o mesmo voluntário com identificadores diferentes; numa amostra
normativa isso contaria a pessoa duas vezes. Aqui cada T2 vira uma "impressão": a imagem é reduzida a 2 mm, recortada nos
150 mm de cima da cabeça, alinhada por transformação afim (informação mútua) a um exame de referência e lida dentro
de uma máscara fixa (os 110 mm de cima da cabeça da referência). Duas imagens da mesma pessoa ficam quase idênticas depois do alinhamento (correlação alta);
pessoas diferentes diferem no desenho dos giros e do crânio (correlação bem menor). O limiar é calibrado com os
exames repetidos da mesma pessoa (manifesto de reteste, coluna `pessoa`).

Uso:
  python3 confere_repetidos.py impressao <manifesto.csv>[,<m2.csv>...] <pasta> [--ref <id>] [--paralelo 3] [--fatia K/N]
  python3 confere_repetidos.py compara  <manifesto.csv>[,<m2.csv>...] <pasta> <pares.csv> [--limiar 0.9]
  python3 confere_repetidos.py grupos   <manifesto.csv>[,<m2.csv>...] <pasta> <pessoas_repetidas.csv>

`impressao` pode ser interrompido e relançado (pula o que já existe). Precisa de SimpleITK e numpy.
As imagens vêm de https://s3.amazonaws.com/openneuro.org/<t2_key> e são apagadas depois de lidas.
"""
import concurrent.futures as cf
import csv
import os
import sys
import urllib.parse
import urllib.request

import numpy as np

B = 'https://s3.amazonaws.com/openneuro.org/'
MM = 2.0          # resolução de trabalho
ALTURA_MM = 110   # a máscara vai do vértice até esta distância abaixo dele
RECORTE_MM = 150  # parte da cabeça usada no alinhamento (do vértice para baixo)
NVOX = 80000      # voxels sorteados dentro da máscara para a comparação


def sitk():
    import SimpleITK as s
    s.ProcessObject.SetGlobalDefaultNumberOfThreads(1)
    return s


def le_manifestos(lista):
    linhas, vistos = [], set()
    for m in lista.split(','):
        for r in csv.DictReader(open(m, newline='')):
            if r['id'] not in vistos:
                vistos.add(r['id'])
                r.setdefault('pessoa', '')
                r['pessoa'] = r['pessoa'] or r['id']
                linhas.append(r)
    return linhas


def baixa(key, dest):
    for tentativa in range(3):
        try:
            urllib.request.urlretrieve(B + urllib.parse.quote(key), dest)
            return
        except Exception:  # noqa
            if tentativa == 2:
                raise


def reduz(caminho):
    """Lê o NIfTI, põe em orientação LPS, suaviza, reamostra para 2 mm e recorta os 150 mm de cima da cabeça.
    Devolve a imagem (intensidade dividida pelo percentil 99) e o centro de massa da cabeça nesse recorte (mm)."""
    s = sitk()
    img = s.ReadImage(caminho, s.sitkFloat32)
    if img.GetDimension() == 4:
        img = img[:, :, :, 0]
    img = s.DICOMOrient(img, 'LPS')
    img = s.SmoothingRecursiveGaussian(img, 1.0)
    tam = [max(8, int(round(n * e / MM))) for n, e in zip(img.GetSize(), img.GetSpacing())]
    img = s.Resample(img, tam, s.Transform(), s.sitkLinear, img.GetOrigin(), (MM, MM, MM), img.GetDirection(), 0.0, s.sitkFloat32)
    a = s.GetArrayViewFromImage(img)
    p99 = float(np.percentile(a[a > 0], 99)) if (a > 0).any() else 1.0
    img = s.Cast(img / (p99 or 1.0), s.sitkFloat32)
    m = s.BinaryMorphologicalOpening(s.OtsuThreshold(img, 0, 1), [2, 2, 2])
    am = s.GetArrayViewFromImage(m)                    # eixos (z, y, x); em LPS o z cresce para cima
    cheias = np.where(am.sum(axis=(1, 2)) >= 100)[0]
    topo = int(cheias.max()) if cheias.size else am.shape[0] - 1
    z0 = max(0, topo - int(RECORTE_MM / MM))
    z1 = min(am.shape[0], topo + 3)
    img = img[:, :, z0:z1]
    zz, yy, xx = np.nonzero(am[z0:z1])
    centro = img.TransformContinuousIndexToPhysicalPoint((float(xx.mean()), float(yy.mean()), float(zz.mean()))) if zz.size else None
    return img, centro


def faz_referencia(pasta, linha):
    """Guarda a referência (2 mm, recortada) e os índices dos voxels da máscara: tecido acima do limiar de Otsu nos
    110 mm de cima."""
    s = sitk()
    f = os.path.join(pasta, 'tmp_ref.nii.gz')
    baixa(linha['t2_key'], f)
    ref, centro = reduz(f)
    os.remove(f)
    s.WriteImage(ref, os.path.join(pasta, 'ref.nii.gz'))
    np.save(os.path.join(pasta, 'ref_centro.npy'), np.array(centro))
    m = s.OtsuThreshold(ref, 0, 1)
    m = s.BinaryErode(m, [1, 1, 1])
    a = s.GetArrayFromImage(m).astype(bool)
    zs = np.where(a.any(axis=(1, 2)))[0]
    a[: max(0, zs.max() - int(ALTURA_MM / MM))] = False
    idx = np.flatnonzero(a)
    rng = np.random.default_rng(1)
    if idx.size > NVOX:
        idx = np.sort(rng.choice(idx, NVOX, replace=False))
    np.save(os.path.join(pasta, 'mascara_idx.npy'), idx)
    open(os.path.join(pasta, 'ref.txt'), 'w').write(linha['id'] + '\n')
    return idx.size


def registra(ref, mov, c_ref, c_mov):
    """Translação pelos centros de massa, depois rígido e afim por informação mútua, em três resoluções."""
    s = sitk()

    def roda(tx, iteracoes, passo):
        R = s.ImageRegistrationMethod()
        R.SetMetricAsMattesMutualInformation(32)
        R.SetMetricSamplingStrategy(R.RANDOM)
        R.SetMetricSamplingPercentage(0.25, 1)
        R.SetInterpolator(s.sitkLinear)
        R.SetOptimizerAsRegularStepGradientDescent(learningRate=passo, minStep=1e-3, numberOfIterations=iteracoes, relaxationFactor=0.6)
        R.SetOptimizerScalesFromPhysicalShift()
        R.SetShrinkFactorsPerLevel([4, 2, 1])
        R.SetSmoothingSigmasPerLevel([2, 1, 0])
        R.SmoothingSigmasAreSpecifiedInPhysicalUnitsOff()
        R.SetInitialTransform(tx, inPlace=True)
        R.Execute(ref, mov)
        return R.GetMetricValue()

    rig = s.Euler3DTransform()
    rig.SetCenter([float(x) for x in c_ref])
    rig.SetTranslation([float(m - r) for m, r in zip(c_mov, c_ref)])
    roda(rig, 200, 2.0)
    afim = s.AffineTransform(3)
    afim.SetCenter(rig.GetCenter())
    afim.SetMatrix(rig.GetMatrix())
    afim.SetTranslation(rig.GetTranslation())
    mi = roda(afim, 200, 1.0)
    return afim, mi


def um(args):
    linha, pasta = args
    s = sitk()
    sid = linha['id']
    saida = os.path.join(pasta, 'vetores', sid + '.npy')
    f = os.path.join(pasta, 'tmp_' + sid + ('.nii.gz' if linha['t2_key'].endswith('.gz') else '.nii'))
    try:
        baixa(linha['t2_key'], f)
        ref = s.ReadImage(os.path.join(pasta, 'ref.nii.gz'), s.sitkFloat32)
        idx = np.load(os.path.join(pasta, 'mascara_idx.npy'))
        mov, c_mov = reduz(f)
        tx, mi = registra(ref, mov, np.load(os.path.join(pasta, 'ref_centro.npy')), c_mov)
        al = s.Resample(mov, ref, tx, s.sitkLinear, 0.0, s.sitkFloat32)
        v = s.GetArrayFromImage(al).ravel()[idx].astype(np.float32)
        r = s.GetArrayFromImage(ref).ravel()[idx]
        com_ref = float(np.corrcoef(v, r)[0, 1])
        np.save(saida, v.astype(np.float16))
        m = np.array(tx.GetMatrix()).reshape(3, 3)
        return sid, '', round(-mi, 4), round(com_ref, 4), round(float(np.linalg.det(m)), 4)
    except Exception as e:  # noqa
        return sid, str(e)[:160], '', '', ''
    finally:
        if os.path.exists(f):
            os.remove(f)


def impressao(argv):
    linhas, pasta = le_manifestos(argv[0]), argv[1]
    arg = lambda n, d: argv[argv.index(n) + 1] if n in argv else d  # noqa: E731
    par, fatia, ref_id = int(arg('--paralelo', '3')), arg('--fatia', ''), arg('--ref', '')
    os.makedirs(os.path.join(pasta, 'vetores'), exist_ok=True)
    if not os.path.exists(os.path.join(pasta, 'mascara_idx.npy')):
        linha = next((x for x in linhas if x['id'] == ref_id), linhas[0])
        n = faz_referencia(pasta, linha)
        print('referência', linha['id'], 'voxels na máscara', n, flush=True)
    if fatia:
        k, n = map(int, fatia.split('/'))
        linhas = [x for i, x in enumerate(linhas) if i % n == k]
    falta = [x for x in linhas if not os.path.exists(os.path.join(pasta, 'vetores', x['id'] + '.npy'))]
    print('a fazer', len(falta), 'de', len(linhas), flush=True)
    log = os.path.join(pasta, 'registro.csv')
    novo = not os.path.exists(log)
    falhas = 0
    with open(log, 'a', newline='') as fh, cf.ProcessPoolExecutor(par) as ex:
        w = csv.writer(fh)
        if novo:
            w.writerow(['id', 'erro', 'informacao_mutua', 'r_com_referencia', 'determinante_afim'])
        for i, res in enumerate(ex.map(um, [(x, pasta) for x in falta]), 1):
            w.writerow(res)
            fh.flush()
            falhas += bool(res[1])
            print(i, len(falta), *res, flush=True)
    print('FALHARAM', falhas, 'de', len(falta))


def compara(argv):
    linhas, pasta, saida = le_manifestos(argv[0]), argv[1], argv[2]
    limiar = float(argv[argv.index('--limiar') + 1]) if '--limiar' in argv else 0.9
    tem = [x for x in linhas if os.path.exists(os.path.join(pasta, 'vetores', x['id'] + '.npy'))]
    print('exames com impressão:', len(tem), 'de', len(linhas))
    M = np.stack([np.load(os.path.join(pasta, 'vetores', x['id'] + '.npy')).astype(np.float32) for x in tem])
    M -= M.mean(axis=1, keepdims=True)
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-12
    C = M @ M.T
    n = len(tem)
    i, j = np.triu_indices(n, 1)
    r = C[i, j]
    mesma = np.array([tem[a]['pessoa'] == tem[b]['pessoa'] for a, b in zip(i, j)])
    q = lambda v: ' '.join('%.3f' % x for x in np.percentile(v, [0, 1, 50, 99, 100])) if v.size else 'sem pares'  # noqa: E731
    print('pares da mesma pessoa (declarados):', int(mesma.sum()), '| r mín p1 mediana p99 máx:', q(r[mesma]))
    print('demais pares:', int((~mesma).sum()), '| r mín p1 mediana p99 máx:', q(r[~mesma]))
    print('maiores r entre pares não declarados:', ' '.join('%.3f' % x for x in np.sort(r[~mesma])[-10:]))
    sel = np.where(mesma | (r >= limiar))[0]
    sel = sel[np.argsort(-r[sel])]
    with open(saida, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['id_a', 'id_b', 'r', 'mesma_pessoa_declarada', 'conjunto_a', 'conjunto_b', 'idade_a', 'idade_b', 'sexo_a', 'sexo_b'])
        for k in sel:
            a, b = tem[i[k]], tem[j[k]]
            w.writerow([a['id'], b['id'], '%.4f' % r[k], int(mesma[k]), a['conjunto'], b['conjunto'], a['idade'], b['idade'], a['sexo'], b['sexo']])
    achados = [(tem[i[k]]['id'], tem[j[k]]['id'], r[k]) for k in sel if not mesma[k]]
    print('pares NÃO declarados com r >= %.2f: %d' % (limiar, len(achados)))
    for a, b, v in achados:
        print('  %s  %s  r=%.3f' % (a, b, v))
    baixos = [(tem[i[k]]['id'], tem[j[k]]['id'], r[k]) for k in np.where(mesma & (r < limiar))[0]]
    if baixos:
        print('pares declarados da mesma pessoa com r abaixo do limiar (alinhamento ruim ou imagem ruim):')
        for a, b, v in baixos:
            print('  %s  %s  r=%.3f' % (a, b, v))


def grupos(argv):
    """Agrupa exames da mesma pessoa em conjuntos diferentes e grava um exame por linha, com o grupo.

    Regra (calibrada nos próprios dados; ver README): o par é da mesma pessoa quando
      r >= 0,86 (acima de qualquer par de pessoas sabidamente diferentes, cujo máximo foi 0,83), ou
      r >= 0,77, sexo igual, idades a no máximo 4 anos e r mais de 0,03 acima do maior r entre exames de sexo
      diferente daquele mesmo par de conjuntos (pares de sexo diferente não podem ser a mesma pessoa e dão a
      semelhança de fundo entre imagens do mesmo protocolo).
    Só pares de conjuntos diferentes entram; exames repetidos declarados (coluna `pessoa`) contam como um só.
    """
    linhas, pasta, saida = le_manifestos(argv[0]), argv[1], argv[2]
    tem = [x for x in linhas if os.path.exists(os.path.join(pasta, 'vetores', x['id'] + '.npy'))]
    M = np.stack([np.load(os.path.join(pasta, 'vetores', x['id'] + '.npy')).astype(np.float32) for x in tem])
    M -= M.mean(axis=1, keepdims=True)
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-12
    C = M @ M.T
    ds = np.array([x['conjunto'] for x in tem]); sx = np.array([x['sexo'] for x in tem])

    def idade(x):
        try:
            return float(x['idade'])
        except ValueError:
            return np.nan
    ag = np.array([idade(x) for x in tem])
    fundo = {}
    nomes = sorted(set(ds))
    for a in nomes:
        for b in nomes:
            if a < b:
                ia, ib = np.where(ds == a)[0], np.where(ds == b)[0]
                sub = C[np.ix_(ia, ib)]; dif = sx[ia][:, None] != sx[ib][None, :]
                fundo[(a, b)] = float(sub[dif].max()) if dif.any() else 0.0
    pai = list(range(len(tem)))

    def raiz(k):
        while pai[k] != k:
            pai[k] = pai[pai[k]]; k = pai[k]
        return k
    pares = []
    i, j = np.triu_indices(len(tem), 1)
    for a, b in zip(i[C[i, j] >= 0.77], j[C[i, j] >= 0.77]):
        if ds[a] == ds[b]:
            continue
        r = float(C[a, b]); f = fundo[tuple(sorted((ds[a], ds[b])))]
        demo = sx[a] == sx[b] and not abs(ag[a] - ag[b]) > 4
        if r >= 0.86 or (demo and r > f + 0.03):
            pares.append((tem[a]['id'], tem[b]['id'], r, f, int(demo)))
            pai[raiz(a)] = raiz(b)
    membros = {}
    for k in range(len(tem)):
        membros.setdefault(raiz(k), []).append(k)
    # exames declarados da mesma pessoa (reteste) entram no grupo do exame principal
    por_pessoa = {}
    for k, x in enumerate(tem):
        por_pessoa.setdefault(x['pessoa'], []).append(k)
    ordem = {x['id']: n for n, x in enumerate(linhas)}        # ordem dos manifestos: quem vem antes é mantido
    n_g = 0
    with open(saida, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['grupo', 'id', 'conjunto', 'idade', 'sexo', 'ordem_no_grupo', 'r_max_no_grupo', 'demografia_bate'])
        for g in sorted(membros.values(), key=lambda g: min(ordem[tem[k]['id']] for k in g)):
            if len({tem[k]['pessoa'] for k in g}) < 2:
                continue
            n_g += 1
            g = sorted(g, key=lambda k: ordem[tem[k]['id']])
            bate = int(len({sx[k] for k in g}) == 1 and not (np.nanmax(ag[g]) - np.nanmin(ag[g]) > 4))
            for n, k in enumerate(g):
                rm = max(float(C[k, q]) for q in g if q != k)
                w.writerow(['rep%02d' % n_g, tem[k]['id'], ds[k], tem[k]['idade'], sx[k], n + 1, '%.3f' % rm, bate])
    with open(os.path.splitext(saida)[0] + '_pares.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['id_a', 'id_b', 'r', 'maior_r_sexo_diferente_no_par_de_conjuntos', 'sexo_e_idade_batem'])
        for a, b, r, f, d in sorted(pares, key=lambda t: -t[2]):
            w.writerow([a, b, '%.3f' % r, '%.3f' % f, d])
    print(len(pares), 'pares da mesma pessoa em conjuntos diferentes;', n_g, 'pessoas repetidas')


if __name__ == '__main__':
    if len(sys.argv) < 4 or sys.argv[1] not in ('impressao', 'compara', 'grupos'):
        sys.exit(__doc__)
    {'impressao': impressao, 'compara': compara, 'grupos': grupos}[sys.argv[1]](sys.argv[2:])
