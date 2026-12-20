# Dados normativos do volume do bulbo olfatório (BulboOlf)

Valores de referência do volume do bulbo olfatório (BO) **medido por este aplicativo** em adultos saudáveis, com
ajuste por **idade, sexo e tamanho da cabeça** (volume intracraniano medido no próprio T2). Todos os exames vêm de
conjuntos públicos e anonimizados de ressonância (OpenNeuro), adquiridos no protocolo que o método exige: **T2 3D
de alta resolução (voxel de 0,7 a 0,8 mm, isotrópico ou quase), cabeça inteira**.

**Em resumo** (os detalhes e as ressalvas estão nas seções abaixo):

- **Amostra**: 577 adultos saudáveis de 18 a 89 anos (61% mulheres), de 19 conjuntos públicos, todos em
  aparelhos de 3 T. Partiu-se de 854 exames de 766 pessoas (802 participantes pelos identificadores dos conjuntos;
  34 pessoas aparecem em mais de um conjunto). 514 dos incluídos têm medida válida do tamanho da cabeça.
- **Volume total**: 39,0 ± 14,2 mm³ (esquerdo 19,5 ± 7,5; direito 19,6 ± 7,9; sem assimetria).
- **Idade**: −0,12 mm³ por ano (IC 95% −0,19 a −0,05), cerca de 1,2 mm³ a menos por década. É uma
  comparação entre pessoas de idades diferentes; ninguém foi acompanhado no tempo.
- **Tamanho da cabeça**: +2,6 mm³ a cada 100 mL de volume intracraniano (IC 95% 1,8 a 3,5).
- **Sexo**: sem levar a cabeça em conta, os homens medem 3,9 mm³ a mais; a igual idade e tamanho de cabeça, a
  diferença é de 0,2 mm³ (IC 95% −2,2 a 2,7), ou seja, o tamanho da cabeça explica a diferença entre os sexos.
- **Dispersão**: desvio-padrão de 13,5 mm³ (12,2 dentro de um conjunto; 5,7 entre conjuntos). Para uma mulher de 50 anos
  com cabeça de tamanho médio para o sexo, o esperado é 38,3 mm³ e o percentil 5 é 16,1 mm³; para um homem, 41,6 e 19,4 mm³.
- **Repetibilidade**: ICC de 0,72 (IC 95% 0,48 a 0,87) entre exames da mesma pessoa no mesmo estudo; diferença
  mínima detectável de 15 mm³.

Três ressalvas pesam na interpretação. O volume medido aqui é em média 25% menor que o publicado pelos autores do
método na coorte em que ele foi treinado. Cerca de um em cada cinco exames ficou de fora porque os modelos não
concordaram entre si, e esses são sobretudo os de bulbo pequeno: as normas quase não graduam bulbos muito pequenos
(um volume igual a zero daria z de −2,8 aos 50 anos). E o nível muda de um conjunto de dados para outro: num
conjunto que não participou do ajuste, o z médio fica tipicamente a 0,3–0,4 desvio-padrão do zero e chegou a −1,0 e
+1,4 nos dois casos extremos. Ver *Limitações*.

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
  aplicada (mesma versão) e concordância entre os modelos dentro do limite (CV do volume total até 0,25). Fora
  disso o painel diz o motivo e não mostra escore z.
- Um bulbo muito pequeno tende a sair como "medida instável, não comparável", e não como um z muito baixo, e o z tem
  um piso (ver a nota depois da tabela de percentis). O aviso de medida instável não diz, por si só, se o bulbo é
  pequeno ou se a imagem é ruim.
- O z de um exame isolado tem erro de medida considerável (ver *Repetibilidade*) e não inclui o desvio próprio de cada
  aparelho (ver *Modelo estatístico*). Para comparar grupos, o mais seguro é ter controles no mesmo aparelho.
- O escore z usa o volume **automático**. As normas foram geradas sem correção manual; comparar um volume corrigido
  à mão com elas não é válido.

Os coeficientes ficam em `normas/normas_bulbo.json` (lido por `js/normas.js`). A conta é:

```
esperado = b0 + idade·(a − c_idade) + [sexo M]·sexoM + vic_por_100mL·(VIC − c_vic)/100
z        = (medido − esperado) / dp
```

| Medida | Modelo | n | b0 (mm³) | idade (mm³/ano) | sexoM (mm³) | vic_por_100mL (mm³) | dp (mm³) | DP residual | DP entre conjuntos |
|---|---|---|---|---|---|---|---|---|---|
| total | `com_vic` | 514 | 39,49 | −0,120 | 0,21 | 2,65 | 13,49 | 12,25 | 5,65 |
| total | `sem_vic` | 577 | 38,74 | −0,126 | 3,88 | — | 14,09 | 12,81 | 5,87 |
| esquerdo | `com_vic` | 514 | 19,58 | −0,076 | −0,22 | 1,12 | 7,11 | 6,70 | 2,37 |
| esquerdo | `sem_vic` | 577 | 19,22 | −0,075 | 1,46 | — | 7,37 | 6,92 | 2,54 |
| direito | `com_vic` | 514 | 19,72 | −0,048 | 0,47 | 1,53 | 7,63 | 6,91 | 3,24 |
| direito | `sem_vic` | 577 | 19,30 | −0,055 | 2,46 | — | 7,87 | 7,18 | 3,24 |

Centros: `c_idade` = 50 anos; `c_vic` = 1403 mL. `dp` é o desvio-padrão total (residual e entre conjuntos somados em
variância). A faixa de validade usada pelo aplicativo vai de 18 a 89 anos completos e de 1092 a 1799 mL de volume
intracraniano (percentis 0,5 e 99,5 da amostra, que vai de 1045 a 1825 mL); fora dela o valor é extrapolado. No modelo
com tamanho da cabeça a reta foi a forma escolhida pelo BIC; no modelo sem tamanho da cabeça ela foi mantida por uma
margem definida depois de ver os dados (ver *Modelo estatístico*).

Exemplo: mulher de 65 anos, volume intracraniano de 1350 mL, volume total medido de 22,0 mm³. Esperado =
39,49 + (−0,120)·(65 − 50) + 2,65·(1350 − 1403)/100 = 36,3 mm³; z = (22,0 − 36,3)/13,49 =
−1,06, percentil 14.

**Percentis do volume total (mm³)**, pelo modelo `com_vic`, no volume intracraniano médio de cada sexo (mulheres 1359 mL;
homens 1475 mL). A tabela completa, de 5 em 5 anos, está em `normas/percentis_total_idade_sexo.csv`.

| Idade | Sexo | Esperado (P50) | P5 | P10 | P25 | P75 | P90 | P95 |
|---|---|---|---|---|---|---|---|---|
| 20 | F | 41,9 | 19,7 | 24,6 | 32,8 | 51,0 | 59,2 | 64,1 |
| 30 | F | 40,7 | 18,5 | 23,4 | 31,6 | 49,8 | 58,0 | 62,9 |
| 40 | F | 39,5 | 17,3 | 22,2 | 30,4 | 48,6 | 56,8 | 61,7 |
| 50 | F | 38,3 | 16,1 | 21,0 | 29,2 | 47,4 | 55,6 | 60,5 |
| 60 | F | 37,1 | 14,9 | 19,8 | 28,0 | 46,2 | 54,4 | 59,3 |
| 70 | F | 35,9 | 13,7 | 18,6 | 26,8 | 45,0 | 53,2 | 58,1 |
| 80 | F | 34,7 | 12,6 | 17,5 | 25,6 | 43,8 | 52,0 | 56,9 |
| 20 | M | 45,2 | 23,0 | 27,9 | 36,1 | 54,3 | 62,5 | 67,4 |
| 30 | M | 44,0 | 21,8 | 26,7 | 34,9 | 53,1 | 61,3 | 66,2 |
| 40 | M | 42,8 | 20,6 | 25,5 | 33,7 | 51,9 | 60,1 | 65,0 |
| 50 | M | 41,6 | 19,4 | 24,3 | 32,5 | 50,7 | 58,9 | 63,8 |
| 60 | M | 40,4 | 18,2 | 23,1 | 31,3 | 49,5 | 57,7 | 62,6 |
| 70 | M | 39,2 | 17,0 | 21,9 | 30,1 | 48,3 | 56,5 | 61,4 |
| 80 | M | 38,0 | 15,8 | 20,7 | 28,9 | 47,1 | 55,3 | 60,2 |

Os percentis saem de uma distribuição normal com desvio-padrão constante. Em idosos o percentil 5 dessa conta fica
provavelmente baixo demais (ver *Modelo estatístico*). O z tem um piso: um volume igual a zero daria z de −3,1 aos 20
anos, −2,8 aos 50 e −2,6 aos 80 (mulher com cabeça de tamanho médio para o sexo), e o menor z entre os 514 exames da
amostra com tamanho da cabeça é −2,49. Um critério como "z abaixo de −2,5" praticamente não pode ser atingido.

**Valores observados** (sem modelo) do volume total, por faixa de idade e sexo (`normas/tabela_bruta_faixa_sexo.csv`):

| Faixa de idade | Sexo | n | Média (mm³) | DP | Mediana | P5 observado |
|---|---|---|---|---|---|---|
| 18–29 | F | 179 | 40,7 | 13,6 | 39,4 | 19,4 |
| 30–39 | F | 40 | 37,8 | 12,0 | 37,1 | 18,2 |
| 40–49 | F | 23 | 36,8 | 12,8 | 36,9 | 18,9 |
| 50–59 | F | 22 | 29,8 | 11,4 | 28,7 | 16,4 |
| 60–69 | F | 41 | 35,0 | 11,5 | 33,3 | 22,0 |
| 70–79 | F | 28 | 35,9 | 12,3 | 35,6 | 17,2 |
| 80+ | F | 20 | 28,3 | 9,2 | 26,6 | 17,0 |
| 18–29 | M | 83 | 47,9 | 16,5 | 46,6 | 21,7 |
| 30–39 | M | 41 | 44,4 | 15,1 | 44,0 | 24,6 |
| 40–49 | M | 18 | 37,9 | 12,9 | 35,3 | 24,0 |
| 50–59 | M | 22 | 35,1 | 13,2 | 36,1 | 17,1 |
| 60–69 | M | 21 | 31,9 | 8,8 | 32,3 | 18,4 |
| 70–79 | M | 23 | 34,1 | 11,1 | 33,8 | 16,5 |
| 80+ | M | 16 | 32,1 | 12,4 | 28,9 | 19,2 |

## De onde vieram os exames

### Busca

`descoberta/varre_openneuro.py` percorreu o índice público do OpenNeuro (bucket S3) e listou todos os arquivos
`*_T2w.nii[.gz]`; `descoberta/espia_t2.py` leu só o cabeçalho de cada um (dimensões e tamanho do voxel). O resultado
está em `descoberta/openneuro_t2w_resumo.csv`. Ficaram como candidatos os conjuntos com T2 3D de voxel de cerca de 0,7 a
0,8 mm e campo de visão de cabeça inteira. Outras fontes abertas (Zenodo, OSF, Figshare, Dryad, INDI/NITRC)
foram examinadas por agentes de busca e não acrescentaram exames utilizáveis sem cadastro ou termo de uso de dados.
Bancos grandes com o mesmo protocolo, mas de acesso controlado (HCP no ConnectomeDB/NDA, Rhineland Study), ficaram
de fora por não serem de download livre.

### Triagem (enxame de agentes)

Cada conjunto candidato foi examinado por um agente que leu `dataset_description.json`, `participants.tsv`, README,
os arquivos JSON do T2 e o artigo de origem, e baixou um exame para inspecionar a fossa olfatória. Critérios:

1. participante **adulto (18 anos ou mais) e saudável**, segundo o próprio conjunto ou o artigo (grupo controle ou
   amostra sem doença neurológica); participantes de grupos clínicos ficaram de fora;
2. **idade e sexo** disponíveis por participante;
3. T2 no protocolo (3D, voxel de 0,7 a 0,8 mm, cabeça inteira). Na maioria dos conjuntos o voxel é isotrópico de
   0,8 mm (0,7 mm no ds008826); em três ele é ligeiramente anisotrópico: 0,70 × 0,67 × 0,67 mm no ds000113 e
   0,83 × 0,80 × 0,80 mm no ds003701 e no ds003404;
4. fossa olfatória **não removida pela desfiguração** no exame inspecionado.

Um segundo grupo de agentes refez a triagem de forma independente e adversarial (procurando motivos para excluir);
o resultado está em `descoberta/verificacao_conjuntos.csv` e as divergências viraram correções em `correcoes.csv`
(três valores de idade ou sexo corrigidos contra a tabela do laboratório ou do artigo). Os
manifestos estão em `manifesto_onda1.csv`, `manifesto_onda2.csv`, `manifesto_onda3.csv` e `manifesto_reteste.csv`
(exames repetidos da mesma pessoa, usados só para a repetibilidade); `manifesto_final.csv` reúne os 854 exames.

### Conjuntos incluídos

| Conjunto | Aparelho e local | Participantes | Incluídos | Mulheres | Idade (mín–mediana–máx) | Volume total, média ± DP (mm³) | Licença |
|---|---|---|---|---|---|---|---|
| ds000113 | Philips Achieva 3 T, Magdeburg | 20 | 16 | 6 | 22,5–27,5–37,5 | 45,7 ± 13,8 | PDDL 1.0 (segundo o artigo; campo License ausente) |
| ds000224 | Siemens Trio 3 T, Washington University | 10 | 9 | 5 | 24–28–34 | 42,2 ± 9,6 | CC0 |
| ds001740 | Siemens Prisma 3 T, Marselha | 25 | 18 | 14 | 19–24–73 | 44,7 ± 15,2 | Não declarada no dataset_description.json |
| ds001771 | Siemens Prisma 3 T, Marselha | 40 | 35 | 25 | 18–23–41 | 46,8 ± 15,3 | CC BY-NC-SA 4.0 |
| ds002382 | Siemens Prisma 3 T, Washington University | 60 | 38 | 22 | 19–66–81 | 35,2 ± 12,0 | CC0 |
| ds003404 | Siemens Trio 3 T, Rutgers (RUBIC) | 9 | 5 | 1 | 26–45–55 | 42,6 ± 6,9 | CC0 |
| ds003452 | Siemens Prisma 3 T, Washington University | 1 | 1 | 0 | 39–39–39 | 74,2 ± — | CC0 |
| ds003465 | Siemens Prisma 3 T, Washington University | 24 | 9 | 8 | 19–30–35 | 48,4 ± 12,7 | CC0 |
| ds003653 | Siemens Prisma 3 T, Pittsburgh | 47 | 43 | 33 | 19,3–26,9–44,3 | 37,4 ± 13,6 | CC0 |
| ds003701 | Siemens Trio 3 T, Rutgers (RUBIC) | 96 | 59 | 31 | 18–22–38 | 41,9 ± 14,1 | CC0 |
| ds003717 | Siemens Prisma 3 T, Washington University | 60 | 26 | 23 | 18–22,5–34 | 36,7 ± 11,7 | CC0 |
| ds003814 | Siemens Prisma 3 T | 10 | 7 | 3 | 29–30–40 | 40,2 ± 12,0 | CC0 |
| ds004078 | Siemens Prisma 3 T, Pequim | 12 | 12 | 4 | 23–25–30 | 61,8 ± 15,8 | CC0 |
| ds004285 | Siemens Prisma 3 T, Washington University | 78 | 52 | 42 | 19–25,5–81 | 36,3 ± 12,6 | CC0 |
| ds004466 | Siemens Prisma 3 T, Brighton | 25 | 20 | 15 | 18–33–68 | 42,7 ± 12,0 | CC0 |
| ds005595 | Siemens Prisma 3 T, quatro centros do HCP-Aging | 196 | 177 | 96 | 36–60,4–89,8 | 34,7 ± 11,9 | CC0 no OpenNeuro; as imagens são do HCP-Aging, cuja distribuição oficial é pelo NDA com termo de uso (compatibilidade não verificada) |
| ds007182 | Philips Achieva dStream 3 T, Amsterdã | 22 | 21 | 12 | 18,8–21,1–24,9 | 50,6 ± 17,3 | CC0 |
| ds007862 | Siemens Prisma 3 T, Minnesota (CMRR) | 10 | 5 | 3 | 21–26–34 | 47,0 ± 12,2 | CC0 |
| ds008826 | Siemens Prisma 3 T, University of Southern California | 57 | 24 | 10 | 51–61–70 | 27,5 ± 10,2 | CC0 |
| **Total** | | **802** | **577** | **353** | **18–33,1–89,8** | **39,0 ± 14,2** | |

A idade não se distribui por igual entre os conjuntos: dos 149 incluídos com 60 anos ou mais, 89 vêm do ds005595
(HCP-Aging) e os outros de ds004285, ds002382, ds008826, ds001740 e ds004466; os 262 com menos de 30 anos vêm de 16 conjuntos.
No ds000113 a idade é publicada em faixas de 5 anos e entra como o ponto médio da faixa.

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
  correção de inclinação. Foi interrompida quando o problema descrito abaixo ficou claro (666 exames) e fica
  como registro do "antes";
- **passada final** (`resultados/lote_x00` a `lote_x29` e `lote_x30s0` a `lote_x30s4`, instruções em
  `PASSADA_FINAL.md`): os 854 exames refeitos com o pipeline final, por 29 sessões de cálculo e pela sessão principal.
  As normas saem só desta passada: o exame que não tem resultado nela fica de fora, mesmo que a primeira tenha dado
  um volume.

## Inclinação da cabeça

### O problema

Na primeira passada, cerca de metade dos exames saiu com os 12 modelos discordando muito entre si (CV acima de 0,25), e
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
cima quase não muda. A mesma relação aparece entre exames: nos 605 exames com as duas medidas e inclinação corrigida, a mediana
do volume pelo código original sobe de 14,8 mm³ nas cabeças com pose abaixo de 4° para 44,5 mm³ entre 28° e 32°,
e a proporção de medidas estáveis (CV até 0,25) vai de 8% a 78% (tabela em *Antes e depois*).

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

### Antes e depois

**No mesmo exame.** As versões giradas do ds007182 sub-018 (as mesmas da tabela de *Prova no mesmo exame*) passaram pelo
pipeline final:

| Pose da entrada (graus) | −18,6 | −8,9 | 0,4 | 10,3 (como adquirido) | 20,3 | 30,4 | 40,4 |
|---|---|---|---|---|---|---|---|
| Código original (mm³) | 0,0 | 5,6 | 43,0 | 60,4 | 59,9 | 58,9 | 52,7 |
| Pipeline final (mm³) | 57,9 | 55,8 | 59,9 | 63,5 | 58,9 | 56,3 | 60,4 |
| CV entre os modelos, pipeline final | 0,10 | 0,11 | 0,11 | 0,11 | 0,12 | 0,12 | 0,10 |

Nas entradas giradas o volume fica entre 55,8 e 60,4 mm³, com CV entre os modelos de até 0,12, contra 0 a 60 mm³ no código
original. Essas entradas passaram por uma reamostragem trilinear a mais (a do próprio giro de teste), que borra a imagem,
o que pode explicar parte da diferença para os 63,5 mm³ do exame como adquirido. Outro exemplo: ds005595 sub-059 (pose de
5,8° no aparelho) mediu 4,1 mm³ pelo código original e 23,6 mm³ com a correção.

**Na amostra.** 613 exames têm medida nas duas passadas (antes = código original; depois = pipeline final). A tabela
mostra os 605 em que a inclinação foi corrigida, pela pose da cabeça no aparelho. "Estável" é CV entre os modelos até 0,25:

| Pose no aparelho (graus) | Exames | Mediana antes (mm³) | Mediana depois (mm³) | Volume zero antes | Volume zero depois | CV mediano antes | CV mediano depois | Estáveis antes (%) | Estáveis depois (%) |
|---|---|---|---|---|---|---|---|---|---|
| abaixo de 4 | 119 | 14,8 | 33,3 | 9 | 0 | 0,58 | 0,12 | 8 | 92 |
| 4–8 | 41 | 20,0 | 34,3 | 1 | 0 | 0,44 | 0,11 | 32 | 88 |
| 8–12 | 50 | 25,1 | 33,0 | 2 | 0 | 0,37 | 0,19 | 34 | 64 |
| 12–16 | 95 | 30,7 | 32,8 | 1 | 0 | 0,27 | 0,17 | 43 | 67 |
| 16–20 | 132 | 31,5 | 32,5 | 0 | 2 | 0,20 | 0,16 | 64 | 75 |
| 20–24 | 62 | 36,6 | 37,1 | 0 | 0 | 0,16 | 0,15 | 76 | 74 |
| 24–28 | 51 | 35,9 | 35,3 | 0 | 0 | 0,17 | 0,16 | 78 | 80 |
| 28–32 | 40 | 44,5 | 44,3 | 1 | 1 | 0,13 | 0,12 | 78 | 80 |
| 32 ou mais | 15 | 37,4 | 38,4 | 0 | 0 | 0,13 | 0,13 | 67 | 80 |

A correlação de Spearman entre a pose no aparelho e o volume caiu de 0,44 para 0,13 (dentro dos conjuntos com 8 exames ou
mais, 585 exames, de 0,17 para 0,10). A dependência diminui, mas não some. Com conjunto e idade no modelo, o volume ainda
sobe 0,27 mm³ por grau de pose no aparelho (erro-padrão 0,13; antes da correção, 0,49), e os 40 exames adquiridos entre 28° e
32° medem 8,0 mm³ a mais que os demais do mesmo conjunto e da mesma idade (erro-padrão 2,7), o mesmo excesso de antes da
correção (7,9 mm³). A causa desse excesso não foi identificada: pode ser um resto do efeito da posição, ou a medida de pose,
que depende do formato do crânio, estar marcando uma diferença anatômica.

Por conjunto:

| Conjunto | Pose mediana (graus) | Exames | Mediana antes (mm³) | Mediana depois (mm³) | CV mediano antes | CV mediano depois | Estáveis antes (%) | Estáveis depois (%) |
|---|---|---|---|---|---|---|---|---|
| ds000113 | 26,5 | 16 | 37,1 | 44,3 | 0,18 | 0,15 | 75 | 75 |
| ds000224 | 27,5 | 8 | 41,6 | 41,0 | 0,15 | 0,17 | 75 | 88 |
| ds001740 | 29,8 | 21 | 48,6 | 45,6 | 0,13 | 0,12 | 86 | 81 |
| ds001771 | 26,9 | 31 | 45,6 | 42,5 | 0,12 | 0,13 | 94 | 87 |
| ds002382 | 17,0 | 46 | 27,4 | 30,7 | 0,24 | 0,19 | 59 | 70 |
| ds003404 | 16,1 | 5 | 23,9 | 34,8 | 0,27 | 0,15 | 40 | 60 |
| ds003452 | 10,3 | 1 | 73,7 | 74,2 | 0,29 | 0,20 | 0 | 100 |
| ds003465 | 14,1 | 11 | 39,4 | 35,3 | 0,33 | 0,31 | 36 | 45 |
| ds003653 | 18,4 | 42 | 34,3 | 34,3 | 0,14 | 0,10 | 83 | 90 |
| ds003701 | 18,4 | 47 | 37,2 | 40,4 | 0,20 | 0,15 | 70 | 79 |
| ds003717 | 14,8 | 46 | 17,7 | 20,7 | 0,39 | 0,27 | 26 | 46 |
| ds003814 | 12,5 | 7 | 30,2 | 35,8 | 0,21 | 0,18 | 57 | 86 |
| ds004078 | 21,9 | 10 | 60,9 | 56,8 | 0,10 | 0,08 | 100 | 100 |
| ds004285 | 16,4 | 58 | 33,0 | 33,0 | 0,21 | 0,15 | 59 | 86 |
| ds004466 | 17,5 | 18 | 41,7 | 41,2 | 0,18 | 0,13 | 67 | 89 |
| ds005595 | 1,7 | 157 | 16,4 | 33,8 | 0,56 | 0,11 | 12 | 92 |
| ds007182 | 16,9 | 20 | 43,3 | 46,8 | 0,14 | 0,09 | 75 | 95 |
| ds007862 | 22,5 | 7 | 23,0 | 29,2 | 0,29 | 0,29 | 43 | 43 |
| ds008826 | 22,4 | 54 | 16,4 | 17,7 | 0,30 | 0,26 | 33 | 44 |

O ganho está onde a cabeça ficava mais inclinada: no ds005595 (HCP-Aging) a mediana foi de 16,4 para 33,8 mm³ e as
medidas estáveis, de 12% para 92%. Nos 4 conjuntos com pose mediana entre 24° e 30° (ds000113, ds000224, ds001740 e
ds001771) a mediana mudou entre −7% e +19%. Em ds003465, ds003717, ds007862 e ds008826 menos da metade das medidas é
estável mesmo depois da correção; ali corrigir a pose não bastou. Nos exames de reteste a repetibilidade não mudou com a
correção: ICC de 0,54 sem ela e 0,50 com ela (erro-padrão da medida de 10,0 e 9,1 mm³). Essa conta usa os 67 exames de
reteste do mesmo estudo que têm as duas medidas (20 pessoas), sem nenhuma exclusão; por isso o valor difere do ICC "sem
limite de CV" da seção *Repetibilidade*, que mantém as outras exclusões.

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
| `desfiguracao_sob_a_fossa` | regra prevista e **desligada**: a medida não separou os exames ruins dos bons (ver abaixo) |
| `medida_instavel` | CV do volume total entre os 12 modelos acima de 0,25 |
| `pessoa_repetida`, `sexo_conflitante` | a mesma pessoa em mais de um conjunto (ver abaixo) |

**Concordância entre os modelos.** O CV é o desvio-padrão do volume total entre os 12 modelos dividido pela média. Na passada final ele acompanha a
leitura visual (788 exames com medida):

| Nota visual | Exames | CV mediano | CV ≤ 0,15 | CV ≤ 0,20 | CV ≤ 0,25 | CV ≤ 0,30 | CV ≤ 0,40 |
|---|---|---|---|---|---|---|---|
| `ok` | 443 | 0,11 | 346 (78%) | 403 (91%) | 424 (96%) | 433 (98%) | 439 (99%) |
| `parcial` | 321 | 0,23 | 69 (21%) | 130 (40%) | 176 (55%) | 202 (63%) | 257 (80%) |
| `falha` | 24 | 0,58 | 0 (0%) | 2 (8%) | 3 (12%) | 4 (17%) | 6 (25%) |

Com o limite de 0,25 ficam 96% dos exames com nota `ok`, 55% dos `parcial` e 3 dos 24 com nota `falha` (que saem
pela regra da leitura visual). A repetibilidade nos exames de reteste (mesma pessoa, mesmo estudo) aponta para a
mesma região:

| Limite de CV | ICC | Erro-padrão da medida (mm³) | CV intraindivíduo (%) | Pessoas | Exames |
|---|---|---|---|---|---|
| 0,10 | 0,00 | 3,9 | 7,7 | 4 | 10 |
| 0,15 | 0,81 | 3,8 | 8,8 | 9 | 26 |
| 0,20 | 0,74 | 5,0 | 11,6 | 16 | 43 |
| 0,25 | 0,72 | 5,6 | 13,5 | 16 | 52 |
| 0,30 | 0,60 | 7,2 | 17,8 | 17 | 56 |
| 0,40 | 0,45 | 9,1 | 23,5 | 19 | 66 |
| sem limite | 0,41 | 10,0 | 26,2 | 19 | 68 |

Sem limite o ICC é de 0,41; com 0,25, de 0,72. Com 0,20 o resultado é quase o mesmo (ICC de 0,74, nas mesmas 16 pessoas);
com 0,15 e 0,10 sobram 9 e 4 pessoas, poucas para estimar o ICC, e a amostra das normas cairia de 514 para 359 e 185
exames com tamanho da cabeça. O limite ficou em **0,25**, o valor provisório definido antes da passada final; não foi
ajustado depois de ver o modelo. O aplicativo aplica o mesmo limite.

**O custo dessa regra.** O CV é maior, por construção, quando o volume é pequeno: o mesmo desacordo em mm³ pesa mais
sobre uma média menor. Na passada final:

| Volume total (mm³) | Exames | CV mediano | CV ≤ 0,25 | Nota ok / parcial / falha |
|---|---|---|---|---|
| 0–10 | 60 | 0,55 | 2 (3%) | 0 / 43 / 17 |
| 10–20 | 102 | 0,29 | 44 (43%) | 15 / 84 / 3 |
| 20–30 | 149 | 0,18 | 115 (77%) | 69 / 79 / 1 |
| 30–40 | 203 | 0,13 | 182 (90%) | 134 / 67 / 2 |
| 40–50 | 146 | 0,10 | 139 (95%) | 117 / 28 / 1 |
| 50–60 | 73 | 0,10 | 69 (95%) | 60 / 13 / 0 |
| 60 ou mais | 55 | 0,08 | 52 (95%) | 48 / 7 / 0 |

Dos exames com menos de 10 mm³, 2 de 60 passam pelo limite; entre 10 e 20 mm³, 44 de 102. As normas descrevem, portanto, a
distribuição do volume **entre os exames que o método mede com estabilidade**, e os bulbos pequenos estão
sub-representados nelas. Entre os incluídos com tamanho da cabeça, o z médio vai de 0,45 (CV até 0,10) a −0,99 (CV entre
0,20 e 0,25). Na prática, um bulbo muito pequeno tende a sair do aplicativo como "medida instável, não comparável" e não
como um z muito baixo; esse aviso, por si só, não diz se o bulbo é pequeno ou se a imagem é ruim. Num estudo que compara
grupos, convém relatar a proporção de exames instáveis em cada grupo: se os bulbos mais atróficos de um grupo saem por
instabilidade, a comparação entre os que sobram subestima a diferença.

**Desfiguração sob a fossa olfatória.** Na calibração da pose, um exame do ds003717 (sub-07) mediu de 0 a 2 mm³ em todas as poses testadas. Em parte dos exames
desse conjunto o corte em bloco da desfiguração chega logo abaixo do giro reto e da fossa olfatória, e os conjuntos
ds002382 e ds004285, do mesmo laboratório (Washington University), foram tratados como suspeitos do mesmo problema. Para
tentar uma regra objetiva, cada exame da passada final recebeu a fração de voxels zerados numa caixa logo abaixo da
região dos bulbos (`loc_zero_abaixo_frac`, que não depende da segmentação):

| Fração zerada sob os bulbos | Exames | Volume mediano (mm³) | CV mediano | CV ≤ 0,25 (%) | Nota `falha` | Incluídos | z médio dos incluídos |
|---|---|---|---|---|---|---|---|
| até 0,02 | 239 | 34,3 | 0,12 | 87 | 6 | 205 | −0,18 (n = 196) |
| 0,02–0,05 | 137 | 34,8 | 0,13 | 87 | 2 | 118 | −0,11 (n = 108) |
| 0,05–0,10 | 114 | 34,6 | 0,14 | 76 | 2 | 80 | −0,12 (n = 70) |
| 0,10–0,20 | 133 | 35,3 | 0,16 | 68 | 2 | 84 | −0,15 (n = 64) |
| 0,20–0,30 | 96 | 35,3 | 0,16 | 69 | 3 | 61 | 0,06 (n = 52) |
| 0,30–0,50 | 65 | 27,1 | 0,26 | 48 | 7 | 28 | −0,33 (n = 23) |
| acima de 0,50 | 4 | 25,6 | 0,39 | 25 | 2 | 1 | 0,38 (n = 1) |

(O z médio é o do modelo com tamanho da cabeça, só nos incluídos que têm essa medida.)

A proporção de medidas estáveis cai com a fração zerada (87% até 0,02; 48% entre 0,30 e 0,50), mas a medida não separa os
exames ruins dos bons nem aponta os três conjuntos. A fração mediana é de 0,07 no ds002382, 0,16 no ds003717 e 0,11 no
ds004285, contra 0,22 no ds001771, que tem 90% de medidas estáveis e volume mediano de 45,8 mm³; e os exames de fração
alta que passam pelo limite de CV têm z parecido com o dos demais. Dos três conjuntos, só o ds003717 tem menos da metade
das medidas estáveis (47%; ds002382, 70%; ds004285, 85%). A regra ficou **desligada**. Os exames ruins saem pelo limite de CV e pela
leitura visual, e a tabela de sensibilidade mostra o modelo sem os três conjuntos.

**Leitura visual.** Toda figura da passada final (cortes coronais, sagitais e axial com e sem o contorno) foi lida por
um agente com critérios escritos (`LOTE.md`): local do contorno, cada lado (`ok`, `sub`, `super`, `ausente`,
`duvida`), qualidade da imagem e nota final (`ok`, `parcial`, `falha`). Volume pequeno não é motivo de falha: a nota
depende só do que a imagem mostra. É uma leitura por modelo de linguagem, não por radiologista; serve para achar
falhas grosseiras, e a análise de sensibilidade mostra o que muda quando só os exames com nota `ok` entram.

**Resultado.** A tabela tem 802 linhas, um exame por participante de cada conjunto (766 pessoas distintas, porque 34
aparecem em mais de um conjunto). 577 entraram nas normas (72%):

| Conjunto | Participantes | Incluídos | Medida instável | Leitura visual `falha` | Erro de localização | Inclinação não corrigida | Sem bulbo rotulado | Pessoa repetida | Sexo conflitante |
|---|---|---|---|---|---|---|---|---|---|
| ds000113 | 20 | 16 | 4 | · | · | · | · | · | · |
| ds000224 | 10 | 9 | 1 | · | · | · | · | · | · |
| ds001740 | 25 | 18 | 3 | 1 | · | · | · | 3 | · |
| ds001771 | 40 | 35 | 2 | 3 | · | · | · | · | · |
| ds002382 | 60 | 38 | 18 | · | · | · | · | 3 | 1 |
| ds003404 | 9 | 5 | 3 | 1 | · | · | · | · | · |
| ds003452 | 1 | 1 | · | · | · | · | · | · | · |
| ds003465 | 24 | 9 | 8 | · | 4 | 3 | · | · | · |
| ds003653 | 47 | 43 | 3 | 1 | · | · | · | · | · |
| ds003701 | 96 | 59 | 22 | 3 | 10 | · | 2 | · | · |
| ds003717 | 60 | 26 | 28 | 3 | · | 1 | 1 | 1 | · |
| ds003814 | 10 | 7 | 2 | 1 | · | · | · | · | · |
| ds004078 | 12 | 12 | · | · | · | · | · | · | · |
| ds004285 | 78 | 52 | 11 | 1 | · | · | · | 13 | 1 |
| ds004466 | 25 | 20 | 3 | · | · | 1 | 1 | · | · |
| ds005595 | 196 | 177 | 14 | 3 | · | 2 | · | · | · |
| ds007182 | 22 | 21 | 1 | · | · | · | · | · | · |
| ds007862 | 10 | 5 | 5 | · | · | · | · | · | · |
| ds008826 | 57 | 24 | 28 | 2 | · | 2 | 1 | · | · |
| **Total** | **802** | **577** | **156** | **19** | **14** | **9** | **5** | **20** | **2** |

Nenhum exame caiu nas regras `rotulo_na_borda` e `desfiguracao_no_bulbo`, e nenhum ficou sem processar. Os 14 erros de
localização estão em ds003701 (10) e ds003465 (4). A inclinação não pôde ser corrigida em 11 exames. 9 saíram por
esse motivo (4 por máscara da cavidade craniana instável, 3 por cavidade craniana cortada pelo campo de visão e 2 por ângulo medido fora do plausível); os outros 2 já tinham saído por uma regra
anterior (ds003701_085 por `sem_bulbo_rotulado` e ds008826_FivePly por `qc_visual_falha`).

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

`R/normas_bulbo.R` (lme4, mgcv, quantreg, nlme):

- **Modelo**: `volume ~ idade + sexo + VIC`, com intercepto aleatório por conjunto de dados. Termos de idade ao
  quadrado e idade × sexo só entram se baixarem o BIC em mais de 2 unidades (a margem foi acrescentada depois de ver
  os dados; ver *Forma*, abaixo); um GAM confere a forma da curva de idade.
- **Escore z**: usa os efeitos fixos e o desvio-padrão **total** (entre conjuntos + residual), porque um exame novo
  vem de um aparelho que não participou do ajuste.
- **Dois modelos por medida** (total, esquerdo, direito): com VIC e sem VIC.
- **Conferência bayesiana** do mesmo modelo, sem pacotes extras (`R/bayes_conferencia.R`).
- **Diagnósticos**: normalidade e heterocedasticidade do z, proporção abaixo do percentil 5, regressão quantílica
  como conferência não paramétrica, sensibilidade à escolha da amostra, validação deixando um conjunto de fora
  por vez (as normas servem para um aparelho que não participou do ajuste?), com a calibração por faixa de idade, e
  um modelo alternativo em que o desvio-padrão residual varia com a idade.

### Resultados

![Volume total por idade e sexo, com a reta do modelo e a faixa entre os percentis 5 e 95](normas/fig_volume_idade_sexo.png)

**Forma.** No volume total com tamanho da cabeça (n = 514), o BIC foi de 4114,0 para a reta, 4116,6 com idade ao quadrado e
4119,3 com idade × sexo; ficou a reta. O GAM dá uma curva com 2,2 graus de liberdade efetivos e AIC praticamente igual
ao da reta (4091,4 × 4092,8). No modelo sem tamanho da cabeça (n = 577) os valores foram 4658,0, 4662,8 e 4657,3: o termo
idade × sexo baixa o BIC em 0,7 unidade. Um termo extra só entra se baixar o BIC em mais de 2 unidades, e esse ficou de
fora. **Essa margem foi acrescentada depois de ver esse resultado**: a regra escrita antes dos dados era "qualquer
melhora do BIC", e por ela o modelo sem tamanho da cabeça teria o termo (queda 0,11 mm³ por ano mais rápida nos
homens; erro-padrão 0,05), com forma diferente da do modelo principal. Pesou contra: a diferença de BIC é mínima, o BIC
do próprio modelo misto prefere a reta (4640,4 × 4642,2) e, com o tamanho da cabeça no modelo, o termo some. O esperado
muda em até cerca de 3 mm³, entre 20 e 80 anos, conforme a escolha.

**Efeitos** (volume total, modelo `com_vic`; IC 95%):

| Termo | Estimativa | IC 95% |
|---|---|---|
| Intercepto (mulher, 50 anos, VIC de 1403 mL) | 39,5 mm³ | 36,1 a 42,8 |
| Idade | −0,120 mm³ por ano | −0,189 a −0,050 |
| Sexo masculino | 0,2 mm³ | −2,2 a 2,7 |
| Volume intracraniano | 2,65 mm³ por 100 mL | 1,80 a 3,49 |

Por desvio-padrão do preditor, a idade vale −2,55 mm³ e o tamanho da cabeça, 3,70 mm³. No modelo sem tamanho da cabeça
(n = 577) os homens medem 3,9 mm³ a mais (IC 95% 1,7 a 6,1); com a cabeça no modelo a diferença é de 0,2 mm³.
O desvio-padrão entre conjuntos (5,7 mm³) responde por 18% da variância total. O efeito da idade é transversal: vem da
comparação entre pessoas (e conjuntos) de idades diferentes, e não de um declínio medido na mesma pessoa.

**Ajuste.** Na própria amostra o z tem média −0,13 e desvio-padrão 0,96; 4,9% dos exames ficam abaixo do percentil 5 e
4,3% acima do 95. A média não é zero porque o intercepto do modelo misto é o de um conjunto típico, e os três conjuntos com
mais exames (ds005595, ds004285 e ds003653) medem um pouco abaixo dele. O zero da norma tem incerteza própria: o IC 95% do intercepto
(36,1 a 42,8 mm³) equivale a ±0,25 desvio-padrão. A distribuição tem cauda à direita (assimetria 0,47; Shapiro-Wilk
p < 0,001) e é curta à esquerda: 1,8% dos exames ficam abaixo de z = −1,96 e 0,4% abaixo de −2,33 (esperados 2,5% e 1%),
porque o volume não pode ser negativo e porque os bulbos menores saem como medida instável. O menor z da amostra é −2,49.

**Validação deixando um conjunto de fora.** O modelo é reajustado sem um conjunto e aplicado a ele, como se fosse um
aparelho novo (conjuntos com pelo menos 8 exames com tamanho da cabeça):

| Conjunto retirado | n | z médio | DP do z | Abaixo do P5 (%) |
|---|---|---|---|---|
| ds000113 | 16 | 0,15 | 0,80 | 0,0 |
| ds000224 | 9 | −0,12 | 0,65 | 0,0 |
| ds001740 | 18 | 0,31 | 1,02 | 0,0 |
| ds001771 | 35 | 0,32 | 1,09 | 2,9 |
| ds002382 | 38 | −0,38 | 0,80 | 0,0 |
| ds003653 | 43 | −0,31 | 0,92 | 7,0 |
| ds003701 | 11 | −0,14 | 0,97 | 9,1 |
| ds003717 | 26 | −0,40 | 0,90 | 15,4 |
| ds004078 | 12 | 1,41 | 1,25 | 0,0 |
| ds004285 | 52 | −0,24 | 0,99 | 11,5 |
| ds004466 | 20 | 0,15 | 0,73 | 0,0 |
| ds005595 | 172 | −0,24 | 0,84 | 2,9 |
| ds007182 | 21 | 0,45 | 1,27 | 9,5 |
| ds008826 | 22 | −1,02 | 0,71 | 22,7 |

![Escore z por conjunto de dados](normas/fig_z_por_conjunto.png)

O z médio do conjunto retirado vai de −1,02 (ds008826) a 1,41 (ds004078); a média ponderada do valor absoluto é 0,33.
O desvio típico é de 0,3 a 0,4 desvio-padrão (o desvio-padrão entre conjuntos equivale a 0,42 do total); os dois extremos são
conjuntos pequenos (22 e 12 exames). Esse desvio de local não aparece no z de um exame isolado e não diminui com o número de
participantes: num estudo feito num só aparelho, o z médio do grupo carrega o desvio daquele aparelho. Por isso não se
deve testar "z médio diferente de zero" sem controles locais. Juntando os exames de todos os conjuntos retirados:

| Faixa de idade | n | Abaixo do P5 (%) | Abaixo do P10 (%) | Acima do P95 (%) |
|---|---|---|---|---|
| todas | 495 | 5,5 | 12,1 | 4,8 |
| 18–30 | 214 | 7,0 | 11,7 | 8,4 |
| 31–45 | 79 | 6,3 | 13,9 | 3,8 |
| 46–60 | 63 | 6,3 | 17,5 | 1,6 |
| 61 ou mais | 139 | 2,2 | 9,4 | 1,4 |

Somando todos os conjuntos, a proporção fica perto da esperada (5,5% abaixo do P5 e 4,8% acima do P95, para 5%), em parte
por construção: o desvio-padrão total já inclui a variação entre conjuntos, e 35% desses exames são do ds005595. Por
conjunto, a proporção abaixo do P5 vai de 0 a 22,7% (tabela acima). Por idade também não é uniforme: acima dos 60 anos só
2,2% dos exames ficam abaixo do P5 e 1,4% acima do P95, e entre 18 e 30 anos ficam 7,0% e 8,4%.

**A dispersão diminui com a idade.** O valor absoluto do z cai com a idade (−0,0033 por ano; p = 0,008). Num modelo
alternativo em que o desvio-padrão residual varia com a idade (`nlme`, DP ∝ exp(δ·(idade − 50))), δ = −0,0052 por ano
(IC 95% −0,0080 a −0,0023; razão de verossimilhança p < 0,001): o desvio-padrão total seria de 14,7 mm³ aos 20 anos, 12,9 aos
50 e 11,4 aos 80, contra 13,5 em todas as idades no modelo das normas. A regressão quantílica mostra a mesma coisa de outro
jeito: o percentil 5 quase não cai com a idade (−0,031 mm³ por ano; erro-padrão 0,048), a mediana cai 0,169 (0,030) e o
percentil 95 cai 0,294 (0,067). O que diminui com a idade é sobretudo a parte de cima da distribuição. Com indicadoras
de conjunto no modelo o padrão se mantém, com cerca de metade do tamanho (0,005, −0,075 e −0,144).

Percentil 5 de uma mulher com cabeça de tamanho médio para o sexo, nos dois modelos:

| Idade | Modelo das normas (DP constante) | Modelo alternativo (DP variando com a idade) |
|---|---|---|
| 20 anos | 19,7 mm³ | 17,6 mm³ |
| 50 anos | 16,1 mm³ | 16,9 mm³ |
| 80 anos | 12,6 mm³ | 15,7 mm³ |

As normas ficaram com o modelo de desvio-padrão constante, que era o previsto antes de ver os dados, e o alternativo fica
como diagnóstico: na validação com um conjunto de fora ele também erra, para o outro lado (8,6% abaixo do P5 acima dos 60
anos e 9,5% entre 46 e 60). A consequência prática é que, **em idosos, o percentil 5 das normas é provavelmente baixo
demais**: um volume pequeno para a idade recebe um z menos negativo do que deveria. A evidência é limitada: são
3 de 139 exames abaixo do P5 acima dos 60 anos, e há uma explicação concorrente. A regra de CV tira mais exames de idosos fora
do HCP-Aging (29% dos participantes com mais de 60 anos saem como medida instável, contra 6% no HCP-Aging), o que pode
estar cortando a parte de baixo da distribuição nessa idade. Acima dos 60 anos convém olhar também a tabela de valores
observados por faixa de idade.

**Sensibilidade à escolha da amostra** (volume total, modelo `com_vic`; `normas/sensibilidade.csv`):

| Amostra | n | Média bruta (mm³) | b0 | Idade (mm³/ano; erro-padrão) | Sexo M | VIC (por 100 mL) | DP residual | DP entre conjuntos | DP total |
|---|---|---|---|---|---|---|---|---|---|
| **amostra das normas** | 514 | 38,6 | 39,5 | −0,120 (0,035) | 0,2 | 2,65 | 12,2 | 5,7 | 13,5 |
| só leitura visual `ok` | 361 | 42,1 | 41,4 | −0,148 (0,039) | 0,8 | 2,45 | 11,5 | 4,8 | 12,5 |
| CV até 0,20 | 456 | 40,1 | 40,2 | −0,146 (0,036) | 1,2 | 2,47 | 11,7 | 5,0 | 12,7 |
| CV até 0,15 | 359 | 42,2 | 42,1 | −0,148 (0,039) | 1,2 | 2,43 | 11,3 | 4,6 | 12,3 |
| CV até 0,10 | 185 | 46,8 | 46,5 | −0,144 (0,054) | 2,0 | 2,24 | 11,5 | 4,0 | 12,1 |
| sem ds005595 (HCP-Aging) | 342 | 40,5 | 39,4 | −0,135 (0,048) | 0,3 | 3,10 | 12,6 | 5,7 | 13,8 |
| sem ds002382, ds003717 e ds004285 | 398 | 39,3 | 39,7 | −0,162 (0,047) | 0,6 | 2,84 | 12,3 | 5,6 | 13,5 |
| idade até 60 anos | 369 | 40,6 | 35,4 | −0,293 (0,092) | 1,2 | 2,51 | 12,9 | 5,2 | 13,9 |
| idade acima de 60 anos | 145 | 33,5 | 37,5 | −0,183 (0,119) | −1,3 | 2,49 | 10,5 | 2,6 | 10,8 |
| sem o limite de CV | 651 | 34,5 | 35,7 | −0,068 (0,037) | 0,6 | 1,68 | 14,0 | 8,1 | 16,2 |

Mantido o limite de CV, o efeito da idade fica entre −0,16 e −0,12 mm³ por ano nas amostras que cobrem toda a faixa de
idade, e o do tamanho da cabeça, entre 2,2 e 3,1 mm³ por 100 mL. Critérios mais exigentes (só nota `ok`, CV menor) sobem a média e
o intercepto, pelo motivo já descrito: tiram mais bulbos pequenos. Sem o limite de CV a média cai para 34,5 mm³ e os efeitos
enfraquecem (idade −0,068 mm³ por ano; tamanho da cabeça 1,68).

As duas metades da faixa de idade dão inclinações maiores (−0,29 até 60 anos; −0,18 acima) do que a amostra inteira, mas com
erros-padrão de 0,09 e 0,12, e as duas são compatíveis com a da amostra inteira: os dados não distinguem uma reta de uma
curva. Com o conjunto como efeito fixo, isto é, só com comparações dentro de cada conjunto, a inclinação é de −0,093 mm³ por
ano (erro-padrão 0,037). Parte do efeito da idade estimado pelo modelo vem, portanto, de diferenças entre conjuntos: idade
e conjunto se confundem nesta amostra.

### Conferência bayesiana

`R/bayes_conferencia.R` ajusta o mesmo modelo por amostrador de Gibbs (prioris pouco informativas; saídas em
`normas/bayes/`). Os coeficientes saem praticamente iguais aos do modelo das normas (idade −0,119 × −0,120 mm³ por
ano; tamanho da cabeça 2,66 × 2,65 por 100 mL). O desvio-padrão entre conjuntos fica um pouco maior (6,0 mm³; IC 95%
3,8 a 9,1, contra 5,7 no ajuste por REML), e o desvio-padrão total, 13,7 contra 13,5 mm³. O percentil 5 para um
aparelho novo, que na conta bayesiana inclui a incerteza dos parâmetros, fica em média 0,6 mm³ (até 1,2) mais baixo que o das
normas. A incerteza do valor esperado (desvio-padrão posterior de 1,7 a 2,4 mm³) é pequena perto da variação entre
pessoas (13,5 mm³): **com 514 exames, a abordagem bayesiana não reduz a dispersão das normas**, porque essa dispersão
é a diferença real entre pessoas somada ao erro de medida e à diferença entre aparelhos, e não incerteza de estimação.

Onde ela ajuda é na **calibração local**. Com alguns controles saudáveis no aparelho do estudo, o desvio daquele
aparelho pode ser estimado com encolhimento em direção a zero (média posterior do intercepto do conjunto) e descontado
do z. Na validação deixando um conjunto de fora (12 conjuntos com 12 exames ou mais; 20 sorteios de controles por
conjunto), o desvio médio do z em relação a zero caiu de 0,44 sem controles para 0,30 com 3, 0,24 com 5 e 0,17 com 10
controles (`normas/bayes/bayes_calibracao_local.csv`). Essa calibração não está no aplicativo.

## Repetibilidade

Dois tipos de repetição (`normas/repetibilidade.csv`, `normas/reteste_exames.csv`): **mesmo estudo**, com exames repetidos da
mesma pessoa dentro de um conjunto (ds000224 e ds003814), e **entre estudos**, com a mesma pessoa em conjuntos diferentes do
mesmo laboratório (outra sessão, às vezes outro aparelho e anos de intervalo). Valores com o limite de CV das normas:

| Tipo | Medida | ICC (IC 95%) | Erro-padrão da medida | Diferença mínima detectável (95%) | CV intraindivíduo (%) | Pessoas | Exames |
|---|---|---|---|---|---|---|---|
| mesmo estudo | volume total | 0,72 (0,48–0,87) | 5,6 mm³ | 15,4 mm³ | 13,5 | 16 | 52 |
| mesmo estudo | esquerdo | 0,80 (0,62–0,92) | 2,8 mm³ | 7,8 mm³ | 13,4 | 16 | 52 |
| mesmo estudo | direito | 0,54 (0,26–0,78) | 3,9 mm³ | 10,7 mm³ | 18,9 | 16 | 52 |
| mesmo estudo | volume intracraniano | 1,000 (0,999–1,000) | 3,2 mL | 8,7 mL | 0,2 | 16 | 51 |
| entre estudos | volume total | 0,54 (0,15–0,79) | 8,4 mm³ | 23,3 mm³ | 21,4 | 19 | 39 |
| entre estudos | esquerdo | 0,63 (0,28–0,84) | 4,0 mm³ | 11,0 mm³ | 20,0 | 19 | 39 |
| entre estudos | direito | 0,40 (0,00–0,71) | 6,0 mm³ | 16,7 mm³ | 31,3 | 19 | 39 |
| entre estudos | volume intracraniano | 0,990 (0,975–0,996) | 16,4 mL | 45,4 mL | 1,2 | 19 | 39 |

O intervalo do ICC é aproximado (razão F da análise de variância de um fator).

No mesmo estudo, o volume total tem ICC de 0,72 (IC 95% 0,48 a 0,87) e erro-padrão da medida de 5,6 mm³: duas medidas da
mesma pessoa precisam diferir em mais de 15 mm³ para que a diferença se distinga do erro de medida. Isso é mais que o
desvio-padrão entre pessoas nessa amostra de reteste (8,8 mm³) e mais que o desvio-padrão total das normas (13,5 mm³); o
método, do jeito que está, serve mais para comparar grupos do que para acompanhar uma pessoa. Em unidades de z, o
erro-padrão da medida é de 0,41 no mesmo estudo e de 0,62 entre estudos: o z de um exame isolado tem cerca de ±0,8 de
erro de medida (95%).

Esse ICC é provavelmente otimista. Os dois conjuntos de reteste não repetem o exame do mesmo jeito: no ds003814 a pose
quase não muda entre os exames da mesma pessoa (diferença mediana de 0,8°), o que sugere repetições sem reposicionar a
cabeça, e o ICC é de 0,86 (8 pessoas); no ds000224 (diferença mediana de 2,1°) é de 0,61, com erro-padrão da medida de
6,5 mm³ (8 pessoas). Além disso, 18 dos 72 exames de reteste ficam fora da conta (14 por medida instável), e 9 das
20 pessoas têm ao menos um exame instável. Sem o limite de CV o ICC é de 0,41 (19 pessoas). Entre estudos, 0,54 (IC 95%
0,15 a 0,79).

O lado direito tende a repetir pior que o esquerdo (0,54 × 0,80), mas os intervalos se sobrepõem e, sem o limite de CV, a
diferença quase some (0,39 × 0,47). O volume intracraniano repete quase sem erro.

## Comparação com a literatura

Segundo o PubMed:

- **Estrada et al., NeuroImage 2021;242:118464** ([doi:10.1016/j.neuroimage.2021.118464](https://doi.org/10.1016/j.neuroimage.2021.118464)): o método
  original. No Rhineland Study, onde as redes foram treinadas, o Dice contra a segmentação manual foi de 0,852 (203
  participantes). Em 30 exames do HCP, que as redes não tinham visto, caiu para 0,738 na resolução nativa de 0,7 mm e
  0,782 em 0,8 mm, com similaridade de volume de 0,790 e 0,858. O resumo relata o efeito da idade sobre o volume
  (β = −0,232; p < 0,01), sem dar a unidade.
- **Zeng et al., Int Forum Allergy Rhinol 2026;16(8):809–819** ([doi:10.1002/alr.70130](https://doi.org/10.1002/alr.70130)): 5605 participantes do
  Rhineland Study, de 30 a 95 anos, com o mesmo método. No texto completo, o volume total é de 52,3 ± 15,0 mm³
  (esquerdo 25,7 ± 7,9; direito 26,6 ± 8,2).
- **Buschhüter et al., NeuroImage 2008;42(2):498–502** ([doi:10.1016/j.neuroimage.2008.05.004](https://doi.org/10.1016/j.neuroimage.2008.05.004)): planimetria
  manual em 125 pessoas de 19 a 79 anos; o volume diminui com a idade e os autores propõem valores normativos por
  idade. São volumes manuais, em outra sequência, e não estão na mesma escala da segmentação automática.

Nesta amostra o volume total é de 39,0 ± 14,2 mm³, **25% menor que o do Rhineland Study**. O desvio-padrão é parecido em
mm³, de modo que a dispersão relativa é maior aqui (coeficiente de variação de 36% × 29%). A comparação não é ajustada
por idade, e a amostra daqui é mais jovem (262 dos 577 têm menos de 30 anos; a coorte começa aos 30): só entre os de 30
anos ou mais, a média daqui é de 35,8 mm³, 32% menor. Sem o limite de CV a diferença também aumenta (entre os exames
com tamanho da cabeça, a média cai de 38,6 para 34,5 mm³). A direção do efeito da idade é a mesma (volume menor nos
mais velhos). A diferença de nível não foi explicada aqui. O que se sabe: todos os
exames desta amostra são de fora do domínio de treino das redes (outros aparelhos, outras sequências e, na maioria dos
conjuntos, imagem desfigurada), situação em que os próprios autores mediram concordância menor; a diferença não é uniforme
(ds004078 mede 61,8 mm³; ds007182 mede 50,6 mm³); e a exclusão das medidas instáveis age no sentido contrário, porque
tira bulbos pequenos. A consequência é que **os valores do Rhineland Study não servem de referência para volumes medidos
por este aplicativo, e estas normas não servem para volumes medidos pelo código original** sem a correção de inclinação.

## Limitações

- **Não há segmentação manual nestes conjuntos.** O que se mede aqui é plausibilidade e repetibilidade, não acurácia. A
  leitura visual foi feita por modelo de linguagem, com critérios escritos, e não por radiologista.
- **Nível mais baixo que o da coorte de treino** (39,0 × 52,3 mm³), sem explicação fechada (ver *Comparação com a
  literatura*). As normas valem para este aplicativo e para imagens deste tipo.
- **Normas condicionadas à medida estável.** 156 de 802 participantes saíram porque os modelos não concordaram, e são
  sobretudo os de bulbo pequeno. Os percentis baixos destas normas não descrevem a população inteira.
- **Piso do z.** Um volume igual a zero daria z entre −3,1 (20 anos) e −2,6 (80 anos), e o menor z da amostra é −2,49. As normas
  não graduam bulbos muito pequenos, que além disso tendem a sair como medida instável. Num estudo de grupos, a
  proporção de exames instáveis em cada grupo precisa ser relatada.
- **Diferença entre conjuntos.** O desvio-padrão entre conjuntos é de 5,7 mm³, e um conjunto deixado de fora mede em média
  de −1,0 a +1,4 desvio-padrão em relação ao esperado (tipicamente 0,3 a 0,4). Esse desvio não diminui com o número de
  participantes. Para um estudo novo, o mais seguro é ter controles próprios, no mesmo aparelho, e usar estas normas
  como apoio.
- **Idade e conjunto se confundem.** 89 dos 149 incluídos com 60 anos ou mais vêm do HCP-Aging; os jovens, de muitos
  conjuntos pequenos. Só com comparações dentro de cada conjunto, a inclinação da idade é menor (−0,093 mm³ por ano), e
  os dados não distinguem uma reta de uma curva. O efeito da idade é transversal, não um declínio medido. A dispersão
  diminui com a idade, e em idosos o percentil 5 das normas é provavelmente baixo demais.
- **Repetibilidade moderada** (ICC de 0,72, IC 95% 0,48 a 0,87; diferença mínima detectável de 15 mm³), estimada em 16
  pessoas de dois conjuntos e provavelmente otimista (ver *Repetibilidade*).
- **Amostra de conveniência.** São voluntários de estudos de pesquisa, "saudáveis" pelo critério de cada estudo. Nenhum
  conjunto traz teste de olfato, e a amostra pode incluir pessoas com hiposmia, mais comum em idosos.
- **Desfiguração.** Em 17 dos 19 conjuntos quase todos os exames têm blocos de imagem zerados dentro do recorte em torno
  dos bulbos, em geral pela desfiguração (as exceções são ds005595 e ds007182). Em parte dos exames o corte chega à fossa olfatória, e a
  regra objetiva tentada para isso não funcionou.
- **A correção de inclinação é só da arfagem.** A inclinação lateral e a rotação da cabeça não são corrigidas, e a
  leitura visual apontou exames com inclinação lateral visível. A dependência entre pose e volume diminuiu, mas não
  sumiu: os exames adquiridos entre 28° e 32° ainda medem cerca de 8 mm³ a mais, sem causa identificada.
- **Esquerdo e direito.** Em alguns exames a leitura visual apontou os dois bulbos com o mesmo rótulo ou o contorno de
  um lado cruzando a linha média. O volume total não muda com isso; os volumes por lado, sim. As normas por lado são
  menos confiáveis que as do total.
- **Falhas de localização** concentradas em dois conjuntos (10 exames no ds003701 e 4 exames no ds003465).
- **Tamanho da cabeça.** 63 dos 577 incluídos não têm medida válida da cabeça (48 deles no ds003701) e só entram no modelo
  sem tamanho da cabeça. A medida foi validada contra o FreeSurfer em um conjunto só.
- **Dados dos participantes.** No ds000113 a idade vem em faixas de 5 anos. Uma pessoa que aparece em dois conjuntos com
  sexo declarado diferente foi retirada (dois exames). Idade e sexo são os publicados por cada conjunto, salvo as três
  correções de `correcoes.csv`.
- **Protocolo.** Em três conjuntos o voxel não é exatamente isotrópico (80 dos 577 incluídos; ver *Triagem*), e os aparelhos e
  as sequências variam entre os conjuntos.
- **Comparação com o código original.** A fidelidade do porte para o navegador está documentada no README principal
  (lógica idêntica à do código Python original em testes com modelos-substitutos; redes exportadas com diferença de até
  2×10⁻⁵ nos logits). A comparação de ponta a ponta com o programa dos autores em PyTorch, com os pesos reais e num exame
  desta amostra, não foi feita.
- **Versão.** As normas valem para a versão 2 da correção de inclinação e para os 12 modelos. Mudar qualquer um dos dois
  exige refazer a passada final e o modelo.
- **ds005595.** As imagens são do HCP-Aging (ver *Licenças e citação*). Sem esse conjunto sobram 342 exames com tamanho
  da cabeça, e os coeficientes mudam pouco (idade −0,135 mm³ por ano; tabela de sensibilidade).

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

A conferência bayesiana: `Rscript normativos/R/bayes_conferencia.R normativos/dados/bulbo_normativo.csv
normativos/normas/normas_bulbo.json normativos/normas/bayes` (cerca de 1 minuto).

Pacotes R: `lme4`, `mgcv`, `quantreg`, `nlme`, `ggplot2`, `jsonlite`. Cada exame leva de 4 a 8 minutos em 4 CPUs.

## Arquivos

| Caminho | Conteúdo |
|---|---|
| `normas/normas_bulbo.json` | coeficientes e critérios usados pelo aplicativo |
| `normas/relatorio.txt` | saída completa do modelo |
| `normas/*.csv`, `normas/fig_*.png` | tabelas e figuras |
| `dados/bulbo_normativo.csv` | um exame por participante de cada conjunto, com a decisão de inclusão e o motivo |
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
