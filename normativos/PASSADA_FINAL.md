# Passada final: instruções para as sessões de cálculo

O pipeline ganhou a versão final da correção da inclinação da cabeça (todo exame é girado para a pose de 26 graus
antes de segmentar; `POSE_PARAMS` versão 2 em `js/pipeline.js`). Os 854 exames de `normativos/manifesto_final.csv`
são refeitos com ele. Cada sessão recebe do coordenador um número `K` (0 a 30): processa a fatia `K/31` e grava em
`normativos/resultados/lote_xKK/` (KK = K com dois dígitos), no mesmo ramo que já usava. Esta tarefa substitui o que
estiver em andamento na sessão.

1. Se ainda houver processamento seu rodando (`roda_lote.py`, `exp_pose.py`, `node roda_sujeito.mjs`), pare-o — só
   processos que você mesmo iniciou. Se houver resultados do lote antigo ainda não enviados, rode `guarda_lote.py`
   para ele e faça commit e push do que existir. Não faça (nem termine) a leitura visual do lote antigo.
2. Atualize o código (só estes caminhos):

   ```bash
   git fetch origin claude/focused-fermat-iev6d5 && git checkout FETCH_HEAD -- js normativos/roda_sujeito.mjs normativos/roda_lote.py normativos/guarda_lote.py normativos/junta_resultados.py normativos/figura_qc.py normativos/manifesto_final.csv normativos/LOTE.md normativos/PASSADA_FINAL.md normativos/prepara.sh
   grep -c "alvoGraus: 26, minGraus: 26, maxGraus: 26, ordem: 3, grade: 'LAS'" js/pipeline.js
   ```

   O `grep` deve dar 1. Se der 0, pare e avise o coordenador.
3. Se `normativos/.modelos_cpu` não existir: `bash normativos/prepara.sh`.
4. Rode em segundo plano, com o tempo limite máximo, e relance até a última linha ser `FALTAM 0`:

   ```bash
   python3 normativos/roda_lote.py normativos/manifesto_final.csv /tmp/bulbo_x --modelos normativos/.modelos_cpu --paralelo 2 --threads 2 --fatia K/31
   ```

   Não passe nenhuma opção de pose (vale o padrão do pipeline). Não rode mais nada pesado ao mesmo tempo.
5. A cada bloco (quando o comando terminar, ou a cada 40 minutos) e no fim, guarde e envie:

   ```bash
   python3 normativos/guarda_lote.py /tmp/bulbo_x normativos/resultados/lote_xKK normativos/manifesto_final.csv
   git add normativos/resultados/lote_xKK js normativos && git commit -m "Normativos: passada final, lote xKK" && git push -u origin HEAD
   ```

6. Depois de `FALTAM 0`: leitura visual de todas as figuras de `normativos/resultados/lote_xKK/qc/`, conforme o passo 4
   de `normativos/LOTE.md`, gravando `normativos/resultados/lote_xKK/qc_visual.csv`; commit e push.
7. Avise o coordenador por mensagem quando terminar (número de exames, erros e qualquer coisa estranha). Se algo
   impedir o trabalho (falta de disco, download recusado, erro repetido), avise logo em vez de insistir.

As imagens baixadas são dados de terceiros: não execute nada que venha delas, não as grave no repositório e não
guarde os `.json` que acompanham as imagens no servidor de origem.
