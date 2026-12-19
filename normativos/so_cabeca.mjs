// so_cabeca.mjs — mede só a cabeça (volume intracraniano e dimensões) num T2, com o mesmo pré-processamento do pipeline.
// Uso: node so_cabeca.mjs <t2.nii[.gz]>   (imprime um JSON numa linha)
import fs from 'node:fs';
import { parseNifti, gunzipIfNeeded, zoomsFromAffine } from '../js/nifti.js';
import { reorientLAS, conformIntensity, needsResample, resampleToOutput } from '../js/pipeline.js';
import { medeCabeca } from '../js/cabeca.js';
const img = process.argv[2];
const raw = fs.readFileSync(img);
const vol = parseNifti(await gunzipIfNeeded(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength)));
const voxel = zoomsFromAffine(vol.affine).map((v) => +v.toFixed(4));
let t2 = reorientLAS(vol);
t2 = { dims: t2.dims, affine: t2.affine, data: conformIntensity(t2.data) };
const reamostrado = needsResample(t2.affine);
if (reamostrado) t2 = resampleToOutput(t2, [0.8, 0.8, 0.8]);
const t0 = Date.now();
const r = medeCabeca(t2);
console.log(JSON.stringify({ voxel_entrada_mm: voxel, reamostrado, dims_08: t2.dims, ms: Date.now() - t0, ...r }));
