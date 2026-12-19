"""
espia_t2.py — baixa UM T2w do OpenNeuro para uma pasta temporária, gera uma figura de inspeção (PNG) e apaga o download.
Serve para conferir a olho: cabeça inteira? desfigurada (face removida)? a fossa olfatória (acima da lâmina crivosa,
atrás do seio frontal, entre as órbitas) está preservada?
Uso: python3 -I espia_t2.py <key no bucket openneuro.org> <saida.png>
"""
import os
import shutil
import sys
import tempfile
import urllib.parse
import urllib.request

import matplotlib
import nibabel as nib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

B = 'https://s3.amazonaws.com/openneuro.org/'


def main():
    key, out = sys.argv[1], sys.argv[2]
    tmp = tempfile.mkdtemp(prefix='espia_', dir=os.environ.get('ESPIA_TMP'))
    try:
        f = os.path.join(tmp, 'img.nii.gz' if key.endswith('.gz') else 'img.nii')
        urllib.request.urlretrieve(B + urllib.parse.quote(key), f)
        img = nib.as_closest_canonical(nib.load(f))
        d = np.asarray(img.dataobj, dtype=np.float32)
        if d.ndim > 3:
            d = d[..., 0]
        z = img.header.get_zooms()[:3]
        hi = np.percentile(d, 99.7) or 1
        nx, ny, nz = d.shape
        zeros = float((d == 0).mean())
        # quadrante ântero-inferior (face): fração de zeros exatos
        face = d[:, int(ny * 0.7):, : int(nz * 0.45)]
        print(f'dims {d.shape} voxel {tuple(round(float(v), 3) for v in z)} FOV_mm {tuple(round(float(a * b)) for a, b in zip(d.shape, z))}')
        print(f'fracao de zeros exatos: volume {zeros:.3f}; quadrante antero-inferior (face) {float((face == 0).mean()):.3f}')
        fig, ax = plt.subplots(2, 4, figsize=(20, 10))
        sag = [0.5, 0.5 - 6 / (nx * z[0]), 0.5 + 6 / (nx * z[0]), 0.35]
        for c, fr in enumerate(sag):
            i = int(nx * fr)
            ax[0, c].imshow(d[i].T, cmap='gray', origin='lower', vmin=0, vmax=hi, aspect=z[2] / z[1])
            ax[0, c].set_title(f'sagital x={i} (anterior à direita)')
        for c, fr in enumerate([0.62, 0.70, 0.78]):
            j = int(ny * fr)
            ax[1, c].imshow(d[:, j].T, cmap='gray', origin='lower', vmin=0, vmax=hi, aspect=z[2] / z[0])
            ax[1, c].set_title(f'coronal y={j} ({int(fr * 100)}% p→a)')
        k = int(nz * 0.42)
        ax[1, 3].imshow(d[:, :, k].T, cmap='gray', origin='lower', vmin=0, vmax=hi, aspect=z[1] / z[0])
        ax[1, 3].set_title(f'axial z={k}')
        for a in ax.ravel():
            a.axis('off')
        plt.suptitle(key, fontsize=9)
        plt.tight_layout()
        plt.savefig(out, dpi=55)
        print('figura:', out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
