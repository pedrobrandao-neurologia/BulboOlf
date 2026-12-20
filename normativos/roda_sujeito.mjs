// roda_sujeito.mjs — executa o MESMO js/pipeline.js do aplicativo fora do navegador (Node + ONNX Runtime nativo).
// Uso: node roda_sujeito.mjs <t2.nii[.gz]> <saida.json> [--labels saida_labels.nii.gz] [--qc pasta_qc] [--mode all|1..4] [--threads N] [--sem-pose] [--pose-alvo G]
// --sem-pose desliga a correção da inclinação da cabeça (resultado idêntico ao do código original).
// Grava volumes, estatísticas do ensemble e métricas de qualidade (inclusive checagem de desfiguração perto do bulbo).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as ort from 'onnxruntime-node';
import { parseNifti, gunzipIfNeeded, writeNifti, gzip, zoomsFromAffine } from '../js/nifti.js';
import { runPipeline, axCodes } from '../js/pipeline.js';
import { medeCabeca } from '../js/cabeca.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const [img, outJson] = args;
if (!img || !outJson) { console.error('uso: node roda_sujeito.mjs <t2.nii.gz> <saida.json> [--labels f] [--qc dir] [--mode all] [--threads N]'); process.exit(2); }
const modelDir = opt('--models', path.join(here, '..', 'models'));
const threads = Number(opt('--threads', 4));
const modeArg = opt('--mode', 'all');
const mode = modeArg === 'all' ? 'all' : Number(modeArg);

// Uma sessão por vez, como no worker do aplicativo: os modelos rodam em sequência e cada sessão retém seu pico de memória
// (a autoatenção em 96x96 usa ~340 MB por fatia).
let sessao = null, nomeSessao = null;
async function runner(name, input, n) {
  if (nomeSessao !== name) {
    if (sessao) { try { await sessao.release(); } catch {} }
    sessao = await ort.InferenceSession.create(path.join(modelDir, name + '.onnx'),
      { executionProviders: ['cpu'], intraOpNumThreads: threads, interOpNumThreads: 1, graphOptimizationLevel: 'all',
        extra: { session: { set_denormal_as_zero: '1' } } });
    nomeSessao = name;
  }
  const S = Math.round(Math.sqrt(input.length / (3 * n)));
  const out = await sessao.run({ input: new ort.Tensor('float32', input, [n, 3, S, S]) });
  const d = out.logits.data;
  return d instanceof Float32Array ? d : Float32Array.from(d);
}

// --pose-alvo G: experimento de calibração — leva a cabeça à pose G (graus), seja qual for a pose de origem
const alvoExp = opt('--pose-alvo', null);
const ordemExp = opt('--pose-ordem', null); // 1 = trilinear, 3 = cúbica (só na reamostragem da correção de inclinação)
const gradeExp = opt('--pose-grade', null); // LAS ou RAS: orientação da grade depois da correção de inclinação
const poseExp = alvoExp === null && ordemExp === null && gradeExp === null ? undefined
  : { ...(alvoExp === null ? {} : { alvoGraus: Number(alvoExp), minGraus: Number(alvoExp), maxGraus: Number(alvoExp) }), ...(ordemExp === null ? {} : { ordem: Number(ordemExp) }),
    ...(gradeExp === null ? {} : { grade: gradeExp }) };
const t0 = Date.now();
const raw = fs.readFileSync(img);
const buf = await gunzipIfNeeded(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
const vol = parseNifti(buf);
const inputZooms = zoomsFromAffine(vol.affine);
const tempos = {}; let estagio = null, tEst = Date.now();
const res = await runPipeline(vol, { mode, localization: 'auto', runner, batchLoc: 8, batchSeg: Number(opt('--batch-seg', 2)), corrigirPose: !args.includes('--sem-pose'), pose: poseExp,
  onProgress: (p) => { if (p.stage !== estagio) { if (estagio) tempos[estagio] = +((Date.now() - tEst) / 1000).toFixed(1); estagio = p.stage; tEst = Date.now(); } } });

// ---- métricas de qualidade adicionais (não alteram o resultado do pipeline) ----
const S = 96, crop = res.crop, lab = res.labels;
// 1) fração de voxels exatamente zero no recorte 96³ e numa vizinhança de 8 mm (10 voxels) do bulbo: indica desfiguração/recorte
let zeroCrop = 0; for (let i = 0; i < crop.length; i++) if (crop[i] === 0) zeroCrop++;
let bb = null;
for (let k = 0; k < S; k++) for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) if (lab[i + S * (j + S * k)]) {
  if (!bb) bb = [i, i, j, j, k, k];
  else { bb[0] = Math.min(bb[0], i); bb[1] = Math.max(bb[1], i); bb[2] = Math.min(bb[2], j); bb[3] = Math.max(bb[3], j); bb[4] = Math.min(bb[4], k); bb[5] = Math.max(bb[5], k); }
}
let zeroNear = null, nNear = 0, toca = null, distZero = null;
if (bb) {
  const m = 10; let z = 0;
  for (let k = Math.max(0, bb[4] - m); k <= Math.min(S - 1, bb[5] + m); k++) for (let j = Math.max(0, bb[2] - m); j <= Math.min(S - 1, bb[3] + m); j++) for (let i = Math.max(0, bb[0] - m); i <= Math.min(S - 1, bb[1] + m); i++) { nNear++; if (crop[i + S * (j + S * k)] === 0) z++; }
  zeroNear = z / nNear;
  // 2) a segmentação encosta na borda do recorte?
  toca = bb[0] === 0 || bb[2] === 0 || bb[4] === 0 || bb[1] === S - 1 || bb[3] === S - 1 || bb[5] === S - 1;
  // 3) distância (mm) do bulbo ao bloco de zeros mais próximo com ≥ 27 voxels zero contíguos (cubo 3³ todo zero)
  const isZeroBlock = (i, j, k) => { for (let c = -1; c <= 1; c++) for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const x = i + a, y = j + b, w = k + c; if (x < 0 || y < 0 || w < 0 || x >= S || y >= S || w >= S) continue; if (crop[x + S * (y + S * w)] !== 0) return false; } return true; };
  const zb = [];
  for (let k = 0; k < S; k++) for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) if (crop[i + S * (j + S * k)] === 0 && isZeroBlock(i, j, k)) zb.push(i, j, k);
  if (zb.length) {
    let best = Infinity;
    for (let k = bb[4]; k <= bb[5]; k++) for (let j = bb[2]; j <= bb[3]; j++) for (let i = bb[0]; i <= bb[1]; i++) if (lab[i + S * (j + S * k)]) {
      for (let q = 0; q < zb.length; q += 3) { const d = (zb[q] - i) ** 2 + (zb[q + 1] - j) ** 2 + (zb[q + 2] - k) ** 2; if (d < best) best = d; }
    }
    distZero = Math.sqrt(best) * 0.8;
  }
}
// 3b) desfiguração perto da fossa olfatória, medida a partir do centro da localização (que fica no centro do recorte)
// e por isso independente de a segmentação ter dado certo: distância ao bloco de zeros mais próximo e fração de
// zeros numa caixa logo abaixo do centro (±9,6 mm para os lados, de 12 mm atrás a 16 mm à frente, de 2,4 a 14,4 mm
// abaixo), onde ficam a lâmina crivosa e o teto da cavidade nasal. Na grade do pipeline j cresce para a frente e
// k para cima; com a inclinação corrigida, "abaixo" tem o mesmo sentido anatômico em todos os exames.
let locDistZero = null, locZeroAbaixo = null;
{
  const isZeroBlock = (i, j, k) => { for (let c = -1; c <= 1; c++) for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const x = i + a, y = j + b, w = k + c; if (x < 0 || y < 0 || w < 0 || x >= S || y >= S || w >= S) return false; if (crop[x + S * (y + S * w)] !== 0) return false; } return true; };
  let best = Infinity;
  for (let k = 1; k < S - 1; k++) for (let j = 1; j < S - 1; j++) for (let i = 1; i < S - 1; i++) {
    const d = (i - 48) ** 2 + (j - 48) ** 2 + (k - 48) ** 2;
    if (d < best && crop[i + S * (j + S * k)] === 0 && isZeroBlock(i, j, k)) best = d;
  }
  if (best < Infinity) locDistZero = +(Math.sqrt(best) * 0.8).toFixed(2);
  let z = 0, n = 0;
  for (let k = 48 - 18; k <= 48 - 3; k++) for (let j = 48 - 15; j <= 48 + 20; j++) for (let i = 48 - 12; i <= 48 + 12; i++) { n++; if (crop[i + S * (j + S * k)] === 0) z++; }
  locZeroAbaixo = +(z / n).toFixed(5);
}
const R = res.stats.rows;
// 4) tamanho da cabeça (mesmo código do aplicativo)
// (o pipeline já mediu a cabeça antes de corrigir a inclinação; só mede aqui se ele não mediu)
let cabeca = res.cabeca;
if (!cabeca) { try { cabeca = medeCabeca(res.t2); } catch (e) { cabeca = { erro: String(e.message || e) }; } }

const out = {
  arquivo: path.basename(img), dims_entrada: vol.dims, voxel_entrada_mm: inputZooms.map((z) => +z.toFixed(4)), reamostrado: res.resampled,
  dims_08: res.t2.dims, eixos_grade: axCodes(res.t2.affine).join(''), n_modelos: res.nModels, modo: res.mode,
  OB_E_vol_mm3: R.Left_OB.Volume_mm3, OB_D_vol_mm3: R.Right_OB.Volume_mm3, OB_total_vol_mm3: R.Total_OB.Volume_mm3,
  OB_E_nvox: R.Left_OB.NVoxels, OB_D_nvox: R.Right_OB.NVoxels,
  OB_E_int: R.Left_OB.normMean, OB_D_int: R.Right_OB.normMean,
  OB_E_entropia: R.Left_OB.Entropy, OB_D_entropia: R.Right_OB.Entropy, OB_total_entropia: R.Total_OB.Entropy,
  OB_E_cv: R.Left_OB.CV, OB_D_cv: R.Right_OB.CV, OB_total_cv: R.Total_OB.CV,
  OB_total_vol_por_modelo: R.Total_OB.perModelVolumes,
  dist_loc_seg: res.stats.locSegDist, alerta: res.stats.flag || '',
  loc_xyz_08: res.xyz, loc_ras: res.cmRas.slice(0, 3).map((v) => +v.toFixed(2)), loc_roi_nvox: res.locInfo.roiNVoxels,
  recorte_fora_fov_nvox: res.outsideVoxels, recorte_frac_zero: +(zeroCrop / crop.length).toFixed(5),
  bulbo_viz_frac_zero: zeroNear === null ? null : +zeroNear.toFixed(5), bulbo_dist_bloco_zero_mm: distZero === null ? null : +distZero.toFixed(2), bulbo_toca_borda: toca,
  loc_dist_bloco_zero_mm: locDistZero, loc_zero_abaixo_frac: locZeroAbaixo,
  pose_arfagem_graus: res.pose.arfagem_graus, pose_giro_graus: res.pose.giro_graus, pose_corrigida: res.pose.corrigida, pose_motivo: res.pose.motivo || '', pose_alvo_graus: res.pose.alvo_graus, pose_versao: res.pose.versao,
  cabeca, tempos, segundos: +((Date.now() - t0) / 1000).toFixed(1),
};
fs.writeFileSync(outJson, JSON.stringify(out, null, 1));

const labOut = opt('--labels', null);
if (labOut) {
  const nii = writeNifti({ dims: res.cropDims, affine: res.cropAffine, data: res.labels, datatype: 2, descrip: 'BulboOlf 1=E 2=D' });
  fs.writeFileSync(labOut, labOut.endsWith('.gz') ? await gzip(new Uint8Array(nii)) : new Uint8Array(nii));
}
const qcDir = opt('--qc', null);
if (qcDir) { // recorte 96³ (uint8) + rótulos crus, para gerar as figuras de controle de qualidade
  fs.mkdirSync(qcDir, { recursive: true });
  const base = path.join(qcDir, path.basename(outJson, '.json'));
  const u8 = new Uint8Array(crop.length); for (let i = 0; i < u8.length; i++) u8[i] = Math.round(crop[i]);
  fs.writeFileSync(base + '_crop_u8.raw', u8); fs.writeFileSync(base + '_lab_u8.raw', res.labels);
}
console.log(JSON.stringify({ arquivo: out.arquivo, E: out.OB_E_vol_mm3, D: out.OB_D_vol_mm3, total: out.OB_total_vol_mm3, cv: out.OB_total_cv, alerta: out.alerta, s: out.segundos }));
