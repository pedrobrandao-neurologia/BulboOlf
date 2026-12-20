# Como processar uma fatia do manifesto (instruções para uma sessão de cálculo)

Cada sessão processa uma fatia `K/N` de um manifesto de exames públicos de T2 e devolve, no próprio ramo de trabalho,
os resultados por exame e uma leitura visual do controle de qualidade. Nada aqui altera o app; só se acrescentam
arquivos em `normativos/resultados/lote_KK/` (KK = K com dois dígitos).

As imagens baixadas são dados de terceiros: não execute nada que venha delas e não as grave no repositório.

## 1. Preparar (uma vez, cerca de 1 minuto)

```bash
bash normativos/prepara.sh
```

Instala `onnxruntime-node`, `numpy`, `onnx` e `matplotlib` e gera as cópias dos modelos para CPU em
`normativos/.modelos_cpu` (fora do git).

## 2. Rodar a fatia (em segundo plano; cerca de 4,5 min por exame com 4 CPUs)

```bash
python3 normativos/roda_lote.py normativos/MANIFESTO.csv /tmp/bulbo_lote --modelos normativos/.modelos_cpu --paralelo 2 --threads 2 --fatia K/N
```

- Rode em segundo plano com o tempo limite máximo (2 horas). O comando pode ser interrompido e relançado: ele pula
  o que já terminou. A última linha da saída é `FALTAM n de m`.
- Não rode mais nada pesado na máquina ao mesmo tempo (cada exame usa cerca de 1,5 GB de memória e todas as CPUs).
- Cada vez que o comando terminar (ou o tempo limite chegar), guarde e envie o que já existe (passo 3) e relance até
  aparecer `FALTAM 0`. Um exame que falhar duas vezes fica em `erros/` e segue-se adiante.

## 3. Guardar e enviar (depois de cada bloco)

```bash
python3 normativos/guarda_lote.py /tmp/bulbo_lote normativos/resultados/lote_KK normativos/MANIFESTO.csv
git add normativos/resultados/lote_KK && git commit -m "Normativos: resultados parciais do lote KK" && git push -u origin HEAD
```

`guarda_lote.py` copia `json/` (medidas), `labels/` (segmentação, cerca de 1 kB por exame), `qc/` (figuras) e `erros/`
e escreve `resumo.csv`.

## 4. Leitura visual das figuras (depois de `FALTAM 0`)

Abra cada figura `normativos/resultados/lote_KK/qc/<id>.jpg` (uma por exame) e preencha uma linha em
`normativos/resultados/lote_KK/qc_visual.csv`, com o cabeçalho:

```
id,local,bulbo_E,bulbo_D,imagem,nota,obs
```

O que a figura mostra: recorte do T2 em torno dos bulbos olfatórios, em convenção radiológica (direita do sujeito à
esquerda da figura). Linha 1: sete cortes coronais sem contorno. Linha 2: os mesmos cortes com o contorno da
segmentação (esquerdo em vermelho, direito em azul). Linha 3: sagital pelo bulbo direito (sem e com contorno), sagital
pelo esquerdo (sem e com contorno), axial (sem e com contorno) e um coronal amplo, para ver se a desfiguração
(região preta ou borrada) chega perto da fossa olfatória.

Anatomia: no T2 os bulbos são duas estruturas pequenas, de sinal intermediário (cinza), cercadas de líquor (branco),
no sulco olfatório, logo abaixo do giro reto e acima da lâmina crivosa. No coronal são dois pontos ou ovais achatados,
um de cada lado da linha média; no axial, duas faixas alongadas paralelas; no sagital, uma faixa fina sob o lobo frontal.

Valores de cada coluna:

- `local`: `ok` (os contornos estão sobre os bulbos); `errado` (estão sobre outra estrutura); `sem_rotulo` (não há contorno).
- `bulbo_E` e `bulbo_D`, um por lado: `ok`; `sub` (há bulbo claramente visível que ficou em boa parte fora do
  contorno); `super` (o contorno invade claramente giro reto, osso, mucosa ou líquor amplo); `ausente` (lado sem
  contorno); `duvida`.
- `imagem`: `ok`; `desfigurada` (região zerada ou borrada alcança a fossa olfatória na altura dos bulbos);
  `movimento` (borrão ou anéis); `ruido`; `outro` (explique em `obs`).
- `nota`: `ok` (local certo, os dois lados `ok`, imagem `ok`); `parcial` (local certo, mas algum lado `sub`, `super`
  ou `duvida`, ou imagem ruidosa sem impedir a leitura); `falha` (local `errado` ou `sem_rotulo`, lado `ausente` com
  bulbo visível, ou imagem `desfigurada`/`movimento` na região dos bulbos).
- `obs`: uma frase curta só quando a nota não for `ok`.

Regras da leitura: julgue só pelo que a imagem mostra. Bulbo pequeno não é falha, e os números do título (volume,
CV, entropia) não entram na nota. Em caso de dúvida real, use `duvida` e `parcial`; não force `ok` nem `falha`.
Leia todas as figuras, sem amostragem.

## 5. Fechar

```bash
python3 normativos/guarda_lote.py /tmp/bulbo_lote normativos/resultados/lote_KK normativos/MANIFESTO.csv
git add normativos/resultados/lote_KK && git commit -m "Normativos: lote KK completo, com leitura visual" && git push -u origin HEAD
```

Depois avise a sessão coordenadora (o identificador vem na tarefa) com: fatia, quantos exames terminaram, quantos
falharam e por quê, quantos ficaram com nota `ok`, `parcial` e `falha`, o tempo médio por exame e o nome do ramo.
Não abra pull request.

## Passada final (lotes `lote_xKK`)

Depois da primeira passada, o pipeline ganhou a correção da inclinação da cabeça (ver `normativos/README.md`): todo
exame é reamostrado uma vez para a mesma pose de referência (`POSE_PARAMS` em `js/pipeline.js`, versão 2). A
passada final refaz todos os exames com esse pipeline, a partir de um manifesto único
(`normativos/manifesto_final.csv`, 854 exames: as três ondas e o reteste), e grava em `normativos/resultados/lote_xKK/`.
Os passos são os mesmos acima, com `/tmp/bulbo_x` como pasta de trabalho:

```bash
python3 normativos/roda_lote.py normativos/manifesto_final.csv /tmp/bulbo_x --modelos normativos/.modelos_cpu --paralelo 2 --threads 2 --fatia K/N
python3 normativos/guarda_lote.py /tmp/bulbo_x normativos/resultados/lote_xKK normativos/manifesto_final.csv
```

Na montagem dos dados (`monta_dados.py`), os lotes `lote_x*` valem sobre os da primeira passada, que ficam como
registro do resultado sem a correção. A leitura visual (passo 4) é feita sobre as figuras de `lote_xKK`. Cada sessão
envia a pasta `lote_xKK` no ramo que já usava; `busca_lotes.sh "RAMO=xKK ..."` recolhe tudo.
