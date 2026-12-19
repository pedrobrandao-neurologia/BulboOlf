// depura_cabeca.mjs — roda só o pré-processamento do pipeline + medeCabeca e grava a máscara para inspeção.
// Uso: node depura_cabeca.mjs <t2.nii.gz> <prefixo_saida> [fator] [raioMm] [areaCorte]
import fs from 'node:fs';
import { parseNifti, gunzipIfNeeded } from '../js/nifti.js';
import { reorientLAS, conformIntensity, needsResample, resampleToOutput } from '../js/pipeline.js';
import { medeCabeca } from '../js/cabeca.js';
const [img, pref, fator, raio, area, fecha, fp5] = process.argv.slice(2);
const raw = fs.readFileSync(img);
const vol = parseNifti(await gunzipIfNeeded(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength)));
let t2 = reorientLAS(vol);
t2 = { dims: t2.dims, affine: t2.affine, data: conformIntensity(t2.data) };
if (needsResample(t2.affine)) t2 = resampleToOutput(t2, [0.8, 0.8, 0.8]);
const t0 = Date.now();
const o = {}; if (fator) o.fator = Number(fator); if (raio) o.raioMm = Number(raio); if (area) o.areaCorteMm2 = Number(area); if (fecha !== undefined) o.fechaMm = Number(fecha); if (fp5 !== undefined) o.fatorP5 = Number(fp5);
const r = medeCabeca(t2, { ...o, mascara: true, perfil: true });
const ms = Date.now() - t0;
const m = r.mascara; delete r.mascara;
const u8 = new Uint8Array(t2.data.length); for (let i = 0; i < u8.length; i++) u8[i] = Math.round(t2.data[i]);
fs.writeFileSync(pref + '_t2.u8', u8); fs.writeFileSync(pref + '_mask.u8', m);
// perfil de área axial
const [nx, ny, nz] = t2.dims; const prof = [];
for (let k = 0; k < nz; k++) { let c = 0; for (let v = 0; v < nx * ny; v++) c += m[nx * ny * k + v]; prof.push(c); }
fs.writeFileSync(pref + '.json', JSON.stringify({ dims: t2.dims, affine: t2.affine, ms, ...r, perfil: prof }));
console.log(JSON.stringify({ arquivo: img.split('/').pop().slice(0, 40), ms, ...r }));
