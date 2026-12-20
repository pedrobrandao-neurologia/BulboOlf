# Conferência bayesiana do modelo das normas (volume total, com VIC).
# Mesmo modelo de normas_bulbo.R: total ~ idade + sexo + VIC + (1 | conjunto), ajustado por amostrador de Gibbs
# escrito aqui (sem pacotes), com prioris pouco informativas:
#   efeitos fixos ~ N(0, 100²); DP residual ~ meia-Cauchy(0, 25); DP entre conjuntos ~ meia-Cauchy(0, 10).
# Pergunta: a estatística bayesiana reduz o erro ou a dispersão das normas?
# Também testa a calibração local: com k controles do próprio aparelho, o desvio do aparelho é estimado com
# encolhimento (média posterior do intercepto do conjunto) e descontado do z.
# uso: Rscript bayes_conferencia.R <bulbo_normativo.csv> <normas_bulbo.json> <pasta de saída>
suppressPackageStartupMessages(library(jsonlite))
args <- commandArgs(TRUE); set.seed(20261220)
d <- read.csv(args[1], stringsAsFactors = FALSE); J <- fromJSON(args[2]); saida <- args[3]; dir.create(saida, FALSE, TRUE)
d <- subset(d, incluir == 1 & !is.na(vic_ml) & sexo %in% c("F", "M"))
c_id <- J$centro$idade; c_vic <- J$centro$vic_ml
X_de <- function(x) cbind(1, x$idade - c_id, as.numeric(x$sexo == "M"), (x$vic_ml - c_vic) / 100)
saida_txt <- file.path(saida, "bayes_conferencia.txt"); sink(saida_txt, split = TRUE)

gibbs <- function(y, X, g, n_it = 6000, queima = 1000) {
  g <- as.integer(factor(g)); J_ <- max(g); n <- length(y); p <- ncol(X)
  b <- qr.solve(X, y); u <- rep(0, J_); s2 <- var(y); t2 <- 25
  XtX <- crossprod(X); P0 <- diag(1 / 100^2, p)
  lpost_t <- function(lt, u) { t <- exp(lt); sum(dnorm(u, 0, t, log = TRUE)) + dcauchy(t, 0, 10, log = TRUE) + lt }
  lpost_s <- function(ls, r) { s <- exp(ls); sum(dnorm(r, 0, s, log = TRUE)) + dcauchy(s, 0, 25, log = TRUE) + ls }
  out <- matrix(NA, n_it - queima, p + 2 + J_)
  for (it in 1:n_it) {
    # efeitos fixos
    V <- solve(XtX / s2 + P0); m <- V %*% crossprod(X, y - u[g]) / s2
    b <- as.vector(m + t(chol(V)) %*% rnorm(p))
    # interceptos dos conjuntos
    r <- y - X %*% b; sr <- tapply(r, g, sum); nj <- tabulate(g, J_)
    vj <- 1 / (nj / s2 + 1 / t2); u <- rnorm(J_, vj * sr / s2, sqrt(vj))
    # DPs: Metropolis no log
    e <- as.vector(r - u[g])
    ls <- log(sqrt(s2)); ln <- ls + rnorm(1, 0, 0.05); if (log(runif(1)) < lpost_s(ln, e) - lpost_s(ls, e)) ls <- ln; s2 <- exp(2 * ls)
    lt <- log(sqrt(t2)); ln <- lt + rnorm(1, 0, 0.25); if (log(runif(1)) < lpost_t(ln, u) - lpost_t(lt, u)) lt <- ln; t2 <- exp(2 * lt)
    if (it > queima) out[it - queima, ] <- c(b, sqrt(s2), sqrt(t2), u)
  }
  colnames(out) <- c("b0", "idade", "sexoM", "vic_por_100mL", "dp_residual", "dp_entre_conjuntos", paste0("u", 1:J_))
  out
}
resume <- function(v) sprintf("%.3f (IC 95%% %.3f a %.3f)", mean(v), quantile(v, .025), quantile(v, .975))

y <- d$OB_total_vol_mm3; X <- X_de(d)
po <- gibbs(y, X, d$conjunto)
cat(sprintf("n = %d exames, %d conjuntos; %d iterações guardadas\n\n", nrow(d), length(unique(d$conjunto)), nrow(po)))
C <- J$medidas$total$com_vic
cat("Parâmetro | bayesiano: média posterior (intervalo de 95%) | modelo das normas (REML)\n")
for (k in c("b0", "idade", "sexoM", "vic_por_100mL", "dp_residual", "dp_entre_conjuntos")) {
  ref <- switch(k, dp_entre_conjuntos = C$dp_entre_conjuntos, dp_residual = C$dp_residual, C[[k]])
  cat(sprintf("%-20s %s | %.3f\n", k, resume(po[, k]), ref)) }
dp_tot <- sqrt(po[, "dp_residual"]^2 + po[, "dp_entre_conjuntos"]^2)
cat(sprintf("%-20s %s | %.3f\n\n", "dp_total", resume(dp_tot), C$dp))

# percentil 5 para um exame de aparelho novo: posterior preditiva (inclui a incerteza dos parâmetros) × conta das normas
vF <- J$amostra$vic_ml$media_F; vM <- J$amostra$vic_ml$media_M
grade <- expand.grid(idade = c(20, 35, 50, 65, 80), sexo = c("F", "M")); grade$vic_ml <- ifelse(grade$sexo == "F", vF, vM)
Xg <- X_de(grade); tab <- NULL
for (i in seq_len(nrow(grade))) {
  mu <- as.vector(po[, 1:4] %*% Xg[i, ])
  pred <- mu + rnorm(length(mu), 0, po[, "dp_entre_conjuntos"]) + rnorm(length(mu), 0, po[, "dp_residual"])
  esp <- sum(unlist(C[c("b0", "idade", "sexoM", "vic_por_100mL")]) * Xg[i, ])
  tab <- rbind(tab, data.frame(idade = grade$idade[i], sexo = grade$sexo[i], p5_normas = round(esp - 1.645 * C$dp, 2), p5_bayes = round(quantile(pred, .05), 2),
    p50_normas = round(esp, 2), p50_bayes = round(median(pred), 2), ep_do_esperado_bayes = round(sd(mu), 2)))
}
cat("Percentis para um exame de aparelho novo (mm³), mulher e homem com VIC médio do sexo:\n"); print(tab, row.names = FALSE)
write.csv(tab, file.path(saida, "bayes_percentis.csv"), row.names = FALSE)
cat(sprintf("\nIncerteza do valor esperado (desvio-padrão posterior) %.1f a %.1f mm³, contra %.1f mm³ de desvio-padrão entre pessoas.\n", min(tab$ep_do_esperado_bayes), max(tab$ep_do_esperado_bayes), C$dp))

# validação deixando um conjunto de fora, com calibração local por k controles do próprio conjunto
cat("\n== Calibração local: k controles do aparelho novo estimam o desvio dele, com encolhimento ==\n")
cj <- names(which(table(d$conjunto) >= 12)); ks <- c(0, 3, 5, 10); res <- NULL
for (c0 in cj) {
  tr <- d[d$conjunto != c0, ]; te <- d[d$conjunto == c0, ]
  pc <- gibbs(tr$OB_total_vol_mm3, X_de(tr), tr$conjunto, n_it = 3000, queima = 500)
  for (rep in 1:20) for (k in ks) { if (k == 0 && rep > 1) next
    ctl <- if (k > 0) sample(nrow(te), k) else integer(0); av <- setdiff(seq_len(nrow(te)), ctl)
    mu_t <- pc[, 1:4] %*% t(X_de(te))                       # iterações × exames
    s <- pc[, "dp_residual"]; t <- pc[, "dp_entre_conjuntos"]
    if (k > 0) { rr <- te$OB_total_vol_mm3[ctl] - t(mu_t[, ctl, drop = FALSE])  # exames × iterações
      w <- k / (k + s^2 / t^2); off <- w * colMeans(rr); v_off <- 1 / (k / s^2 + 1 / t^2) } else { off <- 0; v_off <- t^2 }
    z <- sapply(av, function(i) mean((te$OB_total_vol_mm3[i] - mu_t[, i] - off) / sqrt(s^2 + v_off)))
    zb <- sapply(av, function(i) mean((te$OB_total_vol_mm3[i] - mu_t[, i] - off) / sqrt(s^2 + t^2)))
    res <- rbind(res, data.frame(conjunto = c0, k = k, rep = rep, z_media = mean(z), pct_abaixo_p5 = 100 * mean(z < -1.645), z_media_sem_calib = mean(zb)))

  }
}
ag <- aggregate(cbind(abs_z_media = abs(z_media), pct_abaixo_p5) ~ k, data = aggregate(cbind(z_media, pct_abaixo_p5) ~ conjunto + k, res, mean), mean)
pc_ <- aggregate(cbind(z_media, pct_abaixo_p5) ~ conjunto + k, res, mean)
print(reshape(pc_[, c("conjunto", "k", "z_media")], idvar = "conjunto", timevar = "k", direction = "wide"), row.names = FALSE)
cat("\nMédia entre conjuntos do |z médio| e da % abaixo do P5, por número de controles locais:\n"); print(round(ag, 2), row.names = FALSE)
write.csv(pc_, file.path(saida, "bayes_calibracao_local.csv"), row.names = FALSE)
sink()
