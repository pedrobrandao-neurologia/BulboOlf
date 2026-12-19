#!/usr/bin/env python3
"""mede_inclinacao.py — lê só o cabeçalho NIfTI de cada exame do manifesto (primeiros 64 kB do arquivo no S3 do OpenNeuro)
e grava a inclinação da grade de aquisição em relação aos eixos do aparelho.

Por que importa: o método original (e o app) só realinha a imagem aos eixos do aparelho quando precisa mudar a
resolução; exames que já vêm em 0,8 mm entram na rede na grade nativa. Se a grade foi adquirida inclinada, a cabeça
aparece rodada para a rede.

Uso: python3 mede_inclinacao.py <manifesto1.csv,manifesto2.csv,...> <saida.csv> [--paralelo 8]
Colunas: id, dims, voxel_mm, orientacao, fonte (sform|qform), arfagem_graus (rotação em torno do eixo esquerda-direita;
positivo = grade inclinada com a frente para cima), rolagem_graus, guinada_graus, angulo_total_graus, precisa_reamostrar
(voxel fora de 0,8 mm ± 5%, caso em que o método já realinha a imagem), erro.
"""
import sys, csv, zlib, struct, math, subprocess, concurrent.futures as cf

BASE = 'https://s3.amazonaws.com/openneuro.org/'

def cabecalho(key):
    r = subprocess.run(['curl', '-sS', '--fail', '--retry', '3', '-r', '0-65535', BASE + key], capture_output=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError('download: ' + r.stderr.decode('utf8', 'replace')[:120])
    raw = r.stdout
    if key.endswith('.gz'):
        raw = zlib.decompressobj(31).decompress(raw, 4096)
    if len(raw) < 348:
        raise RuntimeError('cabeçalho curto')
    return raw[:348]

def affine(h):
    end = '<' if struct.unpack('<i', h[:4])[0] == 348 else '>'
    dim = struct.unpack(end + '8h', h[40:56]); pix = struct.unpack(end + '8f', h[76:108])
    qcode, scode = struct.unpack(end + '2h', h[252:256])
    if scode > 0:
        rows = [struct.unpack(end + '4f', h[280 + 16 * i: 296 + 16 * i]) for i in range(3)]
        A = [list(r[:3]) for r in rows]; fonte = 'sform'
    elif qcode > 0:
        b, c, d = struct.unpack(end + '3f', h[256:268]); a = math.sqrt(max(0.0, 1 - b * b - c * c - d * d))
        R = [[a*a+b*b-c*c-d*d, 2*(b*c-a*d), 2*(b*d+a*c)], [2*(b*c+a*d), a*a+c*c-b*b-d*d, 2*(c*d-a*b)], [2*(b*d-a*c), 2*(c*d+a*b), a*a+d*d-b*b-c*c]]
        qfac = -1.0 if pix[0] < 0 else 1.0
        z = [pix[1], pix[2], pix[3] * qfac]
        A = [[R[i][j] * z[j] for j in range(3)] for i in range(3)]; fonte = 'qform'
    else:
        A = [[pix[1], 0, 0], [0, pix[2], 0], [0, 0, pix[3]]]; fonte = 'sem_orientacao'
    return dim[1:4], A, fonte

def analisa(A):
    zoom = [math.sqrt(sum(A[i][j] ** 2 for i in range(3))) for j in range(3)]
    C = [[A[i][j] / zoom[j] for j in range(3)] for i in range(3)]          # cossenos: colunas = eixos da grade no mundo (RAS)
    # reordena as colunas para o eixo do mundo mais próximo (como nibabel.io_orientation) e acerta o sinal
    livres = [0, 1, 2]; P = [None] * 3; cod = [''] * 3
    for j in sorted(range(3), key=lambda j: -max(abs(C[i][j]) for i in range(3))):
        i = max(livres, key=lambda i: abs(C[i][j])); livres.remove(i)
        s = 1.0 if C[i][j] >= 0 else -1.0
        P[i] = [s * C[k][j] for k in range(3)]; cod[j] = 'RAS'[i] if s > 0 else 'LPI'[i]
    R = [[P[j][i] for j in range(3)] for i in range(3)]                   # rotação residual, perto da identidade
    arf = math.degrees(math.atan2(R[2][1], R[2][2]))
    rol = math.degrees(math.atan2(-R[2][0], math.hypot(R[2][1], R[2][2])))
    gui = math.degrees(math.atan2(R[1][0], R[0][0]))
    tot = math.degrees(math.acos(max(-1.0, min(1.0, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))))
    return zoom, ''.join(cod), arf, rol, gui, tot

def um(row):
    out = {'id': row['id']}
    try:
        dims, A, fonte = affine(cabecalho(row['t2_key']))
        zoom, cod, arf, rol, gui, tot = analisa(A)
        out.update(dims='x'.join(map(str, dims)), voxel_mm='x'.join('%.3g' % z for z in zoom), orientacao=cod, fonte=fonte,
                   arfagem_graus='%.1f' % arf, rolagem_graus='%.1f' % rol, guinada_graus='%.1f' % gui, angulo_total_graus='%.1f' % tot,
                   precisa_reamostrar=int(not all(abs(z - 0.8) <= 1e-8 + 0.04 for z in zoom)), erro='')
    except Exception as e:
        out['erro'] = str(e)[:150]
    return out

def main():
    mans, saida = sys.argv[1].split(','), sys.argv[2]
    par = int(sys.argv[sys.argv.index('--paralelo') + 1]) if '--paralelo' in sys.argv else 8
    rows, vistos = [], set()
    for m in mans:
        for r in csv.DictReader(open(m, newline='')):
            if r['id'] not in vistos: vistos.add(r['id']); rows.append(r)
    cols = ['id', 'dims', 'voxel_mm', 'orientacao', 'fonte', 'arfagem_graus', 'rolagem_graus', 'guinada_graus', 'angulo_total_graus', 'precisa_reamostrar', 'erro']
    with cf.ThreadPoolExecutor(par) as ex: res = list(ex.map(um, rows))
    with open(saida, 'w', newline='') as f:
        w = csv.DictWriter(f, cols); w.writeheader(); [w.writerow(r) for r in res]
    print(len(res), 'exames;', sum(1 for r in res if r.get('erro')), 'erros')

if __name__ == '__main__':
    main()
