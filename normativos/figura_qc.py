"""
figura_qc.py — figura de controle de qualidade de um sujeito: recorte do T2 em torno do bulbo olfatório, sem e com o
contorno da segmentação (1 = esquerdo, vermelho; 2 = direito, azul), nos planos coronal (o da planimetria), sagital e axial.
Uso: python3 figura_qc.py <saida.json do roda_sujeito> <pasta com *_crop_u8.raw e *_lab_u8.raw> <saida.png>
"""
import json
import os
import sys

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

S = 96


def main():
    jf, qcdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
    J = json.load(open(jf))
    base = os.path.join(qcdir, os.path.basename(jf)[:-5])
    t2 = np.fromfile(base + '_crop_u8.raw', dtype=np.uint8).reshape((S, S, S)).transpose(2, 1, 0)  # [x, y, z]
    lab = np.fromfile(base + '_lab_u8.raw', dtype=np.uint8).reshape((S, S, S)).transpose(2, 1, 0)
    if J.get('eixos_grade', 'LAS')[0] == 'R':  # mostra sempre em convenção radiológica: direita do sujeito à esquerda da figura
        t2, lab = t2[::-1], lab[::-1]
    tem = lab.any()
    if tem:
        xs, ys, zs = np.where(lab > 0)
        cx, cy, cz = int(round(xs.mean())), int(round(ys.mean())), int(round(zs.mean()))
        y0, y1 = ys.min(), ys.max()
    else:
        cx = cy = cz = S // 2
        y0, y1 = cy - 8, cy + 8
    w = 16  # meia-janela em voxels (12,8 mm)
    cl = lambda c: (max(0, min(S - 2 * w, c - w)), max(0, min(S - 2 * w, c - w)) + 2 * w)  # noqa: E731
    xa, xb = cl(cx)
    ya, yb = cl(cy)
    za, zb = cl(cz)
    vmax = float(np.percentile(t2[xa:xb, ya:yb, za:zb], 99.5)) or 255
    cor_js = [int(round(v)) for v in np.linspace(y0 - 2, y1 + 2, 7)]
    cor_js = [min(S - 1, max(0, j)) for j in cor_js]
    fig, ax = plt.subplots(3, 7, figsize=(21, 9.6))

    def mostra(a, img, m, tit, contorno):
        a.imshow(img.T, cmap='gray', origin='lower', vmin=0, vmax=vmax, interpolation='nearest')
        if contorno:
            for L, c in ((1, '#ff3030'), (2, '#3090ff')):
                if (m == L).any():
                    a.contour((m == L).T.astype(float), levels=[0.5], colors=c, linewidths=1.3)
        a.set_title(tit, fontsize=8)
        a.axis('off')

    for c, j in enumerate(cor_js):
        mostra(ax[0, c], t2[xa:xb, j, za:zb], lab[xa:xb, j, za:zb], f'coronal y={j}', False)
        mostra(ax[1, c], t2[xa:xb, j, za:zb], lab[xa:xb, j, za:zb], f'coronal y={j} + contorno', True)
    # sagitais pelos centros de cada bulbo e axiais
    xE = int(round(np.where(lab == 1)[0].mean())) if (lab == 1).any() else cx + 4
    xD = int(round(np.where(lab == 2)[0].mean())) if (lab == 2).any() else cx - 4
    mostra(ax[2, 0], t2[xD, ya:yb, za:zb], lab[xD, ya:yb, za:zb], f'sagital D x={xD}', False)
    mostra(ax[2, 1], t2[xD, ya:yb, za:zb], lab[xD, ya:yb, za:zb], 'sagital D + contorno', True)
    mostra(ax[2, 2], t2[xE, ya:yb, za:zb], lab[xE, ya:yb, za:zb], f'sagital E x={xE}', False)
    mostra(ax[2, 3], t2[xE, ya:yb, za:zb], lab[xE, ya:yb, za:zb], 'sagital E + contorno', True)
    mostra(ax[2, 4], t2[xa:xb, ya:yb, cz], lab[xa:xb, ya:yb, cz], f'axial z={cz}', False)
    mostra(ax[2, 5], t2[xa:xb, ya:yb, cz], lab[xa:xb, ya:yb, cz], 'axial + contorno', True)
    # visão ampla coronal (recorte inteiro) para ver desfiguração e contexto
    jm = min(S - 1, max(0, cy))
    ax[2, 6].imshow(t2[:, jm, :].T, cmap='gray', origin='lower', vmin=0, vmax=float(np.percentile(t2, 99.5)) or 255)
    if tem:
        ax[2, 6].contour((lab[:, jm, :] > 0).T.astype(float), levels=[0.5], colors='y', linewidths=0.8)
    ax[2, 6].set_title(f'coronal y={jm}, recorte inteiro (77 mm)', fontsize=8)
    ax[2, 6].axis('off')
    cab = J.get('cabeca') or {}
    plt.suptitle(
        f"{os.path.basename(jf)[:-5]}   E (vermelho) {J['OB_E_vol_mm3']:.1f}  D (azul) {J['OB_D_vol_mm3']:.1f}  total {J['OB_total_vol_mm3']:.1f} mm³   "
        f"CV {J['OB_total_cv']}  entropia {J['OB_total_entropia']}  dist. loc–seg {J['dist_loc_seg']}  alerta '{J['alerta']}'\n"
        f"zeros na vizinhança {J['bulbo_viz_frac_zero']}  dist. a bloco zerado {J['bulbo_dist_bloco_zero_mm']} mm  toca borda {J['bulbo_toca_borda']}  "
        f"voxel de entrada {J['voxel_entrada_mm']}  VIC {cab.get('vic_ml')} mL   (janela 26 mm; direita do sujeito à esquerda)", fontsize=9)
    plt.tight_layout()
    kw = {'pil_kwargs': {'quality': 72}} if out.lower().endswith(('.jpg', '.jpeg')) else {}
    plt.savefig(out, dpi=90, **kw)
    plt.close(fig)


if __name__ == '__main__':
    main()
