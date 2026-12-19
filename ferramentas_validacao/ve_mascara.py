"""ve_mascara.py — figura de conferência da máscara intracraniana gerada por normativos/depura_cabeca.mjs.
Uso: python3 ve_mascara.py <prefixo> <saida.png>"""
import json
import sys

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

pref, out = sys.argv[1], sys.argv[2]
J = json.load(open(pref + '.json'))
nx, ny, nz = J['dims']
t2 = np.fromfile(pref + '_t2.u8', dtype=np.uint8).reshape((nz, ny, nx)).transpose(2, 1, 0)
m = np.fromfile(pref + '_mask.u8', dtype=np.uint8).reshape((nz, ny, nx)).transpose(2, 1, 0)
fig, ax = plt.subplots(3, 5, figsize=(20, 12.5))
ks = np.where(m.any(axis=(0, 1)))[0]
js = np.where(m.any(axis=(0, 2)))[0]
iis = np.where(m.any(axis=(1, 2)))[0]
for r, (axn, rng) in enumerate([(0, iis), (1, js), (2, ks)]):
    for c, fr in enumerate([0.12, 0.32, 0.5, 0.68, 0.88]):
        i = int(rng[0] + fr * (rng[-1] - rng[0]))
        ax[r, c].imshow(np.take(t2, i, axis=axn).T, cmap='gray', origin='lower', vmin=0, vmax=200)
        ax[r, c].contour(np.take(m, i, axis=axn).T, levels=[0.5], colors='r', linewidths=0.7)
        ax[r, c].axis('off')
plt.suptitle(f"{pref.split('/')[-1]}  VIC={J['vic_ml']} mL  otsu={J['otsu']} limiar={J['limiar']}  corte_k={J['corte_k']}  alertas={J['alertas']}", fontsize=10)
plt.tight_layout()
plt.savefig(out, dpi=50)
