// normas.js — compara o volume do bulbo olfatório de um exame com os dados normativos (idade, sexo e tamanho da cabeça).
//
// Os coeficientes vêm de normativos/normas/normas_bulbo.json, gerado por normativos/R/normas_bulbo.R a partir de
// exames públicos de adultos saudáveis processados por este mesmo pipeline (12 modelos, grade de 0,8 mm).
// Modelo: esperado = b0 + idade·(a − c_idade) + idade2·(a − c_idade)² + [sexo M]·(sexoM + idade_sexoM·(a − c_idade))
//                    + vic_por_100mL·(VIC − c_vic)/100;   z = (medido − esperado)/dp.
// Sem medida válida da cabeça (VIC), usa-se o modelo só com idade e sexo ("sem_vic").

export const NORMAS_URL = new URL('../normativos/normas/normas_bulbo.json', import.meta.url).href;

let promessa = null;
/** Carrega (uma vez) o arquivo de normas. Devolve null se ele não existir ou estiver inválido. */
export function carregaNormas(url = NORMAS_URL) {
  if (!promessa) {
    promessa = fetch(url).then((r) => (r.ok ? r.json() : null)).then((n) => (n && n.medidas && n.centro ? n : null)).catch(() => null);
  }
  return promessa;
}

// função de distribuição da normal padrão (Abramowitz & Stegun 7.1.26; erro < 1,5e-7)
export function phi(z) {
  const x = Math.abs(z) / Math.SQRT2, t = 1 / (1 + 0.3275911 * x);
  const erf = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
}

export function esperado(co, centro, idade, sexo, vic) {
  const a = idade - centro.idade;
  let e = co.b0 + co.idade * a + (co.idade2 || 0) * a * a;
  if (sexo === 'M') e += co.sexoM + (co.idade_sexoM || 0) * a;
  if (vic != null) e += (co.vic_por_100mL || 0) * (vic - centro.vic_ml) / 100;
  return e;
}

/**
 * normas: objeto do JSON. entrada: { idade, sexo ('F'|'M'), vic_ml (ou null), volumes: { total, esquerdo, direito } em mm³ }.
 * Devolve { ok:false, motivo } ou
 * { ok:true, modelo:'com_vic'|'sem_vic', medidas:{ total|esquerdo|direito: { medido, esperado, dp, z, percentil, p5, ajustado_vic } }, avisos:[...] }.
 * ajustado_vic = volume levado ao tamanho de cabeça médio da amostra (para comparar grupos); null sem VIC.
 */
export function comparaComNormas(normas, entrada) {
  if (!normas) return { ok: false, motivo: 'Arquivo de dados normativos indisponível.' };
  const idade = Number(entrada.idade), sexo = entrada.sexo;
  if (entrada.idade === '' || entrada.idade == null || !Number.isFinite(idade) || idade <= 0 || (sexo !== 'F' && sexo !== 'M')) {
    return { ok: false, motivo: 'Preencha idade e sexo para comparar com os dados normativos.' };
  }
  const vic = Number(entrada.vic_ml);
  const usaVic = entrada.vic_ml != null && entrada.vic_ml !== '' && Number.isFinite(vic) && vic > 0;
  const chave = usaVic ? 'com_vic' : 'sem_vic';
  const avisos = [];
  const [i0, i1] = normas.validade.idade;
  if (idade < i0 || idade > i1) avisos.push(`Idade fora da faixa da amostra normativa (${i0}–${i1} anos): o valor esperado é uma extrapolação.`);
  if (usaVic) {
    const [v0, v1] = normas.validade.vic_ml;
    if (vic < v0 || vic > v1) avisos.push(`Volume intracraniano fora da faixa da amostra normativa (${v0}–${v1} mL): confira a medida da cabeça.`);
  }
  const medidas = {};
  for (const k of ['total', 'esquerdo', 'direito']) {
    const m = normas.medidas[k]?.[chave], v = Number(entrada.volumes?.[k]);
    if (!m || !Number.isFinite(v)) continue;
    const esp = esperado(m, normas.centro, idade, sexo, usaVic ? vic : null);
    const z = (v - esp) / m.dp;
    medidas[k] = {
      medido: v, esperado: esp, dp: m.dp, z, percentil: 100 * phi(z), p5: esp - 1.645 * m.dp,
      ajustado_vic: usaVic ? v - (m.vic_por_100mL || 0) * (vic - normas.centro.vic_ml) / 100 : null,
    };
  }
  return { ok: true, modelo: chave, medidas, avisos };
}

/** Texto curto do percentil ("< 1", "37", "> 99"). */
export function textoPercentil(p) {
  if (!Number.isFinite(p)) return '';
  if (p < 1) return '< 1';
  if (p > 99) return '> 99';
  return String(Math.round(p));
}
