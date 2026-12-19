# BulboOlf — volumetria do bulbo olfatório por RM (PWA)

Aplicativo web progressivo (PWA) que roda **no navegador, sem enviar imagens a servidores**:

1. **Segmentação automática** do bulbo olfatório (BO) esquerdo e direito — porte fiel para JavaScript/ONNX do pipeline de
   Estrada S, Lu R, Diers K, et al. *Automated olfactory bulb segmentation on high resolutional T2-weighted MRI.*
   NeuroImage 2021;242:118464. doi:10.1016/j.neuroimage.2021.118464 — código e pesos originais:
   https://github.com/Deep-MI/olf-bulb-segmentation (Apache-2.0).
2. **Revisão / planimetria manual** (pincel com rótulos 1 = esquerdo, 2 = direito, borracha, preenchimento, desfazer).
3. **Profundidade do sulco olfatório** no plano tangente posterior aos globos oculares (3 cliques por lado).
4. Tabela de sujeitos (grupo AF/Controle, idade, sexo, escore olfativo, QC, notas) com exportação **CSV**,
   sessão em **JSON** e segmentações em **NIfTI**. Script R incluído (`R/analise_bulbo_olfatorio.R`).
5. **Comparação com dados normativos**: volume esperado, escore z e percentil por **idade, sexo e tamanho da cabeça**
   (volume intracraniano medido no próprio T2), a partir de exames públicos de 577 adultos saudáveis de 18 a 89 anos
   (19 conjuntos do OpenNeuro) processados por este mesmo aplicativo. O exame só é comparado se foi medido como a
   amostra normativa (12 modelos, correção de inclinação, CV entre os modelos até 0,25) — ver
   [`normativos/README.md`](normativos/README.md), que traz também as limitações.

## Entrada exigida pelo método automático

- **T2 3D isotrópico de 0,7–0,8 mm, cérebro inteiro (cabeça inteira)**, em NIfTI-1 (`.nii` ou `.nii.gz`) **ou DICOM**.
- **DICOM:** *Adicionar DICOM* (ou arraste a pasta do exame). O app lê os cabeçalhos, agrupa as séries por estudo e
  abre a **escolha da série T2 3D** (sugestão automática ★: aquisição 3D, nome T2/SPACE/CUBE/VISTA/DRIVE/CISS, voxel
  isotrópico ≤ 0,9 mm; séries com fatias faltando ou vários volumes ficam bloqueadas). A série escolhida é então
  **convertida para NIfTI no navegador** — fatias ordenadas pela posição, affine a partir de
  ImagePositionPatient/ImageOrientationPatient/PixelSpacing, RescaleSlope/Intercept em `scl_slope/scl_inter`, como o
  `dcm2niix` — e entra na fila como qualquer NIfTI. Uma pasta com vários exames gera um sujeito por estudo (ID sugerido
  pelo nome da pasta). Opcionalmente o NIfTI convertido é baixado. Suporta DICOM clássico e multiframe (Enhanced MR),
  sem compressão, deflate, RLE e JPEG sem perdas; para JPEG 2000 / JPEG-LS use `dcm2niix -z y` e adicione o NIfTI.
- Imagens com outra resolução são reamostradas para 0,8 mm (como no original), mas o método **não foi validado**
  fora de 0,7–0,8 mm. Para T2 coronal 2D (fatias de 1–2 mm) use a planimetria manual.
- Não use imagens desfiguradas (*defaced*) ou com extração de crânio: podem cortar o BO.

## Como rodar

O PWA precisa ser servido por HTTP (não abre por `file://`).

- **GitHub Pages:** suba o conteúdo desta pasta num repositório e ative Pages (branch `main`, pasta raiz).
  O *service worker* (`sw.js`) ativa o isolamento de origem, necessário para o WASM com várias threads.
- **Local:** `python3 -m http.server 8000` nesta pasta e abra `http://localhost:8000`.
- Use Chrome ou Edge atualizados. Com WebGPU disponível (Mac com Apple Silicon, GPUs recentes) a inferência usa a GPU;
  sem WebGPU, usa a CPU (WASM). Rode o **Autoteste** uma vez em cada computador.
- **Baixar modelos (offline)** guarda as 15 redes (55 MB) e o runtime (29 MB) no cache do navegador.

## Fluxo sugerido (AF × controles)

1. Adicione os NIfTI ou as pastas DICOM (o ID é tirado do nome do arquivo/pasta; grupo é sugerido se o nome tiver
   `AF`/`ctrl`). No DICOM, escolha a série T2 3D de cada estudo → *Converter para NIfTI e adicionar*.
2. Escolha **12 modelos** (padrão do artigo) e **localização automática** → *Processar pendentes*.
3. Para cada sujeito: confira a segmentação na *grade do pipeline (0,8 mm)*; corrija com *Editar / planimetria* e
   clique *Registrar volumes*; meça o sulco; marque QC (`ok`, `revisar`, `excluir`).
4. *Exportar CSV* → `Rscript R/analise_bulbo_olfatorio.R bulbo_olfatorio_AAAA-MM-DD.csv`.
5. Recomendado: planimetria manual cega de um subconjunto por 2 avaliadores para relatar concordância local.

## Inclinação da cabeça (etapa que o código original não tem)

O volume medido pelas redes depende da inclinação da cabeça na imagem: o mesmo exame, girado 20° com a frente para
baixo, cai de 60 para 6 mm³. O código original só realinha a imagem quando precisa mudar a resolução, de modo que um
exame de 0,8 mm entra na rede na grade em que foi adquirido. O aplicativo mede a inclinação (eixo maior da cavidade
craniana no plano sagital) e reamostra todo exame, uma única vez, para a mesma posição de referência (26°) antes de
segmentar. Os dados normativos foram gerados assim. A opção *Inclinação da cabeça → Não corrigir* devolve o
comportamento do código original, mas o resultado deixa de ser comparável com as normas. Os experimentos que
levaram a essa etapa estão em [`normativos/README.md`](normativos/README.md#inclinação-da-cabeça).

## Saídas (iguais às do pipeline original)

`OB_E/D/total_vol_mm3` (volume = nº de voxels × volume do voxel da grade do pipeline), `nvox`, intensidade média
normalizada, **entropia** e **CV entre os modelos do ensemble** (incerteza), distância localização–segmentação e
alertas (`OB esquerdo/direito não encontrado`, `Nenhum OB aparente`). Os autores do método recomendam inspeção visual
quando o volume total < 20 mm³. O CSV traz ainda a inclinação medida e se foi corrigida, o volume intracraniano e a
comparação com as normas (esperado, z, percentil).

## Fidelidade ao original — o que foi verificado

As verificações abaixo valem para o pipeline **sem** a correção de inclinação (opção *Não corrigir*), que é o porte
exato do código original. Com a correção (padrão), a única diferença é a reamostragem da imagem para a posição de
referência antes das redes; todo o resto é o mesmo código.

- As 15 redes PyTorch foram exportadas para ONNX trocando MaxPool/MaxUnpool por operações equivalentes (argmax por
  janela 2×2, primeira ocorrência) e a autoatenção por blocos (mesmo resultado, menos memória).
  Diferença PyTorch × ONNX ≤ 2×10⁻⁵ em logits para entradas sem empates.
- Toda a lógica (reorientação LAS, normalização robusta de intensidade, reamostragem linear, localização por 3
  planos, recorte 96³, ensemble, componentes conexos E/D, estatísticas) foi comparada com o **código Python original**
  usando modelos-substitutos: segmentação idêntica voxel a voxel (0 voxels discordantes) e estatísticas idênticas, em
  imagem 0,88 mm RAS (reamostrada) e 0,8 mm LIA int16 (sem reamostragem).
- Conversão DICOM → NIfTI (`js/dicom.js`) × verdade sintética e × `dcm2niix`: dados idênticos voxel a voxel e affine
  com erro ≤ 3×10⁻⁷ mm em 10 codificações (VR implícita/explícita, big endian, deflate, RLE, JPEG sem perdas SV1 e
  processo 14, inteiros com sinal + RescaleSlope, multiframe), em orientação oblíqua — ver `ferramentas_validacao/dicom/`.
- ONNX Runtime Web (navegador) × ONNX Runtime Python em fatias reais: probabilidades com diferença ≤ 2×10⁻⁷.
  Diferenças de logit aparecem só em pixels de fundo (zero), onde empates no max-pooling são desfeitos de forma
  diferente por cada motor — o mesmo ocorre entre CPU e GPU no PyTorch.

## Licenças

Pipeline e pesos: Apache-2.0 (DZNE / Deep-MI) — ver `NOTICE.md`. ONNX Runtime Web: MIT. NiiVue: BSD-2-Clause.
Ferramenta de pesquisa; não usar para diagnóstico.
