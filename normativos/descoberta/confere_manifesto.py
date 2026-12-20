"""
confere_manifesto.py — lê o cabeçalho NIfTI (primeiros 64 kB) de cada T2w de um manifesto e acrescenta dimensões e voxel.
Uso: python3 confere_manifesto.py manifesto.csv   (regrava o arquivo com as colunas dim_x..voxel_z e ok_protocolo)
ok_protocolo = 1 se os três voxels estão entre 0,65 e 0,86 mm e o campo de visão cobre ≥ 150 mm em cada eixo.
"""
import concurrent.futures as cf
import csv
import sys

from varre_openneuro import cabecalho


def um(row):
    try:
        dims, pix, nvol = cabecalho(row['t2_key'])
        fov = [d * p for d, p in zip(dims, pix)]
        row.update(dim_x=dims[0], dim_y=dims[1], dim_z=dims[2], voxel_x=pix[0], voxel_y=pix[1], voxel_z=pix[2], n_vol=nvol,
                   ok_protocolo=int(all(0.65 <= p <= 0.86 for p in pix) and min(fov) >= 150 and nvol == 1))
    except Exception as e:  # noqa
        row.update(dim_x='', dim_y='', dim_z='', voxel_x='', voxel_y='', voxel_z='', n_vol='', ok_protocolo='', obs=(row.get('obs', '') + f' ERRO_CABECALHO {str(e)[:60]}').strip())
    return row


def main():
    p = sys.argv[1]
    rows = list(csv.DictReader(open(p, newline='')))
    with cf.ThreadPoolExecutor(12) as ex:
        rows = list(ex.map(um, rows))
    campos = list(rows[0].keys())
    for c in ['dim_x', 'dim_y', 'dim_z', 'voxel_x', 'voxel_y', 'voxel_z', 'n_vol', 'ok_protocolo']:
        if c not in campos:
            campos.append(c)
    w = csv.DictWriter(open(p, 'w', newline=''), fieldnames=campos)
    w.writeheader()
    w.writerows(rows)
    ok = sum(str(r.get('ok_protocolo')) == '1' for r in rows)
    print(f'{p}: {len(rows)} linhas, {ok} dentro do protocolo')


if __name__ == '__main__':
    main()
