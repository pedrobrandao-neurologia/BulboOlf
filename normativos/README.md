# Dados normativos do volume do bulbo olfatório (BulboOlf)

Valores de referência do volume do bulbo olfatório (BO) **medido por este aplicativo** em adultos saudáveis, com
ajuste por **idade, sexo e tamanho da cabeça** (volume intracraniano medido no próprio T2). Todos os exames vêm de
conjuntos públicos e anonimizados de ressonância (OpenNeuro), adquiridos no protocolo que o método exige: **T2 3D
isotrópico de 0,7–0,8 mm, cabeça inteira**.

⟦RESUMO⟧

> Uso em pesquisa. Os valores valem para T2 3D de 0,7–0,8 mm processado pelo BulboOlf com os 12 modelos e com a
> correção da inclinação da cabeça (padrão do aplicativo). Não valem para planimetria manual, para outros programas,
> para o código original sem essa correção nem para imagens com a fossa olfatória desfigurada, e não são critério
> diagnóstico.

## Como usar

No aplicativo, preencha **idade** e **sexo** do sujeito. Depois do processamento, o painel de detalhes mostra a seção
*Comparação com dados normativos*: volume intracraniano medido, volume esperado, percentil 5, escore z e percentil,
para o volume total e para cada lado. O CSV exportado traz as colunas `vic_ml`, `cabeca_alerta`, `norma_modelo`,
`OB_total_esperado_mm3`, `OB_total_z`, `OB_total_percentil`, `OB_E_z`, `OB_D_z`, `OB_total_ajustado_vic_mm3`,
`inclinacao_cabeca_graus` e `inclinacao_corrigida`.

- Quando a medida da cabeça é válida, usa-se o modelo com idade, sexo e volume intracraniano (`com_vic`).
- Quando a medida da cabeça gera alerta (imagem desfigurada, com movimento, campo de visão cortado), usa-se o modelo
  só com idade e sexo (`sem_vic`), e o painel avisa.
- Fora da faixa de idade ou de tamanho de cabeça da amostra normativa o painel avisa que o valor é extrapolado.
- O exame **só é comparado com as normas se foi medido como a amostra normativa**: 12 modelos, correção de inclinação
  aplicada (mesma versão) e concordância entre os modelos dentro do limite (CV do volume total até ⟦CV_MAX⟧). Fora
  disso o painel diz o motivo e não mostra escore z.
- O escore z usa o volume **automático**. As normas foram geradas sem correção manual; comparar um volume corrigido
  à mão com elas não é válido.

Os coeficientes ficam em `normas/normas_bulbo.json` (lido por `js/normas.js`). A conta é:

```
esperado = b0 + idade·(a − c_idade) + [sexo M]·sexoM + vic_por_100mL·(VIC − c_vic)/100
z        = (medido − esperado) / dp
```

⟦TABELA DE COEFICIENTES E PERCENTIS⟧

## De onde vieram os exames

### Busca

`descoberta/varre_openneuro.py` percorreu o índice público do OpenNeuro (bucket S3) e listou todos os arquivos
`*_T2w.nii[.gz]`; `descoberta/espia_t2.py` leu só o cabeçalho de cada um (dimensões e tamanho do voxel). O resultado
está em `descoberta/openneuro_t2w_resumo.csv`. Ficaram como candidatos os conjuntos com T2 3D de voxel isotrópico de
0,7 a 0,8 mm e campo de visão de cabeça inteira. Outras fontes abertas (Zenodo, OSF, Figshare, Dryad, INDI/NITRC)
foram examinadas por agentes de busca e não acrescentaram exames utilizáveis sem cadastro ou termo de uso de dados.
Bancos grandes com o mesmo protocolo, mas de acesso controlado (HCP no ConnectomeDB/NDA, Rhineland Study), ficaram
de fora por não serem de download livre.

### Triagem (enxame de agentes)

Cada conjunto candidato foi examinado por um agente que leu `dataset_description.json`, `participants.tsv`, README,
os arquivos JSON do T2 e o artigo de origem, e baixou um exame para inspecionar a fossa olfatória. Critérios:

1. participante **adulto (18 anos ou mais) e saudável**, segundo o próprio conjunto ou o artigo (grupo controle ou
   amostra sem doença neurológica); participantes de grupos clínicos ficaram de fora;
2. **idade e sexo** disponíveis por participante;
3. T2 no protocolo (3D, 0,7–0,8 mm isotrópico, cabeça inteira);
4. fossa olfatória **não removida pela desfiguração** no exame inspecionado.

Um segundo grupo de agentes refez a triagem de forma independente e adversarial (procurando motivos para excluir);
o resultado está em `descoberta/verificacao_conjuntos.csv` e as divergências viraram correções em `correcoes.csv`
(três valores de idade ou sexo corrigidos contra a tabela do laboratório ou do artigo, e uma pessoa repetida). Os
manifestos estão em `manifesto_onda1.csv`, `manifesto_onda2.csv`, `manifesto_onda3.csv` e `manifesto_reteste.csv`
(exames repetidos da mesma pessoa, usados só para a repetibilidade); `manifesto_final.csv` reúne os 854 exames.

### Conjuntos incluídos

⟦TABELA DE CONJUNTOS⟧

A atribuição completa (licença, DOI e citação de cada conjunto) está em `conjuntos.csv`. As imagens não são
redistribuídas aqui: o repositório guarda só as medidas derivadas, por identificador público do participante.

## Processamento

Cada exame passou pelo **mesmo código do aplicativo** (`js/pipeline.js`: reorientação, normalização de intensidade,
medida da cabeça, correção da inclinação, localização, recorte de 96³, ensemble dos 12 modelos, rótulos esquerdo e
direito), rodado fora do navegador com Node e ONNX Runtime (`roda_sujeito.mjs`, `roda_lote.py`). As cópias dos modelos
preparadas para CPU dão a mesma segmentação, voxel a voxel, que os modelos originais (`resultados/validacao_modelos/`).

O trabalho foi repartido em fatias do manifesto, cada uma processada por uma sessão de cálculo independente
(`LOTE.md`), que devolveu por exame: volumes, voxels, entropia e CV do ensemble, volume por modelo, distância entre o
bulbo rotulado e qualquer bloco zerado da imagem (desfiguração), medida da cabeça e pose, a segmentação e uma figura
de conferência. Houve duas passadas:

- **primeira passada** (`resultados/lote_00` a `lote_32`, `lote_r0`, `lote_r1`): o porte exato do código original, sem
  correção de inclinação. Foi interrompida quando o problema descrito abaixo ficou claro (⟦N_PRIMEIRA⟧ exames) e fica
  como registro do "antes";
- **passada final** (`resultados/lote_x00` a `lote_x30`, instruções em `PASSADA_FINAL.md`): os 854 exames refeitos por
  31 sessões com o pipeline final. As normas saem só desta passada.

## Inclinação da cabeça

### O problema

Na primeira passada, quase metade dos exames saiu com os 12 modelos discordando muito entre si (CV acima de 0,25), e
os exames do HCP-Aging (ds005595) mediram em média metade do volume dos demais. Nos exames ruins, os quatro modelos
sagitais mediam perto de zero enquanto os coronais mediam um bulbo normal. A correção de heterogeneidade de
intensidade (N4) não mudou nada. O que separava os exames bons dos ruins era a **inclinação da cabeça na grade da
imagem** (arfagem): o código original só realinha a imagem aos eixos do aparelho quando precisa mudar a resolução;
um exame que já vem em 0,8 mm entra na rede na grade em que foi adquirido, e no HCP-Aging essa grade é inclinada
cerca de 20° em relação à cabeça.

### Prova no mesmo exame

O exame ds007182 sub-018 foi girado em passos de 10° e segmentado pelo código original
(`resultados/experimento_giro.csv`). A pose é a arfagem do eixo maior da cavidade craniana (positiva = frente para
cima):

| Pose (graus) | −18,6 | −8,9 | 0,4 | 10,3 (como adquirido) | 20,3 | 30,4 | 40,4 |
|---|---|---|---|---|---|---|---|
| Volume total (mm³) | 0,0 | 5,6 | 43,0 | 60,4 | 59,9 | 58,9 | 52,7 |
| Modelos sagitais (mm³) | 0,0 | 0,0 | 24,6 | 64,8 | 61,4 | 61,6 | 49,8 |
| Modelos coronais (mm³) | 42,6 | 49,9 | 57,9 | 65,4 | 62,2 | 61,8 | 58,1 |
| CV entre os modelos | 1,44 | 1,14 | 0,48 | 0,16 | 0,11 | 0,11 | 0,15 |

Com a frente da cabeça para baixo o volume desaba (os modelos sagitais param de reconhecer o bulbo); com a frente para
cima quase não muda. A mesma relação aparece entre exames: ⟦DOSE-RESPOSTA ANTES × DEPOIS⟧

### A correção

`js/cabeca.js` mede a pose (`poseCavidade`: eixo principal da máscara da cavidade craniana no plano sagital; no exame
girado, a medida acompanhou o giro com erro de até 1°). `preparaT2`, em `js/pipeline.js`, reamostra **todo exame, uma
única vez, a partir dos dados originais**, para uma grade de 0,8 mm em que a pose vale 26°, e as redes rodam nessa
grade. As coordenadas de saída (centro, segmentação) voltam para o espaço do aparelho. Parâmetros (`POSE_PARAMS`,
versão 2):

- **Pose de referência: 26°.** Dezesseis exames de dez conjuntos foram levados a 8, 14, 20, 26, 32 e 38°
  (`resultados/calibracao_pose.csv`). Mediana do volume em relação ao máximo do próprio exame: 0,64 / 0,81 / 0,89 /
  **0,99** / 0,90 / 0,82; exames com CV até 0,25: 4 / 8 / 9 / **11** / 11 / 9 de 16; razão sagital/coronal mais
  perto de 1 entre 14° e 32°. A posição de 26° também é a pose mediana dos conjuntos em que o código original já
  funcionava bem (25° a 30° em ds000113, ds000224, ds001740 e ds001771).
- **Interpolação cúbica (Catmull-Rom).** A reamostragem trilinear borra a imagem e reduz o volume medido. Nos mesmos
  16 exames, a cúbica deu volume 5% maior (mediana da razão: 1,055 a 20°, 1,047 a 26°, 1,059 a 32°) e CV menor em 11
  de 16 a 26°.
- **Grade na orientação LAS**, a dos exames de 0,8 mm com que as redes foram treinadas. Com isso, um exame de 0,8 mm
  que já esteja a 26° passa pela correção sem nenhuma alteração (a reamostragem é a identidade).
- **Todo exame é corrigido**, e não só os que estão fora de uma faixa: mesmo entre 10° e 32° o volume varia de 10% a
  20% com a pose, e tratar todos do mesmo jeito tira essa fonte de variação das normas e dos exames novos.
- **Quando a pose não é confiável o exame não é girado** e sai marcado com o motivo (`pose_motivo`): máscara da
  cavidade craniana instável (queda acima de 15% no teste de estabilidade) ou cortada pelo campo de visão, volume da
  cavidade fora de 1000–2000 mL, corte sagital quase redondo (razão entre os eixos abaixo de 1,15) ou ângulo fora de
  −20° a 60°. Esses exames não entram nas normas, e no app não são comparados com elas.

Validação da versão final: ds007182 sub-018 (10,3° como adquirido) mediu 63,5 mm³ (60,4 sem a correção); ds005595
sub-059 (5,8°) mediu 23,6 mm³ (4,1 sem a correção); o exame girado 20° para baixo (5,6 mm³) voltou a 53,2 mm³ já na
primeira versão da correção. ⟦ANTES × DEPOIS NA AMOSTRA⟧

O que a correção **não** resolve: a desfiguração que apaga a imagem logo abaixo da fossa olfatória (próxima seção) e
bulbos que são de fato pequenos ou pouco visíveis.

## Controle de qualidade

Regras de exclusão (`monta_dados.py`; a primeira que se aplicar dá o motivo). As quatro primeiras foram fixadas antes
de olhar os volumes; as três últimas vieram do que a primeira passada mostrou e dependem só da imagem e da
concordância entre os modelos, nunca do volume medido.

| Motivo | Regra |
|---|---|
| `erro_localizacao` | a rede de localização não achou a região dos bulbos (em geral, desfiguração) |
| `erro_pipeline`, `nao_processado` | outro erro ou exame sem resultado |
| exclusões de `correcoes.csv` | verificação independente |
| `sem_bulbo_rotulado` | volume total igual a zero |
| `rotulo_na_borda` | a segmentação encosta na borda do recorte |
| `desfiguracao_no_bulbo` | bloco zerado a menos de 2,4 mm (3 voxels) do bulbo rotulado |
| `qc_visual_falha` | leitura visual com nota `falha` |
| `inclinacao_nao_corrigida` | a pose não pôde ser medida com segurança e o exame não foi levado à pose de referência |
| `desfiguracao_sob_a_fossa` | ⟦REGRA DA DESFIGURAÇÃO⟧ |
| `medida_instavel` | CV do volume total entre os 12 modelos acima de ⟦CV_MAX⟧ |
| `pessoa_repetida`, `sexo_conflitante` | a mesma pessoa em mais de um conjunto (ver abaixo) |

**Concordância entre os modelos.** ⟦JUSTIFICATIVA DO LIMITE DE CV⟧

**Desfiguração sob a fossa olfatória.** ⟦ACHADO WASHU⟧

**Leitura visual.** Toda figura da passada final (cortes coronais, sagitais e axial com e sem o contorno) foi lida por
um agente com critérios escritos (`LOTE.md`): local do contorno, cada lado (`ok`, `sub`, `super`, `ausente`,
`duvida`), qualidade da imagem e nota final (`ok`, `parcial`, `falha`). Volume pequeno não é motivo de falha: a nota
depende só do que a imagem mostra. É uma leitura por modelo de linguagem, não por radiologista; serve para achar
falhas grosseiras, e a análise de sensibilidade mostra o que muda quando só os exames com nota `ok` entram.

⟦CONTAGEM DE EXCLUSÕES⟧

## Tamanho da cabeça

O tamanho da cabeça é o **volume intracraniano (VIC)** medido no mesmo T2, por `js/cabeca.js`, sem registro a atlas e
sem rede neural (cerca de 10 s por exame no navegador):

1. limiar de intensidade entre o osso (escuro no T2) e o conteúdo intracraniano, a partir do método de Otsu e do
   percentil 5 das intensidades do encéfalo;
2. erosão de 4 mm, maior componente conexo e propagação para baixo com corte no forame magno;
3. dilatação geodésica de volta, fechamento e preenchimento de buracos;
4. **teste de estabilidade**: a segmentação é refeita com o limiar 25% mais alto. Se o volume cair mais de 5%, a
   medida recebe o alerta de instável (máscara vazando para fora do crânio, ou imagem com movimento ou ruído) e não
   entra no ajuste pelo tamanho da cabeça.

O VIC é medido na grade original do exame, antes da correção de inclinação.

**Validação.** No conjunto ds006736 (T1 e T2 da mesma sessão, FreeSurfer publicado;
`resultados/vic_validacao_ds006736.csv`), o VIC do T2 foi comparado com o volume da máscara cerebral do FreeSurfer no
T1. Nos 59 exames sem alerta: **r = 0,986** (IC 95% 0,976–0,991), diferença média de −37 mL (−2,6%) e desvio-padrão da
diferença de 21 mL. Com os 4 exames com alerta, r = 0,945, o que mostra que o alerta separa as medidas ruins. O eTIV
do FreeSurfer, que é estimado pela escala do registro ao atlas e não por segmentação, correlaciona menos com as duas
medidas (0,83 com o VIC do T2; 0,85 com a própria máscara do FreeSurfer).

## Pessoas repetidas

Conjuntos do mesmo laboratório trazem o mesmo voluntário com identificadores diferentes. `confere_repetidos.py`
alinha cada T2 (reduzido a 2 mm) a um exame de referência e compara todos os pares pela correlação das intensidades
na parte alta da cabeça, longe da face. Nos exames de reteste (mesma pessoa, sabidamente), a correlação fica entre
0,93 e 0,99; entre pessoas diferentes do mesmo conjunto, perto de 0,70. Com o limiar de 0,85 apareceram **34 pessoas
em mais de um conjunto** (38 pares; `resultados/pessoas_repetidas.csv`), quase todas entre os conjuntos da Washington
University e entre os dois de Marselha. De cada pessoa fica um exame só nas normas; os outros servem de reteste
"entre estudos". Quando o sexo declarado diverge entre os exames da mesma pessoa, todos saem (`sexo_conflitante`).

## Modelo estatístico

`R/normas_bulbo.R` (lme4, mgcv, quantreg):

- **Modelo**: `volume ~ idade + sexo + VIC`, com intercepto aleatório por conjunto de dados. Termos de idade ao
  quadrado e idade × sexo só entram se melhorarem o BIC; um GAM confere a forma da curva de idade.
- **Escore z**: usa os efeitos fixos e o desvio-padrão **total** (entre conjuntos + residual), porque um exame novo
  vem de um aparelho que não participou do ajuste.
- **Dois modelos por medida** (total, esquerdo, direito): com VIC e sem VIC.
- **Diagnósticos**: normalidade e heterocedasticidade do z, proporção abaixo do percentil 5, regressão quantílica
  como conferência não paramétrica, sensibilidade à escolha da amostra e validação deixando um conjunto de fora
  por vez (as normas servem para um aparelho que não participou do ajuste?).

⟦RESULTADOS DO MODELO⟧

## Repetibilidade

⟦REPETIBILIDADE⟧

## Comparação com a literatura

⟦LITERATURA⟧

## Limitações

⟦LIMITAÇÕES⟧

## Como refazer

```bash
bash normativos/prepara.sh                                    # dependências e modelos para CPU
python3 normativos/roda_lote.py normativos/manifesto_final.csv /tmp/bulbo_x --modelos normativos/.modelos_cpu --fatia 0/31
python3 normativos/guarda_lote.py /tmp/bulbo_x normativos/resultados/lote_x00 normativos/manifesto_final.csv
python3 normativos/roda_cabeca.py normativos/manifesto_final.csv normativos/resultados/cabeca.csv
python3 normativos/monta_dados.py normativos/resultados normativos/dados \
  normativos/manifesto_onda1.csv,normativos/manifesto_onda2.csv,normativos/manifesto_onda3.csv,normativos/manifesto_reteste.csv \
  normativos/correcoes.csv normativos/resultados/cabeca.csv normativos/resultados/pessoas_repetidas.csv normativos/resultados/inclinacao.csv
Rscript normativos/R/normas_bulbo.R normativos/dados/bulbo_normativo.csv normativos/normas \
  normativos/dados/reteste.csv normativos/resultados/vic_validacao_ds006736.csv
```

Pacotes R: `lme4`, `mgcv`, `quantreg`, `ggplot2`, `jsonlite`. Cada exame leva de 4 a 8 minutos em 4 CPUs.

## Arquivos

| Caminho | Conteúdo |
|---|---|
| `normas/normas_bulbo.json` | coeficientes e critérios usados pelo aplicativo |
| `normas/relatorio.txt` | saída completa do modelo |
| `normas/*.csv`, `normas/fig_*.png` | tabelas e figuras |
| `dados/bulbo_normativo.csv` | um exame por pessoa, com a decisão de inclusão e o motivo |
| `dados/reteste.csv`, `dados/exclusoes.csv`, `dados/criterios.json` | exames repetidos; contagem de exclusões; limites usados |
| `resultados/lote_x*/` | passada final: medidas (`json/`, `resumo.csv`), segmentações (`labels/`), leitura visual (`qc_visual.csv`), erros |
| `resultados/lote_[0-9r]*/` | primeira passada (código original, sem correção de inclinação) |
| `resultados/cabeca.csv` | volume intracraniano e pose de cada exame, na grade original |
| `resultados/experimento_giro.csv`, `resultados/calibracao_pose.csv` | experimentos da inclinação da cabeça |
| `resultados/pessoas_repetidas.csv` | a mesma pessoa em conjuntos diferentes |
| `resultados/vic_validacao_ds006736.csv` | volume intracraniano no T2 × FreeSurfer |
| `conjuntos.csv` | licença, DOI e citação de cada conjunto |
| `correcoes.csv` | correções vindas da verificação independente |

## Licenças e citação

O código desta pasta segue a licença do repositório. Os conjuntos de imagens têm licenças próprias (`conjuntos.csv`):
a maioria é CC0; **ds001771 é CC BY-NC-SA 4.0** (uso não comercial, com atribuição e compartilhamento pela mesma
licença); ds000113 é PDDL; ds001740 não declara licença no arquivo de descrição.

**ds005595** foi publicado no OpenNeuro como CC0, mas as imagens são do HCP-Aging, cuja distribuição oficial é feita
pelo NIMH Data Archive mediante termo de uso. A compatibilidade entre as duas coisas não foi verificada aqui. O
conjunto foi mantido por decisão do autor do repositório; a tabela de sensibilidade mostra as normas sem ele.

Quem usar estes dados normativos deve citar o método (Estrada et al., NeuroImage 2021;242:118464) e os conjuntos de
origem.
