#!/usr/bin/env Rscript
# normas_bulbo.R — dados normativos do volume do bulbo olfatório medido pelo BulboOlf
# Normatização por idade, sexo e tamanho da cabeça (volume intracraniano medido no próprio T2).
#
# Uso: Rscript normativos/R/normas_bulbo.R <dados/bulbo_normativo.csv> <pasta_saida> [dados/reteste.csv] [vic_validacao.csv]
# Saídas: normas_bulbo.json (coeficientes usados pelo app), relatorio.txt, tabelas CSV e figuras PNG.
#
# Modelo: volume = b0 + b_idade*(idade - c_idade) + b_sexoM*(sexo == "M") + b_vic*(VIC - c_vic) + erro,
# com intercepto aleatório por conjunto de dados (lme4). O escore z de um exame novo usa os efeitos fixos e o
# desvio-padrão total (entre conjuntos + residual), porque um exame novo vem de um aparelho que não está na amostra.
# Termos extras (idade², idade×sexo) só entram se baixarem o BIC do modelo linear em mais de 2 unidades (MARGEM_BIC).

suppressPackageStartupMessages({ library(lme4); library(mgcv); library(quantreg); library(ggplot2); library(jsonlite) })
invisible(suppressWarnings(Sys.setlocale("LC_CTYPE", "C.UTF-8"))); options(width = 220)
args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) stop("uso: Rscript normas_bulbo.R <bulbo_normativo.csv> <pasta_saida> [reteste.csv] [vic_validacao.csv]")
arq <- args[1]; saida <- args[2]
dir.create(saida, showWarnings = FALSE, recursive = TRUE)
rel <- file(file.path(saida, "relatorio.txt"), open = "wt")
diz <- function(...) { txt <- paste0(...); cat(txt, "\n", sep = ""); cat(txt, "\n", sep = "", file = rel) }
mostra <- function(x) { out <- capture.output(print(x)); cat(out, sep = "\n"); cat(out, sep = "\n", file = rel) }

crit <- tryCatch(fromJSON(file.path(dirname(arq), "criterios.json")), error = function(e) list())
d0 <- read.csv(arq, stringsAsFactors = FALSE)
d0$idade <- as.numeric(d0$idade); d0$vic_ml <- suppressWarnings(as.numeric(d0$vic_ml))
d <- subset(d0, incluir == 1 & sexo %in% c("F", "M") & !is.na(idade))
d$sexo <- factor(d$sexo, levels = c("F", "M")); d$conjunto <- factor(d$conjunto)
d$total <- d$OB_total_vol_mm3; d$esq <- d$OB_E_vol_mm3; d$dir <- d$OB_D_vol_mm3

diz("== Amostra ==")
diz(sprintf("Exames processados: %d; incluídos: %d; com volume intracraniano válido: %d", nrow(d0), nrow(d), sum(!is.na(d$vic_ml))))
if (nrow(d0) > nrow(d)) { diz("Exclusões por motivo:"); mostra(table(d0$motivo_exclusao[d0$incluir != 1], useNA = "ifany")) }
tab1 <- do.call(rbind, lapply(split(d, d$conjunto), function(x) data.frame(conjunto = x$conjunto[1], n = nrow(x), mulheres = sum(x$sexo == "F"),
  idade_min = min(x$idade), idade_mediana = median(x$idade), idade_max = max(x$idade), total_media = round(mean(x$total), 1),
  total_dp = round(sd(x$total), 1), vic_media = round(mean(x$vic_ml, na.rm = TRUE), 0))))
mostra(tab1); write.csv(tab1, file.path(saida, "tabela_conjuntos.csv"), row.names = FALSE)
diz(sprintf("Idade: %.1f ± %.1f (%.1f–%.1f); mulheres: %d (%.1f%%)", mean(d$idade), sd(d$idade), min(d$idade), max(d$idade), sum(d$sexo == "F"), 100 * mean(d$sexo == "F")))
desc <- function(x) sprintf("%.1f ± %.1f (mediana %.1f; %.1f–%.1f)", mean(x), sd(x), median(x), min(x), max(x))
diz("Volume (mm³): esquerdo ", desc(d$esq), " | direito ", desc(d$dir), " | total ", desc(d$total))
diz(sprintf("Assimetria direita − esquerda: %.2f mm³ (t pareado p = %.3g)", mean(d$dir - d$esq), t.test(d$dir, d$esq, paired = TRUE)$p.value))
diz("VIC (mL) por sexo: F ", desc(d$vic_ml[d$sexo == "F" & !is.na(d$vic_ml)]), " | M ", desc(d$vic_ml[d$sexo == "M" & !is.na(d$vic_ml)]))
d$faixa <- cut(floor(d$idade), c(17, 29, 39, 49, 59, 69, 79, 120),  # idade em anos completos
   labels = c("18-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"))
tabf <- aggregate(total ~ faixa + sexo, d, function(x) c(n = length(x), media = round(mean(x), 1), dp = round(sd(x), 1), p5 = round(quantile(x, .05), 1), mediana = round(median(x), 1)))
tabf <- do.call(data.frame, tabf); names(tabf) <- c("faixa", "sexo", "n", "media", "dp", "p5_empirico", "mediana")
diz("\nVolume total por faixa etária e sexo (valores brutos):"); mostra(tabf); write.csv(tabf, file.path(saida, "tabela_bruta_faixa_sexo.csv"), row.names = FALSE)

# ---------------- modelos ----------------
dv <- subset(d, !is.na(vic_ml))
c_idade <- 50; c_vic <- round(mean(dv$vic_ml), 0)
for (x in c("d", "dv")) { t <- get(x); t$idc <- t$idade - c_idade; t$vicc <- (t$vic_ml - c_vic) / 100; assign(x, t) }  # VIC em centenas de mL
diz(sprintf("\n== Modelos (idade centrada em %d anos; VIC centrado em %d mL, em unidades de 100 mL) ==", c_idade, c_vic))

MARGEM_BIC <- 2
escolhe <- function(y, dados, com_vic) {
  base <- if (com_vic) "idc + sexo + vicc" else "idc + sexo"
  cand <- c(linear = base, quadratico = paste(base, "+ I(idc^2)"), interacao = paste(base, "+ idc:sexo"))
  fits <- lapply(cand, function(f) lm(as.formula(paste(y, "~", f)), dados))
  bic <- sapply(fits, BIC)
  # um termo extra só entra se baixar o BIC em mais de MARGEM_BIC unidades; diferença menor que 2 não é evidência
  # (Kass e Raftery, 1995), e sem a margem três exames a mais ou a menos trocavam a forma de um dos modelos
  melhor <- if (min(bic[-1]) < bic[["linear"]] - MARGEM_BIC) names(which.min(bic[-1])) else "linear"
  g <- gam(as.formula(paste(y, "~ s(idc) + sexo", if (com_vic) "+ vicc" else "")), data = dados, method = "REML")
  list(bic = bic, melhor = melhor, fits = fits, edf_idade = summary(g)$s.table[1, "edf"], aic_gam = AIC(g), aic_linear = AIC(fits$linear))
}
ajusta <- function(y, dados, com_vic, forma) {
  fx <- paste(if (com_vic) "idc + sexo + vicc" else "idc + sexo", if (forma == "quadratico") "+ I(idc^2)" else "", if (forma == "interacao") "+ idc:sexo" else "")
  m_lm <- lm(as.formula(paste(y, "~", fx)), dados)
  m_mm <- lmer(as.formula(paste(y, "~", fx, "+ (1 | conjunto)")), dados, REML = TRUE)
  vc <- as.data.frame(VarCorr(m_mm)); s_conj <- sqrt(vc$vcov[vc$grp == "conjunto"]); s_res <- sqrt(vc$vcov[vc$grp == "Residual"])
  b <- fixef(m_mm); se <- sqrt(diag(as.matrix(vcov(m_mm))))
  pega <- function(n) if (n %in% names(b)) unname(b[n]) else 0
  list(lm = m_lm, mm = m_mm, coef = list(b0 = pega("(Intercept)"), idade = pega("idc"), idade2 = pega("I(idc^2)"), sexoM = pega("sexoM"),
    idade_sexoM = pega("idc:sexoM"), vic_por_100mL = pega("vicc")), ep = as.list(round(se, 4)),
    dp_residual = s_res, dp_conjunto = s_conj, dp_total = sqrt(s_res^2 + s_conj^2), dp_lm = summary(m_lm)$sigma,
    r2_lm = summary(m_lm)$r.squared, n = nrow(dados), forma = forma)
}
prev <- function(co, idade, sexo, vic = NA) {
  idc <- idade - c_idade
  co$b0 + co$idade * idc + co$idade2 * idc^2 + (sexo == "M") * (co$sexoM + co$idade_sexoM * idc) + if (all(is.na(vic))) 0 else co$vic_por_100mL * (vic - c_vic) / 100
}

medidas <- list(total = "total", esquerdo = "esq", direito = "dir"); modelos <- list()
for (nm in names(medidas)) {
  y <- medidas[[nm]]
  s1 <- escolhe(y, dv, TRUE); s0 <- escolhe(y, d, FALSE)
  if (nm == "total") {
    diz("Seleção da forma (BIC do modelo linear simples; um termo extra só entra se baixar o BIC em mais de ", MARGEM_BIC, " unidades), volume total:")
    mostra(round(rbind(com_vic = s1$bic, sem_vic = s0$bic), 1))
    diz(sprintf("GAM s(idade): edf = %.2f; AIC GAM %.1f × linear %.1f", s1$edf_idade, s1$aic_gam, s1$aic_linear))
    forma1 <- s1$melhor; forma0 <- s0$melhor
    diz("Forma escolhida: com VIC = ", forma1, "; sem VIC = ", forma0, " (a mesma forma é usada para esquerdo e direito)")
    # registro do termo que mais se aproximou de entrar: idade × sexo no modelo sem VIC
    mi <- lmer(total ~ idc * sexo + (1 | conjunto), d, REML = TRUE); ci_i <- summary(mi)$coefficients["idc:sexoM", ]
    bm <- sapply(c(linear = "idc + sexo", interacao = "idc * sexo"), function(f) BIC(lmer(as.formula(paste("total ~", f, "+ (1 | conjunto)")), d, REML = FALSE)))
    diz(sprintf("Termo idade × sexo no modelo sem VIC (não incluído): %.4f mm³/ano a mais de queda nos homens (EP %.4f; t = %.2f); BIC do modelo misto (ML): linear %.1f × interação %.1f",
      ci_i[["Estimate"]], ci_i[["Std. Error"]], ci_i[["t value"]], bm[["linear"]], bm[["interacao"]]))
  }
  modelos[[nm]] <- list(com_vic = ajusta(y, dv, TRUE, forma1), sem_vic = ajusta(y, d, FALSE, forma0))
  for (v in c("com_vic", "sem_vic")) {
    m <- modelos[[nm]][[v]]
    diz(sprintf("\n-- %s, %s (n = %d) --", nm, v, m$n)); mostra(round(summary(m$mm)$coefficients, 6))
    ci <- suppressMessages(confint(m$mm, method = "Wald")); mostra(round(ci[!grepl("sig", rownames(ci)), , drop = FALSE], 6))
    diz(sprintf("DP residual %.2f; DP entre conjuntos %.2f; DP total %.2f mm³ | modelo linear simples: DP %.2f, R² %.3f", m$dp_residual, m$dp_conjunto, m$dp_total, m$dp_lm, m$r2_lm))
  }
}
mt <- modelos$total$com_vic
diz(sprintf("\nEfeito padronizado no volume total (por DP do preditor): idade %.2f mm³; VIC %.2f mm³; sexo (M − F, a igual idade e VIC) %.2f mm³",
  mt$coef$idade * sd(dv$idade), mt$coef$vic_por_100mL * sd(dv$vic_ml) / 100, mt$coef$sexoM))
m_sv <- modelos$total$sem_vic
diz(sprintf("Sem ajuste pela cabeça, a diferença M − F é %.2f mm³; com o ajuste, %.2f mm³.", m_sv$coef$sexoM, mt$coef$sexoM))

# ---------------- diagnósticos ----------------
diz("\n== Diagnósticos do modelo do volume total com VIC ==")
dv$esperado <- prev(mt$coef, dv$idade, dv$sexo, dv$vic_ml); dv$z <- (dv$total - dv$esperado) / mt$dp_total
sw <- shapiro.test(dv$z); assim <- mean((dv$z - mean(dv$z))^3) / sd(dv$z)^3
diz(sprintf("z na própria amostra: média %.4f, DP %.4f; assimetria %.3f; Shapiro-Wilk p = %.3g", mean(dv$z), sd(dv$z), assim, sw$p.value))
het <- summary(lm(abs(z) ~ idade + sexo, dv))$coefficients
diz(sprintf("Heterocedasticidade: |z| ~ idade, inclinação %.4f por ano (p = %.3g); ~ sexo M %.3f (p = %.3g)", het["idade", 1], het["idade", 4], het["sexoM", 1], het["sexoM", 4]))
diz(sprintf("Abaixo de z = -1,645 (esperado 5%%): %.1f%%; abaixo de -1,282 (esperado 10%%): %.1f%%; acima de +1,645: %.1f%%", 100 * mean(dv$z < -1.645), 100 * mean(dv$z < -1.282), 100 * mean(dv$z > 1.645)))
# deixa um conjunto de fora por vez: as normas servem para um aparelho que não participou do ajuste?
# modelo alternativo, só para conferência: o DP residual muda com a idade (nlme, varExp); devolve efeitos fixos e DPs
ajusta_het <- function(dados) tryCatch({
  m <- nlme::lme(total ~ idc + sexo + vicc, random = ~ 1 | conjunto, data = dados, weights = nlme::varExp(form = ~ idc), method = "REML")
  s <- as.numeric(nlme::VarCorr(m)[, "StdDev"])
  list(m = m, b = nlme::fixef(m), s_conj = s[1], s_res = s[2], delta = unname(coef(m$modelStruct$varStruct, unconstrained = FALSE)))
}, error = function(e) NULL)
z_het <- function(h, x) {
  esp <- h$b[1] + h$b["idc"] * x$idc + h$b["sexoM"] * (x$sexo == "M") + h$b["vicc"] * x$vicc
  (x$total - esp) / sqrt(h$s_conj^2 + (h$s_res * exp(h$delta * x$idc))^2)
}
z_fora <- NULL
lodo <- do.call(rbind, lapply(levels(droplevels(dv$conjunto)), function(cj) {
  tr <- subset(dv, conjunto != cj); te <- subset(dv, conjunto == cj)
  if (nrow(te) < 8 || length(unique(tr$conjunto)) < 3) return(NULL)
  a <- ajusta("total", tr, TRUE, forma1); z <- (te$total - prev(a$coef, te$idade, te$sexo, te$vic_ml)) / a$dp_total
  h <- if (forma1 == "linear") ajusta_het(tr) else NULL
  z_fora <<- rbind(z_fora, data.frame(idade = te$idade, z = z, z_het = if (is.null(h)) NA else z_het(h, te)))
  data.frame(conjunto = cj, n = nrow(te), z_media = round(mean(z), 2), z_dp = round(sd(z), 2), pct_abaixo_p5 = round(100 * mean(z < -1.645), 1))
}))
if (!is.null(lodo)) { diz("Validação deixando um conjunto de fora (z dos exames do conjunto retirado):"); mostra(lodo); write.csv(lodo, file.path(saida, "validacao_conjunto_fora.csv"), row.names = FALSE)
  diz(sprintf("Média ponderada de |z_media| entre conjuntos: %.2f", weighted.mean(abs(lodo$z_media), lodo$n)))
  # calibração: que fração dos exames de um conjunto que não participou do ajuste cai abaixo do P5, do P10 e acima do P95?
  fxl <- cut(floor(z_fora$idade), c(17, 30, 45, 60, 120), labels = c("18-30", "31-45", "46-60", "61+"))
  pct <- function(v) round(100 * c(mean(v), tapply(v, fxl, mean)), 1)
  cal <- data.frame(faixa = c("todas", levels(fxl)), n = c(nrow(z_fora), as.vector(table(fxl))), abaixo_p5 = pct(z_fora$z < -1.645),
    abaixo_p10 = pct(z_fora$z < -1.282), acima_p95 = pct(z_fora$z > 1.645))
  if (!any(is.na(z_fora$z_het))) { cal$abaixo_p5_dp_idade <- pct(z_fora$z_het < -1.645); cal$acima_p95_dp_idade <- pct(z_fora$z_het > 1.645) }
  diz("Calibração nessa validação, em % dos exames (esperado: 5, 10 e 5); as colunas dp_idade são do modelo alternativo abaixo:"); mostra(cal)
  write.csv(cal, file.path(saida, "calibracao_conjunto_fora.csv"), row.names = FALSE)
}
if (forma1 == "linear" && !is.null(h_alt <- ajusta_het(dv))) {
  m_const <- nlme::lme(total ~ idc + sexo + vicc, random = ~ 1 | conjunto, data = dv, method = "REML")
  ic <- tryCatch(nlme::intervals(h_alt$m, which = "var-cov")$varStruct, error = function(e) NULL)
  dp_em <- function(id) sqrt(h_alt$s_conj^2 + (h_alt$s_res * exp(h_alt$delta * (id - c_idade)))^2)
  vF <- mean(dv$vic_ml[dv$sexo == "F"])
  diz(sprintf("Modelo alternativo (DP residual variando com a idade, exp(delta × (idade − %g))): delta = %.5f por ano%s; razão de verossimilhança p = %.3g",
    c_idade, h_alt$delta, if (is.null(ic)) "" else sprintf(" (IC95%% %.5f a %.5f)", ic[1, "lower"], ic[1, "upper"]), anova(m_const, h_alt$m)$`p-value`[2]))
  diz(sprintf("  DP total nesse modelo aos 20, 50 e 80 anos: %.1f, %.1f e %.1f mm³ (o modelo das normas usa %.1f em todas as idades); idade %.4f mm³/ano, VIC %.3f por 100 mL",
    dp_em(20), dp_em(50), dp_em(80), mt$dp_total, h_alt$b["idc"], h_alt$b["vicc"]))
  diz(sprintf("  P5 de uma mulher com VIC médio, modelo das normas × alternativo: 20 anos %.1f × %.1f; 50 anos %.1f × %.1f; 80 anos %.1f × %.1f mm³",
    prev(mt$coef, 20, "F", vF) - 1.645 * mt$dp_total, h_alt$b[1] + h_alt$b["idc"] * (20 - c_idade) + h_alt$b["vicc"] * (vF - c_vic) / 100 - 1.645 * dp_em(20),
    prev(mt$coef, 50, "F", vF) - 1.645 * mt$dp_total, h_alt$b[1] + h_alt$b["idc"] * (50 - c_idade) + h_alt$b["vicc"] * (vF - c_vic) / 100 - 1.645 * dp_em(50),
    prev(mt$coef, 80, "F", vF) - 1.645 * mt$dp_total, h_alt$b[1] + h_alt$b["idc"] * (80 - c_idade) + h_alt$b["vicc"] * (vF - c_vic) / 100 - 1.645 * dp_em(80)))
}
# regressão quantílica como conferência não paramétrica do percentil 5
rq5 <- tryCatch(rq(total ~ idc + sexo + vicc, tau = c(.05, .5, .95), data = dv), error = function(e) NULL)
if (!is.null(rq5)) { diz("Regressão quantílica (5, 50 e 95):"); mostra(round(coef(rq5), 3))
  set.seed(1); taus <- c(.05, .5, .95)
  ep_q <- sapply(taus, function(t) tryCatch(summary(rq(total ~ idc + sexo + vicc, tau = t, data = dv), se = "boot", R = 2000)$coefficients["idc", 2], error = function(e) NA))
  cj_q <- sapply(taus, function(t) tryCatch(suppressWarnings(coef(rq(total ~ idc + sexo + vicc + conjunto, tau = t, data = dv))["idc"]), error = function(e) NA))
  diz(sprintf("Inclinação da idade nos quantis 5, 50 e 95, erro-padrão por bootstrap: %.3f, %.3f e %.3f; a mesma inclinação com indicadoras de conjunto no modelo: %.3f, %.3f e %.3f mm³/ano",
    ep_q[1], ep_q[2], ep_q[3], cj_q[1], cj_q[2], cj_q[3]))
}
# idade só com comparações dentro de conjunto (conjunto como efeito fixo): quanto da inclinação vem de diferenças entre conjuntos
m_fx <- summary(lm(total ~ idc + sexo + vicc + conjunto, dv))$coefficients
diz(sprintf("Idade com o conjunto como efeito fixo (só comparações dentro de conjunto): %.4f mm³/ano (EP %.4f); VIC %.3f por 100 mL (EP %.3f)", m_fx["idc", 1], m_fx["idc", 2], m_fx["vicc", 1], m_fx["vicc", 2]))
# sensibilidade: o que muda nos coeficientes quando se troca a amostra
sens_tab <- NULL
sens <- function(rot, sub) if (nrow(sub) > 40 && length(unique(sub$conjunto)) > 2) { a <- tryCatch(ajusta("total", sub, TRUE, forma1), error = function(e) NULL)
  if (is.null(a)) return(invisible(NULL))
  sens_tab <<- rbind(sens_tab, data.frame(amostra = rot, n = nrow(sub), media_bruta = round(mean(sub$total), 3), b0 = round(a$coef$b0, 3), idade = round(a$coef$idade, 5),
    idade_ep = round(sqrt(diag(as.matrix(vcov(a$mm))))[["idc"]], 5), sexoM = round(a$coef$sexoM, 3),
    vic_por_100mL = round(a$coef$vic_por_100mL, 4), dp_residual = round(a$dp_residual, 3), dp_entre_conjuntos = round(a$dp_conjunto, 3), dp_total = round(a$dp_total, 3))) }
sens("amostra das normas", dv)
if ("qc_nota" %in% names(dv) && any(dv$qc_nota == "ok")) sens("leitura visual ok", subset(dv, qc_nota == "ok"))
for (lim in c(0.20, 0.15, 0.10)) sens(sprintf("CV do ensemble <= %.2f", lim), subset(dv, OB_total_cv <= lim))
sens("sem o conjunto maior", subset(dv, conjunto != names(which.max(table(dv$conjunto)))))
sens("sem ds005595 (HCP-Aging)", subset(dv, conjunto != "ds005595"))
sens("sem ds002382, ds003717 e ds004285 (desfiguração baixa)", subset(dv, !conjunto %in% c("ds002382", "ds003717", "ds004285")))
sens("idade até 60 anos", subset(dv, idade <= 60))
sens("idade acima de 60 anos", subset(dv, idade > 60))
# sem o critério de concordância entre os modelos: os exames excluídos só por CV alto voltam
dcv <- subset(d0, (incluir == 1 | motivo_exclusao == "medida_instavel") & sexo %in% c("F", "M") & !is.na(idade) & !is.na(vic_ml))
if (nrow(dcv) > nrow(dv)) { dcv$sexo <- factor(dcv$sexo, levels = c("F", "M")); dcv$conjunto <- factor(dcv$conjunto); dcv$total <- dcv$OB_total_vol_mm3
  dcv$idc <- dcv$idade - c_idade; dcv$vicc <- (dcv$vic_ml - c_vic) / 100; sens("sem o limite de CV (inclui medidas instáveis)", dcv) }
if (!is.null(sens_tab)) { diz("\nSensibilidade do modelo do volume total com VIC à escolha da amostra:"); mostra(sens_tab); write.csv(sens_tab, file.path(saida, "sensibilidade.csv"), row.names = FALSE) }
# comparação externa: coorte de Rhineland, mesmo método no código original (Estrada 2021; Zeng 2026)
ref_m <- 52.3; ref_dp <- 15.0
diz(sprintf("\nReferência externa (Rhineland Study, n = 5605, código original): %.1f ± %.1f mm³. Esta amostra: %.1f ± %.1f mm³ (idade média %.1f).", ref_m, ref_dp, mean(d$total), sd(d$total), mean(d$idade)))
tabc <- do.call(rbind, lapply(split(dv, droplevels(dv$conjunto)), function(x) data.frame(conjunto = x$conjunto[1], n = nrow(x), idade_media = round(mean(x$idade), 1),
  total_media = round(mean(x$total), 1), total_dp = round(sd(x$total), 1), z_media = round(mean(x$z), 2), z_dp = round(sd(x$z), 2), cv_mediano = round(median(x$OB_total_cv), 3))))
diz("Por conjunto (z pelo modelo com VIC):"); mostra(tabc); write.csv(tabc, file.path(saida, "tabela_conjuntos_z.csv"), row.names = FALSE)

# ---------------- antes × depois da correção de inclinação ----------------
# Os mesmos exames medidos pelo código original (primeira passada) e com a correção, por faixa da pose em que a
# cabeça estava no aparelho. Entram os exames com as duas medidas em que a inclinação foi corrigida na passada final;
# nenhuma outra exclusão é aplicada.
if (all(c("vol_total_sem_correcao_mm3", "pose_arfagem_graus", "pose_corrigida") %in% names(d0))) {
  a <- d0; for (k in c("vol_total_sem_correcao_mm3", "cv_sem_correcao", "pose_arfagem_graus", "OB_total_vol_mm3", "OB_total_cv")) a[[k]] <- suppressWarnings(as.numeric(a[[k]]))
  n_duas <- sum(!is.na(a$vol_total_sem_correcao_mm3) & !is.na(a$OB_total_vol_mm3))
  a <- subset(a, !is.na(vol_total_sem_correcao_mm3) & !is.na(OB_total_vol_mm3) & !is.na(pose_arfagem_graus) & pose_corrigida %in% c(1, "1", "True", "true"))
  if (nrow(a) > 30) {
    lim <- if (is.null(crit$cv_max)) 0.25 else crit$cv_max
    resume <- function(x) data.frame(n = nrow(x), antes_mediana = round(median(x$vol_total_sem_correcao_mm3), 1), depois_mediana = round(median(x$OB_total_vol_mm3), 1),
      antes_zero = sum(x$vol_total_sem_correcao_mm3 == 0), depois_zero = sum(x$OB_total_vol_mm3 == 0), antes_cv_mediano = round(median(x$cv_sem_correcao, na.rm = TRUE), 4),
      depois_cv_mediano = round(median(x$OB_total_cv, na.rm = TRUE), 4), antes_pct_estavel = round(100 * mean(x$cv_sem_correcao <= lim, na.rm = TRUE), 0), depois_pct_estavel = round(100 * mean(x$OB_total_cv <= lim, na.rm = TRUE), 0))
    a$faixa_pose <- cut(a$pose_arfagem_graus, c(-Inf, 4, 8, 12, 16, 20, 24, 28, 32, Inf), labels = c("<4", "4-8", "8-12", "12-16", "16-20", "20-24", "24-28", "28-32", ">=32"), right = FALSE)
    tp <- do.call(rbind, lapply(split(a, droplevels(a$faixa_pose)), function(x) cbind(pose_no_aparelho_graus = as.character(x$faixa_pose[1]), resume(x))))
    tc <- do.call(rbind, lapply(split(a, a$conjunto), function(x) cbind(conjunto = x$conjunto[1], pose_mediana = round(median(x$pose_arfagem_graus), 1), resume(x))))
    diz(sprintf("\n== Antes × depois da correção de inclinação (%d exames com as duas medidas, dos quais %d com a inclinação corrigida, que são os analisados; estável = CV entre os modelos <= %.2f) ==", n_duas, nrow(a), lim))
    diz("Por pose da cabeça no aparelho (graus; a pose de referência é 26):"); mostra(tp); diz("Por conjunto:"); mostra(tc)
    diz(sprintf("Correlação de Spearman entre a pose no aparelho e o volume total: %.4f antes, %.4f depois", cor(a$pose_arfagem_graus, a$vol_total_sem_correcao_mm3, method = "spearman"), cor(a$pose_arfagem_graus, a$OB_total_vol_mm3, method = "spearman")))
    # dentro de cada conjunto (pose e volume centrados na média do conjunto): tira da conta as diferenças entre conjuntos
    cen <- function(v) v - ave(v, a$conjunto); gr <- a$conjunto %in% names(which(table(a$conjunto) >= 8))
    diz(sprintf("Dentro dos conjuntos (%d exames; pose e volume centrados na média do conjunto): %.4f antes, %.4f depois", sum(gr),
      cor(cen(a$pose_arfagem_graus)[gr], cen(a$vol_total_sem_correcao_mm3)[gr], method = "spearman"), cor(cen(a$pose_arfagem_graus)[gr], cen(a$OB_total_vol_mm3)[gr], method = "spearman")))
    # o que resta da pose com conjunto (efeito fixo) e idade no modelo: inclinação por grau e a faixa de 28 a 32 graus
    a$idade <- suppressWarnings(as.numeric(a$idade)); a$f2832 <- a$pose_arfagem_graus >= 28 & a$pose_arfagem_graus < 32
    co <- function(y, termo, nome) { m <- lm(as.formula(paste(y, "~", termo, "+ idade + conjunto")), a); summary(m)$coefficients[nome, 1:2] }
    g1 <- co("vol_total_sem_correcao_mm3", "pose_arfagem_graus", "pose_arfagem_graus"); g2 <- co("OB_total_vol_mm3", "pose_arfagem_graus", "pose_arfagem_graus")
    b1 <- co("vol_total_sem_correcao_mm3", "f2832", "f2832TRUE"); b2 <- co("OB_total_vol_mm3", "f2832", "f2832TRUE")
    diz(sprintf("Com conjunto (efeito fixo) e idade no modelo: %.2f mm³ por grau de pose antes (EP %.2f), %.2f depois (EP %.2f)", g1[1], g1[2], g2[1], g2[2]))
    diz(sprintf("  exames adquiridos entre 28 e 32 graus (n = %d) em relação aos demais: %+.1f mm³ antes (EP %.1f), %+.1f mm³ depois (EP %.1f)", sum(a$f2832), b1[1], b1[2], b2[1], b2[2]))
    write.csv(tp, file.path(saida, "antes_depois_por_pose.csv"), row.names = FALSE); write.csv(tc, file.path(saida, "antes_depois_por_conjunto.csv"), row.names = FALSE)
    al <- rbind(data.frame(pose = a$pose_arfagem_graus, volume = a$vol_total_sem_correcao_mm3, passada = "Código original"), data.frame(pose = a$pose_arfagem_graus, volume = a$OB_total_vol_mm3, passada = "Com a correção de inclinação"))
    pa <- ggplot(al, aes(pose, volume)) + geom_point(alpha = .3, size = .9) + geom_smooth(method = "loess", se = TRUE, colour = "#b5482f", linewidth = .8, formula = y ~ x) + facet_wrap(~passada) +
      labs(x = "Inclinação da cabeça no aparelho (graus)", y = "Volume total do bulbo olfatório (mm³)", title = "Volume medido e posição da cabeça no aparelho, antes e depois da correção") + theme_minimal(base_size = 11)
    ggsave(file.path(saida, "fig_antes_depois_pose.png"), pa, width = 8.5, height = 4.4, dpi = 160)
  }
}

# ---------------- tabela de percentis ----------------
vic_sexo <- tapply(dv$vic_ml, dv$sexo, mean)
grade <- expand.grid(idade = seq(20, 85, 5), sexo = c("F", "M"), stringsAsFactors = FALSE)
grade$vic_ml <- round(vic_sexo[grade$sexo]); grade$esperado <- prev(mt$coef, grade$idade, grade$sexo, grade$vic_ml)
for (p in c(5, 10, 25, 50, 75, 90, 95)) grade[[paste0("p", p)]] <- round(grade$esperado + qnorm(p / 100) * mt$dp_total, 1)
grade$esperado <- round(grade$esperado, 1)
grade <- subset(grade, idade >= floor(min(dv$idade)) & idade <= max(dv$idade))
diz("\n== Percentis do volume total (mm³) por idade e sexo, no VIC médio de cada sexo =="); mostra(grade)
write.csv(grade, file.path(saida, "percentis_total_idade_sexo.csv"), row.names = FALSE)

# ---------------- repetibilidade (teste-reteste) ----------------
# mesmo_estudo: a mesma pessoa repetida dentro de um conjunto (dias a semanas); entre_estudos: a mesma pessoa em
# conjuntos diferentes (meses a anos, protocolos às vezes diferentes). Calculada com e sem o limite de CV.
rep_out <- NULL
icc1 <- function(x, v) {
  x <- x[!is.na(x[[v]]), ]; x <- x[x$pessoa %in% names(which(table(x$pessoa) > 1)), ]
  if (length(unique(x$pessoa)) < 4) return(NULL)
  m <- lmer(as.formula(paste(v, "~ 1 + (1 | pessoa)")), x); vc <- as.data.frame(VarCorr(m)); sb <- vc$vcov[1]; swv <- vc$vcov[2]
  # intervalo de 95% aproximado do ICC pela razão F da ANOVA de um fator (k0 = número médio ajustado de exames por pessoa)
  ni <- table(x$pessoa); n <- length(ni); N <- sum(ni); k0 <- (N - sum(ni^2) / N) / (n - 1)
  av <- anova(lm(x[[v]] ~ factor(x$pessoa))); Fo <- av[1, "Mean Sq"] / av[2, "Mean Sq"]
  Fl <- Fo / qf(.975, n - 1, N - n); Fu <- Fo * qf(.975, N - n, n - 1)
  c(icc = sb / (sb + swv), icc_ic_inf = max(0, (Fl - 1) / (Fl + k0 - 1)), icc_ic_sup = (Fu - 1) / (Fu + k0 - 1), dp_entre_pessoas = sqrt(sb), epm = sqrt(swv), dmd95 = 1.96 * sqrt(2) * sqrt(swv),
    cv_pct = 100 * sqrt(swv) / mean(x[[v]]), pessoas = length(unique(x$pessoa)), exames = nrow(x))
}
if (length(args) >= 3 && file.exists(args[3])) {
  r0 <- read.csv(args[3], stringsAsFactors = FALSE)
  r0$vic_ml <- suppressWarnings(as.numeric(r0$vic_ml)); if (!"tipo_reteste" %in% names(r0)) r0$tipo_reteste <- "mesmo_estudo"
  r0$motivo_exclusao[is.na(r0$motivo_exclusao)] <- ""
  ok_m <- c("", "pessoa_repetida")
  rep_tab <- NULL; rep_out <- list()
  vars <- c(total = "OB_total_vol_mm3", esquerdo = "OB_E_vol_mm3", direito = "OB_D_vol_mm3", vic_ml = "vic_ml")
  for (tp in unique(r0$tipo_reteste)) for (cr in c("com_limite_cv", "sem_limite_cv")) {
    r <- subset(r0, tipo_reteste == tp & motivo_exclusao %in% (if (cr == "com_limite_cv") ok_m else c(ok_m, "medida_instavel")))
    for (nmv in names(vars)) {
      if (nmv == "vic_ml" && cr == "sem_limite_cv") next
      o <- tryCatch(icc1(r, vars[[nmv]]), error = function(e) NULL); if (is.null(o)) next
      rep_tab <- rbind(rep_tab, data.frame(tipo = tp, criterio = cr, medida = nmv, t(round(o, 4))))
      if (cr == "com_limite_cv") rep_out[[tp]][[nmv]] <- as.list(round(o[c("icc", "epm", "dmd95", "cv_pct", "pessoas", "exames")], 3))
    }
  }
  if (!is.null(rep_tab)) {
    diz("\n== Repetibilidade (pessoas com mais de um exame de T2) ==")
    diz("icc = correlação intraclasse (ic_inf e ic_sup: intervalo de 95% aproximado, pela razão F); dp_entre_pessoas = raiz da variância entre pessoas;")
    diz("epm = erro-padrão da medida; dmd95 = diferença mínima detectável (95%); cv_pct = CV intraindivíduo")
    mostra(rep_tab); write.csv(rep_tab, file.path(saida, "repetibilidade.csv"), row.names = FALSE)
  }
  # o mesmo por conjunto (mesmo estudo, com o limite de CV): os conjuntos de reteste não repetem o exame do mesmo jeito
  rc <- NULL
  r <- subset(r0, tipo_reteste == "mesmo_estudo" & motivo_exclusao %in% ok_m); r$cj <- sub("_.*$", "", r$pessoa)
  for (cj in unique(r$cj)) { o <- tryCatch(icc1(r[r$cj == cj, ], "OB_total_vol_mm3"), error = function(e) NULL); if (is.null(o)) next
    x <- r[r$cj == cj & !is.na(r$pose_arfagem_graus), ]; am <- tapply(x$pose_arfagem_graus, x$pessoa, function(v) diff(range(v)))
    rc <- rbind(rc, data.frame(conjunto = cj, t(round(o, 4)), amplitude_pose_mediana_graus = round(median(am), 1))) }
  if (!is.null(rc)) { diz("Volume total, mesmo estudo, com o limite de CV, por conjunto (amplitude_pose = diferença de pose entre os exames da mesma pessoa):"); mostra(rc)
    write.csv(rc, file.path(saida, "repetibilidade_por_conjunto.csv"), row.names = FALSE) }
  rt <- subset(r0, tipo_reteste == "mesmo_estudo")
  diz(sprintf("Exames de reteste no mesmo estudo: %d, de %d pessoas; fora do cálculo com o limite de CV: %d exames (%d por medida instável); pessoas com ao menos um exame instável: %d",
    nrow(rt), length(unique(rt$pessoa)), sum(!rt$motivo_exclusao %in% ok_m), sum(rt$motivo_exclusao == "medida_instavel"), length(unique(rt$pessoa[rt$motivo_exclusao == "medida_instavel"]))))
  # repetibilidade do volume total conforme o limite de CV (mesmo estudo): é o que sustenta a escolha do limite
  rl <- NULL
  for (lim in c(0.10, 0.15, 0.20, 0.25, 0.30, 0.40, Inf)) {
    r <- subset(r0, tipo_reteste == "mesmo_estudo" & motivo_exclusao %in% c(ok_m, "medida_instavel") & OB_total_cv <= lim)
    o <- tryCatch(icc1(r, "OB_total_vol_mm3"), error = function(e) NULL); if (is.null(o)) next
    rl <- rbind(rl, data.frame(limite_cv = if (is.finite(lim)) sprintf("%.2f", lim) else "sem limite", t(round(o, 4))))
  }
  if (!is.null(rl)) { diz("Volume total, mesmo estudo, conforme o limite de CV entre os modelos:"); mostra(rl); write.csv(rl, file.path(saida, "repetibilidade_por_limite_cv.csv"), row.names = FALSE) }
  write.csv(r0[, intersect(c("pessoa", "tipo_reteste", "id", "OB_E_vol_mm3", "OB_D_vol_mm3", "OB_total_vol_mm3", "OB_total_cv", "vic_ml", "qc_nota", "motivo_exclusao", "pose_arfagem_graus", "vol_total_sem_correcao_mm3"), names(r0))], file.path(saida, "reteste_exames.csv"), row.names = FALSE)
  # o que a correção de inclinação fez com a repetibilidade: os mesmos exames antes (primeira passada) e depois
  if ("vol_total_sem_correcao_mm3" %in% names(r0)) {
    rr <- subset(r0, tipo_reteste == "mesmo_estudo" & !is.na(vol_total_sem_correcao_mm3) & !is.na(OB_total_vol_mm3))
    a1 <- tryCatch(icc1(rr, "vol_total_sem_correcao_mm3"), error = function(e) NULL); a2 <- tryCatch(icc1(rr, "OB_total_vol_mm3"), error = function(e) NULL)
    if (!is.null(a1) && !is.null(a2)) diz(sprintf("Mesmos exames (mesmo_estudo, sem nenhuma exclusão, %d pessoas, %d exames): ICC %.4f sem a correção de inclinação, %.4f com ela; erro-padrão da medida %.3f e %.3f mm³",
      a2["pessoas"], a2["exames"], a1["icc"], a2["icc"], a1["epm"], a2["epm"]))
  }
}

# ---------------- validação do volume intracraniano ----------------
vic_out <- NULL
if (length(args) >= 4 && file.exists(args[4])) {
  v <- read.csv(args[4], stringsAsFactors = FALSE); v <- subset(v, !is.na(vic_ml) & !is.na(mask_ml) & (is.na(alertas) | alertas == ""))
  if (nrow(v) > 5) {
    ct <- cor.test(v$vic_ml, v$mask_ml); dif <- v$vic_ml - v$mask_ml
    vic_out <- list(n = nrow(v), r_mascara_freesurfer = unname(round(ct$estimate, 3)), ic95 = round(ct$conf.int, 3), vies_medio_ml = round(mean(dif), 1), dp_diferenca_ml = round(sd(dif), 1),
      vies_pct = round(100 * mean(dif) / mean(v$mask_ml), 2), r_etiv_freesurfer = round(cor(v$vic_ml, v$etiv_ml, use = "complete.obs"), 3), r_mascara_etiv = round(cor(v$mask_ml, v$etiv_ml, use = "complete.obs"), 3))
    diz("\n== Volume intracraniano no T2 × referência do FreeSurfer no T1 (conjunto ds006736) ==")
    diz(sprintf("n = %d; r com o volume da máscara cerebral (MaskVol) = %.3f (IC95%% %.3f–%.3f); diferença média %.1f mL (%.1f%%), DP da diferença %.1f mL",
      vic_out$n, vic_out$r_mascara_freesurfer, vic_out$ic95[1], vic_out$ic95[2], vic_out$vies_medio_ml, vic_out$vies_pct, vic_out$dp_diferenca_ml))
    diz(sprintf("r com o eTIV do FreeSurfer = %.3f (o eTIV é estimado pela escala do registro; o próprio eTIV × MaskVol dá r = %.3f)", vic_out$r_etiv_freesurfer, vic_out$r_mascara_etiv))
    pv <- ggplot(v, aes(mask_ml, vic_ml)) + geom_abline(slope = 1, intercept = 0, colour = "grey60", linetype = 2) + geom_point(alpha = .7) + geom_smooth(method = "lm", se = FALSE, colour = "#0f3d3e", linewidth = .6, formula = y ~ x) +
      labs(x = "Volume da máscara cerebral do FreeSurfer no T1 (mL)", y = "Volume intracraniano do BulboOlf no T2 (mL)", title = sprintf("Tamanho da cabeça: r = %.3f (n = %d)", vic_out$r_mascara_freesurfer, vic_out$n)) + theme_minimal(base_size = 11)
    ggsave(file.path(saida, "fig_vic_validacao.png"), pv, width = 5, height = 4.6, dpi = 160)
  }
}

# ---------------- figuras ----------------
cores <- c(F = "#b5482f", M = "#1f6f8b")
curva <- expand.grid(idade = seq(floor(min(dv$idade)), ceiling(max(dv$idade)), 1), sexo = c("F", "M"), stringsAsFactors = FALSE)
curva$vic_ml <- vic_sexo[curva$sexo]; curva$esp <- prev(mt$coef, curva$idade, curva$sexo, curva$vic_ml)
curva$p5 <- curva$esp + qnorm(.05) * mt$dp_total; curva$p95 <- curva$esp + qnorm(.95) * mt$dp_total
p1 <- ggplot(dv, aes(idade, total, colour = sexo)) + geom_ribbon(data = curva, aes(idade, ymin = p5, ymax = p95, fill = sexo), inherit.aes = FALSE, alpha = .12) +
  geom_point(alpha = .55, size = 1.3) + geom_line(data = curva, aes(idade, esp, colour = sexo), linewidth = .9) +
  geom_line(data = curva, aes(idade, p5, colour = sexo), linetype = 2, linewidth = .5) +
  scale_colour_manual(values = cores, labels = c(F = "Mulheres", M = "Homens"), name = NULL) + scale_fill_manual(values = cores, guide = "none") +
  labs(x = "Idade (anos)", y = "Volume total do bulbo olfatório (mm³)", title = "Volume do bulbo olfatório por idade e sexo",
    subtitle = sprintf("n = %d; linha: esperado no VIC médio do sexo; faixa: percentis 5 a 95; tracejado: percentil 5", nrow(dv))) + theme_minimal(base_size = 11) + theme(legend.position = "bottom")
ggsave(file.path(saida, "fig_volume_idade_sexo.png"), p1, width = 7.5, height = 5, dpi = 160)
p2 <- ggplot(dv, aes(vic_ml, total, colour = sexo)) + geom_point(alpha = .55, size = 1.3) + geom_smooth(method = "lm", se = TRUE, linewidth = .7, formula = y ~ x) +
  scale_colour_manual(values = cores, labels = c(F = "Mulheres", M = "Homens"), name = NULL) +
  labs(x = "Volume intracraniano medido no T2 (mL)", y = "Volume total do bulbo olfatório (mm³)", title = "Volume do bulbo e tamanho da cabeça") + theme_minimal(base_size = 11) + theme(legend.position = "bottom")
ggsave(file.path(saida, "fig_volume_vic.png"), p2, width = 6, height = 4.8, dpi = 160)
p3 <- ggplot(dv, aes(reorder(conjunto, z, median), z)) + geom_hline(yintercept = c(-1.645, 0, 1.645), linetype = c(2, 1, 2), colour = "grey55") + geom_boxplot(outlier.shape = NA, width = .55) +
  geom_jitter(width = .15, height = 0, alpha = .4, size = .9) + coord_flip() + labs(x = NULL, y = "Escore z (idade, sexo e VIC)", title = "Escore z por conjunto de dados") + theme_minimal(base_size = 11)
ggsave(file.path(saida, "fig_z_por_conjunto.png"), p3, width = 6.5, height = 5, dpi = 160)
png(file.path(saida, "fig_z_qq.png"), width = 760, height = 720, res = 150); qqnorm(dv$z, main = "Escore z: quantis observados × normais", xlab = "Quantil teórico", ylab = "Quantil observado", pch = 16, cex = .6); qqline(dv$z, col = "#b5482f"); invisible(dev.off())

# ---------------- exportação para o app ----------------
arr <- function(m) { co <- lapply(m$coef, function(x) signif(x, 6)); c(co, list(dp = signif(m$dp_total, 5), dp_residual = signif(m$dp_residual, 5), dp_entre_conjuntos = signif(m$dp_conjunto, 5), n = m$n, forma = m$forma)) }
normas <- list(
  formato = 2, gerado_em = as.character(Sys.Date()),
  criterio = list(cv_max = if (is.null(crit$cv_max)) NA else crit$cv_max, pose_versao = if (is.null(crit$pose_versao)) NA else crit$pose_versao, modelos = 12,
    texto = "O exame só é comparado com as normas se foi processado com a correção de inclinação (mesma versão), com 12 modelos, e se o CV do volume total entre os modelos não passa de cv_max."),
  descricao = "Dados normativos do volume do bulbo olfatório medido pelo BulboOlf (12 modelos, grade de 0,8 mm) em adultos saudáveis de conjuntos públicos de T2 3D de 0,7–0,8 mm.",
  formula = "esperado = b0 + idade*(a - c_idade) + idade2*(a - c_idade)^2 + [sexo M]*(sexoM + idade_sexoM*(a - c_idade)) + vic_por_100mL*(VIC - c_vic)/100; z = (medido - esperado)/dp",
  centro = list(idade = c_idade, vic_ml = c_vic),
  amostra = list(n = nrow(d), n_com_vic = nrow(dv), mulheres = sum(d$sexo == "F"), homens = sum(d$sexo == "M"), idade_min = min(d$idade), idade_max = max(d$idade),
    conjuntos = as.list(table(as.character(d$conjunto))), vic_ml = list(media_F = round(unname(vic_sexo["F"])), media_M = round(unname(vic_sexo["M"])), dp = round(sd(dv$vic_ml)))),
  validade = list(idade = c(floor(min(d$idade)), floor(max(d$idade))), vic_ml = unname(round(quantile(dv$vic_ml, c(.005, .995))))),
  medidas = lapply(modelos, function(m) list(com_vic = arr(m$com_vic), sem_vic = arr(m$sem_vic))),
  repetibilidade = rep_out, validacao_vic = vic_out,
  referencia_externa = list(fonte = "Rhineland Study (Estrada 2021; Zeng 2026), código original", n = 5605, media = ref_m, dp = ref_dp),
  aviso = "Uso em pesquisa. Vale para T2 3D isotrópico de 0,7–0,8 mm processado pelo BulboOlf com 12 modelos e com a correção de inclinação da cabeça; não vale para outros métodos de medida, para o código original sem a correção, nem para imagens desfiguradas na fossa olfatória.")
writeLines(toJSON(normas, auto_unbox = TRUE, pretty = TRUE, digits = NA, null = "null"), file.path(saida, "normas_bulbo.json"))
write.csv(dv[, c("id", "conjunto", "idade", "sexo", "vic_ml", "esq", "dir", "total", "esperado", "z")], file.path(saida, "z_amostra.csv"), row.names = FALSE)
diz("\nArquivos gravados em ", saida)
close(rel)
