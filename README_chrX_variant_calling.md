# Guia de Chamada de Variantes no Cromossomo X

> Este guia é um complemento ao pipeline geral de chamada de variantes do laboratório, com foco nas particularidades e boas práticas específicas para o cromossomo X (e Y). Para o pipeline completo, consulte o README principal deste repositório.

---

## Sumário

- [Por que o cromossomo X é diferente?](#por-que-o-cromossomo-x-é-diferente)
- [Regiões especiais do cromossomo X](#regiões-especiais-do-cromossomo-x)
- [Problemas comuns na chamada de variantes no chrX](#problemas-comuns-na-chamada-de-variantes-no-chrx)
- [Boas práticas recomendadas](#boas-práticas-recomendadas)
  - [1. Escolha do genoma de referência](#1-escolha-do-genoma-de-referência)
  - [2. Ploidia na chamada de variantes](#2-ploidia-na-chamada-de-variantes)
  - [3. Filtragem de variantes](#3-filtragem-de-variantes)
  - [4. O que NÃO fazer: mascaramento da XTR no Y](#4-o-que-não-fazer-mascaramento-da-xtr-no-y)
- [Relevância clínica](#relevância-clínica)
- [Ferramentas úteis](#ferramentas-úteis)
- [Referências](#referências)

---

## Por que o cromossomo X é diferente?

O cromossomo X viola premissas fundamentais que sustentam os pipelines padrão de chamada de variantes, que foram desenvolvidos pensando nos autossomos.

Os cromossomos X e Y compartilham uma origem evolutiva comum — eram um par de autossomos homólogos que, há cerca de 180–120 milhões de anos, passaram por supressão de recombinação e diferenciação progressiva. Apesar disso, ainda compartilham regiões de alta similaridade de sequência, o que cria desafios técnicos importantes no alinhamento e na chamada de variantes.

Além disso, a **ploidia do cromossomo X varia com o complemento sexual** do indivíduo:

| Complemento | Autossomos | Chr X | Chr Y |
|:-----------:|:----------:|:-----:|:-----:|
| XX          | diplóide   | diplóide | — |
| XY          | diplóide   | haplóide (non-PAR) | haplóide (non-PAR) |

Tratar o cromossomo X como um autossomo em amostras XY leva a erros sistemáticos tanto na chamada quanto na filtragem de variantes.

---

## Regiões especiais do cromossomo X

Entender a estrutura do cromossomo X é essencial para qualquer análise:

### Regiões Pseudoautossômicas (PARs)
As PARs são regiões nas extremidades dos cromossomos X e Y que ainda recombínam entre si a cada meiose, comportando-se como autossomos. Existem duas regiões:
- **PAR1**: extremidade do braço curto (Xp/Yp) — maior e mais estudada
- **PAR2**: extremidade do braço longo (Xq/Yq)

Em pipelines padrão, as PARs do Y geralmente **não são mascaradas**, o que faz com que leituras de amostras XY se alinhem tanto ao X quanto ao Y, diluindo a cobertura e reduzindo drasticamente a chamada de variantes nessas regiões. Alinhar amostras ao genoma de referência informado pelo complemento sexual resulta em média **~4.900–4.980 variantes verdadeiras a mais nas PARs** em comparação ao alinhamento padrão.

### Região X-Transposta (XTR)
A XTR é uma região do braço longo do cromossomo X com ~99% de identidade de sequência com uma região homóloga no Y, resultante de uma transposição evolutiva. Essa similaridade extrema cria ambiguidade no alinhamento de reads, especialmente em amostras XY.

### Regiões Amplicônicas
Regiões com múltiplas cópias de sequências altamente similares, o que também dificulta o alinhamento único e preciso de reads.

---

## Problemas comuns na chamada de variantes no chrX

### 1. Alinhamento ao genoma de referência padrão
No genoma de referência padrão do GRCh38 (usado pelo 1000 Genomes), as PARs no Y **não estão mascaradas**. Isso faz com que:
- Reads de amostras XX (sem Y) se alinhem erroneamente ao Y
- Reads de amostras XY se dividam entre X e Y nas PARs, reduzindo cobertura e aumentando falsos negativos

O resultado é que **praticamente nenhuma variante é chamada nas PARs com o alinhamento padrão** — uma perda enorme de informação biologicamente relevante.

### 2. Chamada diplóide em regiões haplóides
Em amostras XY, o X non-PAR e o Y inteiro são haplóides. Quando chamados como diplóides (comportamento padrão do GATK se não especificado):
- **Falsos positivos aumentam drasticamente**: média de **236 FP** no X non-PAR e **109 FP** no Y com chamada diplóide, contra **17 FP** e **3 FP** com chamada haplóide
- A proporção de FP no Y diplóide (~0.0378) é mais de 10x maior que o range autossômico (0.0007–0.0028)

### 3. Filtros calibrados para autossomos aplicados em cromossomos haplóides
Os thresholds de filtragem padrão do GATK foram desenvolvidos para regiões diplóides. Aplicá-los às regiões haplóides do X e Y em amostras XY causa:

- **Total Depth (DP)**: regiões haplóides têm ~metade da cobertura dos autossomos. Usar threshold diplóide remove a maioria das variantes verdadeiras — de ~58.662 TPs (threshold haplóide) para apenas ~16.082 TPs (threshold diplóide) no X non-PAR
- **Allele Number (AN)**: com threshold diplóide de AN=20, **nenhuma variante verdadeira** permanece no X e Y non-PAR em amostras XY; com threshold haplóide de AN=10, preservam-se ~67.042 TPs no X e ~2.333 no Y
- **QualByDepth (QD)**: como QD é inversamente proporcional ao DP, aumentar o threshold além do padrão (QD > 2) reduz FPs mas também elimina TPs — o tradeoff não compensa, exceto no Y onde QD ≤ 12 pode ser usado sem perda de TPs

---

## Boas práticas recomendadas

### 1. Escolha do genoma de referência

Use versões do genoma de referência **informadas pelo complemento sexual da amostra** (Sex Chromosome Complement — SCC):

**Para amostras XX:**
```
Mascarar (hard mask) o cromossomo Y inteiro no genoma de referência
```
Isso evita que reads do X se alinhem erroneamente ao Y, e melhora a chamada de variantes nas PARs e na XTR.

**Para amostras XY:**
```
Mascarar apenas as PARs do cromossomo Y
```
Isso força o alinhamento das reads das PARs ao X (onde a chamada de variantes é mais confiável), mantendo o restante do Y disponível para alinhamento.

Ferramentas para gerar essas versões do genoma:
- **XYalign** — automatiza a geração de versões SCC do genoma de referência
- **bedtools maskfasta** — para mascaramento manual de regiões específicas

> ⚠️ **Atenção**: Mascarar a XTR no Y em amostras XY **NÃO é recomendado** — veja a seção abaixo.

---

### 2. Ploidia na chamada de variantes

No GATK HaplotypeCaller, especifique a ploidia correta por região:

**Para amostras XX:**
```bash
# Cromossomo X inteiro: diplóide (comportamento padrão)
gatk HaplotypeCaller \
    -R ref_XX.fa \
    -I amostra.bam \
    -O amostra.g.vcf.gz \
    -ERC GVCF
```

**Para amostras XY (abordagem recomendada — haplóide nos non-PARs):**
```bash
# PARs: chamada diplóide
gatk HaplotypeCaller \
    -R ref_XY.fa \
    -I amostra.bam \
    -O amostra_PAR.g.vcf.gz \
    -L PAR1_coordinates.bed -L PAR2_coordinates.bed \
    -ERC GVCF \
    --sample-ploidy 2

# X non-PAR e Y non-PAR: chamada haplóide
gatk HaplotypeCaller \
    -R ref_XY.fa \
    -I amostra.bam \
    -O amostra_nonPAR.g.vcf.gz \
    -L X_nonPAR.bed -L Y_nonPAR.bed \
    -ERC GVCF \
    --sample-ploidy 1
```

> **Nota sobre joint genotyping**: O `GenotypeGVCFs` do GATK suporta ploidia mista, permitindo genotipar juntos o cromossomo X de amostras XX (diplóide) e XY (haplóide) no mesmo passo. Não é necessário separar os cohorts para esse fim.

---

### 3. Filtragem de variantes

Ajuste os thresholds de filtragem de acordo com a ploidia da região:

**Total Depth (DP):**
- Autossomos e X em XX: threshold baseado na cobertura média autossômica (ex: 50%–150% da média)
- X non-PAR e Y em XY: threshold baseado na cobertura média do X/Y (tipicamente ~metade da autossômica)

**Allele Number (AN):**
- Use thresholds proporcionais ao número de alelos esperados. Para um cohort de 10 amostras XY, o AN máximo para regiões haplóides é 10 (não 20 como nos autossomos)
- Recomendação: AN ≥ 5 para haplóides (ajustado ao tamanho do cohort)

**QualByDepth (QD):**
- Manter threshold padrão (QD ≥ 2) para regiões haplóides
- Aumentar o threshold além de 12 resulta em perda significativa de TPs sem redução proporcional de FPs

**Resumo dos filtros:**

| Filtro | Autossomos / X em XX | X non-PAR / Y em XY |
|--------|---------------------|---------------------|
| QD     | ≥ 2.0               | ≥ 2.0 (até 12 no Y sem perda) |
| DP     | 50%–150% média diplóide | 50%–150% média haplóide |
| AN     | Baseado em 2× n amostras | Baseado em 1× n amostras |
| SOR, FS, MQ, MQRankSum, ReadPosRankSum | Padrão GATK | Padrão GATK |

---

### 4. O que NÃO fazer: mascaramento da XTR no Y

Uma abordagem intuitiva para melhorar o alinhamento na XTR em amostras XY seria mascarar a cópia da XTR no Y, forçando todas as reads para o X. **Esta estratégia não funciona e deve ser evitada.**

Ao mascarar a XTR no Y em amostras XY:
- O número de **falsos positivos aumenta ~10 vezes** na XTR do X
- Foram observados **33.344 FPs a mais** em média por amostra em comparação ao alinhamento SCC padrão (sem mascaramento da XTR)
- Os verdadeiros positivos aumentam apenas modestamente (de ~2.171 para ~2.801 TPs)

A hipótese de que forçar reads ao X melhoraria a resolução de variantes na XTR não se confirmou, provavelmente devido à natureza da similaridade de sequência nessa região. **O desenvolvimento de uma estratégia de alinhamento Y-específica para a XTR permanece uma necessidade em aberto.**

---

## Relevância clínica

A exclusão ou o processamento inadequado do cromossomo X em estudos genômicos tem consequências diretas para a descoberta de variantes com relevância clínica. Utilizando a abordagem SCC-informada descrita aqui, é possível recuperar variantes em genes do cromossomo X associados a:

- Síndrome de Klinefelter e Síndrome de Turner
- Cardiomiopatia (ex: *DMD*, *AIFM1*)
- Imunodeficiência
- Doença de Alzheimer
- Distrofia Muscular
- Autismo e esquizofrenia
- Deficiência intelectual e transtornos do neurodesenvolvimento
- COVID-19, tuberculose, escoliose idiopática

Muitas dessas variantes simplesmente **não são chamadas** com pipelines padrão — não porque não existam, mas porque o alinhamento e a chamada incorretos as transformam em falsos negativos ou as removem na filtragem.

---

## Ferramentas úteis

| Ferramenta | Uso | Link |
|------------|-----|------|
| **XYalign** | Geração de genomas de referência SCC, diagnóstico de qualidade de alinhamento no chrX/Y | [GitHub](https://github.com/SexChrLab/XYalign) |
| **bedtools maskfasta** | Mascaramento de regiões no genoma de referência | [Documentação](https://bedtools.readthedocs.io) |
| **GATK HaplotypeCaller** | Chamada de variantes com suporte a ploidia variável | [GATK Docs](https://gatk.broadinstitute.org) |
| **GATK GenotypeGVCFs** | Joint genotyping com suporte a ploidia mista | [GATK Docs](https://gatk.broadinstitute.org) |
| **UCSC LiftOver** | Conversão de coordenadas entre versões do genoma (ex: hg19 → GRCh38) | [LiftOver](https://genome.ucsc.edu/cgi-bin/hgLiftOver) |

Coordenadas das regiões especiais (PARs, XTR, amplicônicas) no GRCh38 utilizadas neste laboratório estão disponíveis em: `annotations/` neste repositório.

---

## Referências

1. **Taravella Oill AM, Plaisier SB, Phung TN, Wilson MA** (2025). *Best practices for improving alignment and variant calling on human sex chromosomes.* bioRxiv. https://doi.org/10.1101/2025.04.29.651297

2. **Van der Auwera GA & O'Connor BD** (2020). *Genomics in the Cloud: Using Docker, GATK, and WDL in Terra.* O'Reilly Media. — GATK Best Practices for Variant Calling: https://gatk.broadinstitute.org/hc/en-us/sections/360007226651-Best-Practices-Workflows

3. **[Seu TCC]** — *[Título do seu TCC]*. [Instituição], [Ano]. *(Inserir referência completa)*

4. **Webster TH, Couse M, Grande BM, Karlins E, Phung TN, Richmond PA, Whitford W, Wilson MA** (2019). *Identifying, understanding, and correcting technical artifacts on the sex chromosomes in next-generation sequencing data.* GigaScience, 8(7). https://doi.org/10.1093/gigascience/giz074

5. **Khramtsova EA, Wilson MA, Martin J, Winham SJ, He KY, Davis LK, Stranger BE** (2023). *Quality control and analytic best practices for testing genetic models of sex differences in large populations.* Cell, 186(10):2044–61.

---

*Este guia é mantido pelo [Nome do Laboratório]. Para dúvidas ou contribuições, abra uma issue ou pull request.*
