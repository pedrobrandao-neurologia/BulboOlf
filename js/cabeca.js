// cabeca.js — tamanho da cabeça medido no próprio T2: volume intracraniano (VIC) por limiar + morfologia.
//
// Por que no T2: no T2 3D o líquor é a estrutura mais clara e a tábua interna do crânio é escura, de modo que o
// contorno da cavidade craniana (cérebro + líquor) fica bem definido. O mesmo código roda no navegador (aplicativo)
// e no Node (lote que gerou os dados normativos), para que o VIC de um exame novo seja comparável ao das normas.
//
// Entrada: a imagem na grade do pipeline (reorientada, 0–255, ~0,8 mm) — o campo `t2` devolvido por runPipeline.
// Etapas:
//   1. limiar = FATOR × limiar de Otsu (separa osso/ar de tecido e líquor); depois de uma 1ª passada, o limiar passa a
//      ser FATORP5 × percentil 5 das intensidades do encéfalo (ver medeCabeca) e as etapas 2–7 são refeitas;
//   2. erosão (vizinhança 6) de RAIO voxels -> solta o encéfalo do couro cabeludo, órbitas e nervos;
//   3. maior componente conexo; na fatia axial do seu centro de massa, o maior componente 2D é a semente;
//   4. propagação a partir da semente só "para longe" dela (para cima na metade de cima, para baixo na de baixo):
//      assim o que entra pelo canal vertebral (músculos e gordura da nuca) não consegue subir de volta;
//   5. corte inferior: a 1ª fatia axial abaixo do centro em que a área do núcleo erodido cai abaixo de AREA_CORTE
//      (forame magno); essa fatia e tudo abaixo são descartados (medula cervical);
//   6. dilatação geodésica de RAIO voxels restrita ao limiar -> devolve a superfície;
//   7. fechamento morfológico de FECHA voxels e preenchimento de buracos (substância branca escura, tronco
//      escurecido pela bobina, vasos, núcleos com ferro);
//   8. teste de estabilidade: a segmentação é refeita com o limiar 25% mais alto. Numa imagem boa o volume quase não
//      muda (mediana de 1% e máximo de 4% nos exames de validação bem medidos; 9% nos dois em que a máscara falhou).
//      Se cair mais de QUEDA_MAX (5%), a máscara estava vazando para o couro cabeludo ou a imagem tem movimento ou
//      ruído: a medida recebe um alerta e o app passa a comparar só por idade e sexo.
import { zoomsFromAffine } from './nifti.js';

export const CABECA_PARAMS = { fator: 0.5, fatorP5: 0.6, raioMm: 4.0, areaCorteMm2: 600, fechaMm: 4.0, fatorEstab: 1.25, quedaMaxPct: 5.0, versao: 2 };

function otsu(data) {
  const h = new Float64Array(256);
  for (let i = 0; i < data.length; i++) { let b = data[i] | 0; if (b < 0) b = 0; else if (b > 255) b = 255; h[b]++; }
  const n = data.length;
  let mt = 0; for (let b = 0; b < 256; b++) mt += b * h[b];
  let w = 0, mu = 0, best = -1, tb = 0;
  for (let b = 0; b < 255; b++) {
    w += h[b]; mu += b * h[b];
    if (w === 0 || w === n) continue;
    const m0 = mu / w, m1 = (mt - mu) / (n - w);
    const s = w * (n - w) * (m0 - m1) * (m0 - m1);
    if (s > best) { best = s; tb = b; }
  }
  return tb;
}

// erosão (ero=true) ou dilatação com vizinhança 6; fora do volume conta como fundo
function passo6(src, dst, nx, ny, nz, ero, restr) {
  const sxy = nx * ny;
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) {
    let o = nx * (j + ny * k);
    for (let i = 0; i < nx; i++, o++) {
      if (ero) {
        dst[o] = (src[o] && i > 0 && i < nx - 1 && j > 0 && j < ny - 1 && k > 0 && k < nz - 1 &&
          src[o - 1] && src[o + 1] && src[o - nx] && src[o + nx] && src[o - sxy] && src[o + sxy]) ? 1 : 0;
      } else {
        if (src[o]) { dst[o] = 1; continue; }
        if (restr && !restr[o]) { dst[o] = 0; continue; }
        dst[o] = ((i > 0 && src[o - 1]) || (i < nx - 1 && src[o + 1]) || (j > 0 && src[o - nx]) || (j < ny - 1 && src[o + nx]) ||
          (k > 0 && src[o - sxy]) || (k < nz - 1 && src[o + sxy])) ? 1 : 0;
      }
    }
  }
}

// maior componente (vizinhança 6) de `m`; devolve máscara nova
function maiorComponente(m, nx, ny, nz) {
  const n = m.length, sxy = nx * ny;
  const vis = new Uint8Array(n);
  const pilha = new Int32Array(n);
  let melhorSemente = -1, melhorTam = 0;
  const inunda = (s, marca, alvo) => {
    let sp = 0, tam = 0; pilha[sp++] = s; marca[s] = 1;
    while (sp) {
      const v = pilha[--sp]; tam++;
      if (alvo) alvo[v] = 1;
      const i = v % nx, j = ((v / nx) | 0) % ny, k = (v / sxy) | 0;
      let u;
      if (i > 0 && m[u = v - 1] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
      if (i < nx - 1 && m[u = v + 1] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
      if (j > 0 && m[u = v - nx] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
      if (j < ny - 1 && m[u = v + nx] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
      if (k > 0 && m[u = v - sxy] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
      if (k < nz - 1 && m[u = v + sxy] && !marca[u]) { marca[u] = 1; pilha[sp++] = u; }
    }
    return tam;
  };
  for (let s = 0; s < n; s++) if (m[s] && !vis[s]) {
    const t = inunda(s, vis, null);
    if (t > melhorTam) { melhorTam = t; melhorSemente = s; }
  }
  const out = new Uint8Array(n);
  if (melhorSemente >= 0) { vis.fill(0); inunda(melhorSemente, vis, out); }
  return { mascara: out, tamanho: melhorTam };
}

// preenche buracos: inunda o complemento a partir das bordas do volume; o que não for alcançado é interior
function preencheBuracos(m, nx, ny, nz) {
  const n = m.length, sxy = nx * ny;
  const fora = new Uint8Array(n);
  const pilha = new Int32Array(n);
  let sp = 0;
  const semeia = (v) => { if (!m[v] && !fora[v]) { fora[v] = 1; pilha[sp++] = v; } };
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) { semeia(nx * (j + ny * k)); semeia(nx - 1 + nx * (j + ny * k)); }
  for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) { semeia(i + sxy * k); semeia(i + nx * (ny - 1) + sxy * k); }
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { semeia(i + nx * j); semeia(i + nx * j + sxy * (nz - 1)); }
  while (sp) {
    const v = pilha[--sp];
    const i = v % nx, j = ((v / nx) | 0) % ny, k = (v / sxy) | 0;
    let u;
    if (i > 0 && !m[u = v - 1] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
    if (i < nx - 1 && !m[u = v + 1] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
    if (j > 0 && !m[u = v - nx] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
    if (j < ny - 1 && !m[u = v + nx] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
    if (k > 0 && !m[u = v - sxy] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
    if (k < nz - 1 && !m[u = v + sxy] && !fora[u]) { fora[u] = 1; pilha[sp++] = u; }
  }
  for (let v = 0; v < n; v++) fora[v] = fora[v] ? 0 : 1;
  return fora;
}

// Uma passada de segmentação com o limiar `lim`. Devolve a máscara e os dados do corte.
function segmenta(d, nx, ny, nz, z, lim, P) {
  const n = nx * ny * nz, sxy = nx * ny, areaVox = z[0] * z[1];
  const zm = (z[0] + z[1] + z[2]) / 3;
  const F = new Uint8Array(n);
  for (let i = 0; i < n; i++) F[i] = d[i] > lim ? 1 : 0;
  const raio = Math.max(1, Math.round(P.raioMm / zm));
  let a = new Uint8Array(n), b = new Uint8Array(n);
  passo6(F, a, nx, ny, nz, true);
  for (let r = 1; r < raio; r++) { passo6(a, b, nx, ny, nz, true); [a, b] = [b, a]; }
  const E = maiorComponente(a, nx, ny, nz).mascara;
  // fatia do centro de massa do maior componente e, nela, o maior componente 2D (seção do encéfalo)
  let sk = 0, tot = 0;
  for (let k = 0; k < nz; k++) { let c = 0; const o = sxy * k; for (let v = 0; v < sxy; v++) c += E[o + v]; sk += c * k; tot += c; }
  if (!tot) return null;
  const kc = Math.round(sk / tot);
  const pilha = new Int32Array(n);
  const R = a; R.fill(0);
  {
    const o = sxy * kc, vis = new Uint8Array(sxy);
    let melhor = -1, melhorTam = 0;
    const inunda2d = (s, marca) => {
      let sp = 0, tam = 0; pilha[sp++] = s; vis[s] = 1;
      while (sp) {
        const v = pilha[--sp]; tam++; if (marca) R[o + v] = 1;
        const i = v % nx, j = (v / nx) | 0; let u;
        if (i > 0 && E[o + (u = v - 1)] && !vis[u]) { vis[u] = 1; pilha[sp++] = u; }
        if (i < nx - 1 && E[o + (u = v + 1)] && !vis[u]) { vis[u] = 1; pilha[sp++] = u; }
        if (j > 0 && E[o + (u = v - nx)] && !vis[u]) { vis[u] = 1; pilha[sp++] = u; }
        if (j < ny - 1 && E[o + (u = v + nx)] && !vis[u]) { vis[u] = 1; pilha[sp++] = u; }
      }
      return tam;
    };
    for (let s0 = 0; s0 < sxy; s0++) if (E[o + s0] && !vis[s0]) { const t = inunda2d(s0, false); if (t > melhorTam) { melhorTam = t; melhor = s0; } }
    vis.fill(0); inunda2d(melhor, true);
  }
  // propagação direcional: no plano sempre; em z só para longe da fatia do centro
  {
    let sp = 0;
    for (let v = 0; v < sxy; v++) if (R[sxy * kc + v]) pilha[sp++] = sxy * kc + v;
    while (sp) {
      const v = pilha[--sp];
      const i = v % nx, j = ((v / nx) | 0) % ny, k = (v / sxy) | 0; let u;
      if (i > 0 && E[u = v - 1] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
      if (i < nx - 1 && E[u = v + 1] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
      if (j > 0 && E[u = v - nx] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
      if (j < ny - 1 && E[u = v + nx] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
      if (k <= kc && k > 0 && E[u = v - sxy] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
      if (k >= kc && k < nz - 1 && E[u = v + sxy] && !R[u]) { R[u] = 1; pilha[sp++] = u; }
    }
  }
  // perfil de área do núcleo erodido e corte no forame magno
  const area = new Float64Array(nz);
  for (let k = 0; k < nz; k++) { let c = 0; const o = sxy * k; for (let v = 0; v < sxy; v++) c += R[o + v]; area[k] = c * areaVox; }
  let corte = -1;
  for (let k = kc; k >= 0; k--) if (area[k] < P.areaCorteMm2) { corte = k; break; }
  if (corte >= 0) R.fill(0, 0, sxy * (corte + 1));
  let nNucleo = 0;
  for (let v = 0; v < n; v++) nNucleo += R[v];
  // dilatação geodésica (restrita ao limiar e às fatias acima do corte)
  if (corte >= 0) F.fill(0, 0, sxy * (corte + 1));
  a = R;
  for (let r = 0; r < raio; r++) { passo6(a, b, nx, ny, nz, false, F); [a, b] = [b, a]; }
  // fechamento morfológico (dilata e erode FECHA voxels): cobre reentrâncias escuras da superfície — tronco e cerebelo
  // escurecidos pela distância à bobina, seios venosos, dura — sem depender do brilho local
  const fecha = Math.max(0, Math.round(P.fechaMm / zm));
  if (fecha) {
    const orig = F; orig.set(a);
    for (let r = 0; r < fecha; r++) { passo6(a, b, nx, ny, nz, false); [a, b] = [b, a]; }
    for (let r = 0; r < fecha; r++) { passo6(a, b, nx, ny, nz, true); [a, b] = [b, a]; }
    for (let v = 0; v < n; v++) if (orig[v]) a[v] = 1;
    if (corte >= 0) a.fill(0, 0, sxy * (corte + 1));
  }
  // buracos: uma placa cheia na fatia do corte fecha o que encosta nela; depois a placa é retirada
  if (corte >= 0) a.fill(1, sxy * corte, sxy * (corte + 1));
  const M = preencheBuracos(a, nx, ny, nz);
  if (corte >= 0) M.fill(0, 0, sxy * (corte + 1));
  return { M, corte, kc, nNucleo, area, raio };
}

// Pose da cabeça na grade: a cavidade craniana é mais comprida (da frente para trás) do que alta, e a direção desse
// eixo maior, no plano sagital, diz como a cabeça está inclinada em relação à grade (arfagem, o movimento de dizer
// "sim"). Sai dos momentos de segunda ordem da máscara: 0° = eixo maior paralelo ao eixo ântero-posterior da grade;
// positivo = a frente da cavidade mais alta que a parte de trás. Conferido girando um mesmo exame em ±20°: a medida
// acompanhou o giro com erro de 1°. A rede de segmentação é sensível a essa inclinação (ver normativos/README.md).
export function poseCavidade(M, nx, ny, nz, z) {
  let n = 0, si = 0, sj = 0, sk = 0, sjj = 0, skk = 0, sjk = 0;
  for (let k = 0; k < nz; k += 2) for (let j = 0; j < ny; j += 2) {
    let o = nx * (j + ny * k);
    for (let i = 0; i < nx; i += 2, o += 2) if (M[o]) { const y = j * z[1], q = k * z[2]; n++; si += i; sj += y; sk += q; sjj += y * y; skk += q * q; sjk += y * q; }
  }
  if (n < 1000) return { arfagem: null, razao: null, centro: null };
  const my = sj / n, mz = sk / n, cyy = sjj / n - my * my, czz = skk / n - mz * mz, cyz = sjk / n - my * mz;
  const ang = 0.5 * Math.atan2(2 * cyz, cyy - czz) * 180 / Math.PI;
  const d = Math.sqrt((cyy - czz) * (cyy - czz) + 4 * cyz * cyz), l1 = (cyy + czz + d) / 2, l2 = (cyy + czz - d) / 2;
  return { arfagem: Math.round(ang * 10) / 10, razao: l2 > 0 ? Math.round(Math.sqrt(l1 / l2) * 100) / 100 : null,
    centro: [Math.round(si / n), Math.round(my / z[1]), Math.round(mz / z[2])] };
}

/**
 * t2: { dims, affine, data(Float32Array 0–255) } na grade do pipeline (eixo 2 = inferior→superior).
 * opts: { fator, fatorP5, raioMm, areaCorteMm2, fechaMm, fatorEstab (0 desliga o teste de estabilidade), quedaMaxPct,
 *         mascara: true para devolver a máscara (Uint8Array na grade de t2) }
 */
export function medeCabeca(t2, opts = {}) {
  const P = { ...CABECA_PARAMS, ...opts };
  const [nx, ny, nz] = t2.dims;
  const z = zoomsFromAffine(t2.affine);
  const vox = z[0] * z[1] * z[2];
  const n = nx * ny * nz, d = t2.data, sxy = nx * ny;
  const limOtsu = otsu(d);
  const lim1 = P.fator * limOtsu;
  let seg = segmenta(d, nx, ny, nz, z, lim1, P);
  if (!seg) throw new Error('Não foi possível delimitar a cavidade craniana nesta imagem.');
  // 2ª passada: limiar referenciado ao encéfalo. O percentil 5 das intensidades na metade superior da máscara (onde não
  // há vazamento possível) marca o tecido encefálico mais escuro; FATORP5 × p5 é o limiar mais alto que ainda mantém o
  // encéfalo inteiro, e por isso o que melhor o separa da medula óssea e dos músculos da base do crânio.
  let lim = lim1, p5 = null;
  if (P.fatorP5 > 0) {
    const h = new Float64Array(256); let tot = 0;
    for (let v = sxy * seg.kc; v < n; v++) if (seg.M[v]) { let q = d[v] | 0; if (q > 255) q = 255; h[q]++; tot++; }
    let c = 0; p5 = 0;
    for (let q = 0; q < 256; q++) { c += h[q]; if (c >= 0.05 * tot) { p5 = q; break; } }
    const lim2 = P.fatorP5 * p5;
    if (lim2 > lim1 + 0.5) {
      const seg2 = segmenta(d, nx, ny, nz, z, lim2, P);
      if (seg2) { seg = seg2; lim = lim2; }
    }
  }
  const { M, corte, kc, nNucleo, area, raio } = seg;
  // volume, caixa envolvente e contato com as bordas do campo de visão
  let cnt = 0, i0 = nx, i1 = -1, j0 = ny, j1 = -1, k0 = nz, k1 = -1;
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) {
    let o = nx * (j + ny * k);
    for (let i = 0; i < nx; i++, o++) if (M[o]) {
      cnt++; if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j; if (k < k0) k0 = k; if (k > k1) k1 = k;
    }
  }
  const r1 = (x) => Math.round(x * 10) / 10;
  const bordas = [];
  if (i0 <= 1 || i1 >= nx - 2) bordas.push('lateral');
  if (j0 <= 1) bordas.push('posterior');
  if (j1 >= ny - 2) bordas.push('anterior');
  if (k1 >= nz - 2) bordas.push('superior');
  const vic = cnt * vox / 1000;
  const alertas = [];
  // estabilidade: mesmo procedimento com o limiar mais alto
  let queda = null, vicAlto = null;
  if (P.fatorEstab > 1) {
    const s2 = segmenta(d, nx, ny, nz, z, lim * P.fatorEstab, P);
    let c2 = 0;
    if (s2) for (let v = 0; v < n; v++) c2 += s2.M[v];
    vicAlto = c2 * vox / 1000;
    queda = cnt ? 100 * (cnt - c2) / cnt : null;
    if (queda !== null && queda > P.quedaMaxPct) {
      alertas.push('medida instável: o volume cai ' + queda.toFixed(1).replace('.', ',') + '% quando o limiar sobe 25% (máscara vazando para fora do crânio, ou imagem com movimento ou ruído)');
    }
  }
  if (bordas.length) alertas.push('cavidade craniana encosta na borda do campo de visão (' + bordas.join(', ') + ')');
  if (corte < 0) alertas.push('forame magno não identificado (medula incluída até o fim da imagem)');
  if (vic < 1000 || vic > 2000) alertas.push('VIC fora da faixa plausível de adultos (1000–2000 mL): conferir a máscara');
  const pose = poseCavidade(M, nx, ny, nz, z);
  const out = {
    vic_ml: r1(vic), limiar: r1(lim), limiar_1a_passada: r1(lim1), otsu: limOtsu, p5_encefalo: p5, raio_vox: raio,
    arfagem_cavidade_graus: pose.arfagem, razao_eixos_sagital: pose.razao, centro_cavidade_vox: pose.centro,
    largura_mm: r1((i1 - i0 + 1) * z[0]), comprimento_mm: r1((j1 - j0 + 1) * z[1]), altura_mm: r1((k1 - k0 + 1) * z[2]),
    corte_k: corte, centro_k: kc, nucleo_ml: r1(nNucleo * vox / 1000),
    queda_limiar_pct: queda === null ? null : Math.round(queda * 100) / 100, vic_limiar_alto_ml: vicAlto === null ? null : r1(vicAlto),
    alertas, versao: P.versao,
  };
  if (P.mascara) out.mascara = M;
  if (P.perfil) out.perfil_nucleo_mm2 = Array.from(area, (x) => Math.round(x));
  return out;
}
