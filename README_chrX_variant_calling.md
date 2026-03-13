# Guide to Calling Variants on the X Chromosome

> This guide is a supplement to the lab's general variant calling pipeline, focusing on the specifics and best practices for the X (and Y) chromosome. For the complete pipeline, see the PipelineNGSpublic repository.

---

## Summary

- [Why is the X chromosome different?](#why-is-the-x-chromosome-different)
- [Special regions of the X chromosome](#regiões-especiais-do-cromossomo-x)
- [Common problems when calling variants in chrX](#common-problems-when-calling-variants-in-chrx)
- [Best practices](#best-practices)
  - [1. Choice of reference genome](#1-choice-of-reference-genome)
    - [1.1 What NOT to do: XTR masking on Y](#1.1-what-not-to-do-xtr-masking-y)
  - [2. Ploidy in variant calls](#2-ploidy-in-variant-calls)
  - [3. Variant filtering](#3-variant-filtering)
- [Useful software](#useful-software)
- [References](#references)

---

## Why is the X chromosome different?

The X chromosome violates fundamental assumptions that underpin standard variant calling pipelines, which were developed with autosomes in mind.

The X and Y chromosomes share a common evolutionary origin—they were a pair of homologous autosomes that, about 180–120 million years ago, underwent suppression of recombination and progressive differentiation. Despite this, they still share regions of high sequence similarity, which creates significant technical challenges in alignment and variant calling.

Furthermore, the **ploidy of the X chromosome varies with the sex of the individual**:

| Karyotype | Autosomal | Chr X | Chr Y |
|:-----------:|:----------:|:-----:|:-----:|
| XX          | diploid   | diploid | — |
| XY          | diploid   | haploid (non-PAR) | haploid (non-PAR) |

Treating the X chromosome as an autosome in XY samples leads to systematic errors in both variant calling and filtering.

---

## Special regions of the X chromosome

### Pseudoautosomal Regions (PARs)
PARs are regions at the ends of the X and Y chromosomes that recombine with each other during meiosis, behaving like autosomes. There are two regions:
- **PAR1**: extremidade do braço curto (Xp/Yp) — which is longer
- **PAR2**: extremidade do braço longo (Xq/Yq)

### X-Transposed Region (XTR)
The XTR is a region on the long arm of the X chromosome with approximately 99% sequence identity to a homologous region on the Y chromosome, resulting from an evolutionary transposition. This extreme similarity creates ambiguity in the alignment of reads, especially in XY samples.

---

## Common problems when calling variants in chrX

### 1. Alignment with the standard reference genome
In the standard GRCh38 reference genome (used by 1000 Genomes), the PARs on Y are **not masked**. This causes:
- Reads from XX samples (without Y) to misalign with Y
- Reads from XY samples to split between X and Y in the PARs, reducing coverage and increasing false negatives.

### 2. Diploid call in haploid regions
In XY samples, the non-PAR X chromosome and the entire Y chromosome are haploid. When referred to as diploid (default GATK behavior if not specified):
- **False positives increase dramatically**
- The proportion of FP chromosomes in the diploid Y chromosome is more than 10 times greater than the autosomal range.

### 3. Calibrated filters for autosomes applied to haploid chromosomes
The standard GATK filtering thresholds were developed for diploid regions. Applying them to the haploid regions of X and Y in XY samples causes:

- **Total Depth (DP)**: haploid regions have ~half the coverage of autosomes. Using a diploid threshold removes most true variants.
- **Allele Number (AN)**: with a diploid threshold of AN=20, **no true variants** remain in non-PAR X and Y in XY samples; with a haploid threshold of AN=10, more True Positive variants are preserved in X and in Y.
- **QualByDepth (QD)**: since QD is inversely proportional to DP, increasing the threshold beyond the standard (QD > 2) reduces FPs but also eliminates TPs — the tradeoff does not compensate, except in Y where QD ≤ 12 can be used without loss of TPs.

---

## Best Practices

### 1. Choice of reference genome

Use sex chromosome complement (SCC) informed reference genome versions:

**For XX samples:**
```
Hard masking of the entire Y chromosome in the reference genome.
```
This prevents reads from X from misaligning with Y, and improves variant calls in PARs and XTR.

**For XY samples:**
```
Hard mask only chrY PARs.
```
This forces the alignment of the PAR reads to the X region (where variant calling is most reliable), keeping the rest of the Y region available for alignment.

Tools for generating these genome versions:
- **XYalign** — automates the generation of SCC versions of the reference genome
- **bedtools maskfasta** — for manual masking of specific regions

> ⚠️ **Warning**: Masking XTR on Y in XY samples is **NOT recommended** — see the section below.

---
#### 1.1 What NOT to do: XTR masking on Y

An intuitive approach to improve XTR alignment in XY samples would be to mask the XTR copy in Y, forcing all reads to X. **This strategy does not work and should be avoided.**

When masking the XTR in Y in XY samples:
- The number of **false positives increases** in the XTR of X
- **More FPs** were observed on average per sample compared to standard SCC alignment (without XTR masking)
- True positives increase only modestly

The hypothesis that forcing reads to X would improve variant resolution in the XTR was not confirmed, probably due to the nature of sequence similarity in that region. **The development of a Y-specific alignment strategy for the XTR remains an open need.**

---

### 2. Diploid call in haploid regions

In the GATK HaplotypeCaller, specify the correct ploidy by region:

**For XX samples:**
```bash
# Entire X chromosome: diploid (default)
gatk HaplotypeCaller \
    -R ref_XX.fa \
    -I sample.bam \
    -O sample.g.vcf.gz \
    -ERC GVCF
```

**For XY samples (recommended approach — haploid in non-PARs):**
```bash
# PARs: diploid calling
gatk HaplotypeCaller \
    -R ref_XY.fa \
    -I sample.bam \
    -O sample_PAR.g.vcf.gz \
    -L PAR1_coordinates.bed -L PAR2_coordinates.bed \
    -ERC GVCF \
    --sample-ploidy 2

# X non-PAR and Y non-PAR: haploid calling
gatk HaplotypeCaller \
    -R ref_XY.fa \
    -I sample.bam \
    -O sample_nonPAR.g.vcf.gz \
    -L X_nonPAR.bed -L Y_nonPAR.bed \
    -ERC GVCF \
    --sample-ploidy 1
```

> **Note on joint genotyping:** The GATK `GenotypeGVCFs` supports mixed ploidy, allowing the X chromosome of XX (diploid) and XY (haploid) samples to be genotyped together in the same step. It is not necessary to separate the cohorts for this purpose.

---

### 3. Variant filtering

Adjust the filtering thresholds according to the ploidy of the region:

**Total Depth (DP):**
- Autosomes and X in XX: threshold based on average autosomal coverage (e.g., 50%–150% of the average)
- Non-PAR X and Y in XY: threshold based on average X/Y coverage (typically ~half of the autosomal coverage)
  
**Allele Number (AN):**
- Use thresholds proportional to the expected number of alleles. For a cohort of 10 XY samples, the maximum AN for haploid regions is 10 (not 20 as in autosomes).
- Recommendation: AN ≥ 5 for haploids (adjusted to cohort size).

**QualByDepth (QD):**
- Maintain standard threshold (QD ≥ 2) for haploid regions
- Increasing the threshold beyond 12 results in significant loss of TPs without a proportional reduction in FPs

**Summary of filters:**

| Filters | Autosomal / X em XX | X non-PAR / Y in XY |
|--------|---------------------|---------------------|
| QD     | ≥ 2.0               | ≥ 2.0 (up to 12 in Y without loss) |
| DP     | 50%–150% average diploid | 50%–150% haploid mean |
| AN     | Based on 2× n samples | Basead on 1× n samples |
| SOR, FS, MQ, MQRankSum, ReadPosRankSum | GATK Best Practices | GATK Best Practices |

---

## Useful software

| Software | Usage | Link |
|------------|-----|------|
| **XYalign** | Generation of SCC reference genomes, alignment quality diagnosis in chrX/Y | [GitHub](https://github.com/SexChrLab/XYalign) |
| **bedtools maskfasta** | Masking of regions in the reference genome | [Documentation](https://bedtools.readthedocs.io) |
| **GATK HaplotypeCaller** | Variant calling with support for variable ploidy | [GATK Docs](https://gatk.broadinstitute.org) |
| **GATK GenotypeGVCFs** | Joint genotyping with support for mixed ploidy | [GATK Docs](https://gatk.broadinstitute.org) |
| **UCSC LiftOver** | Coordinate conversion between genome versions (e.g., hg19 → GRCh38) | [LiftOver](https://genome.ucsc.edu/cgi-bin/hgLiftOver) |

---

## References

1. **Taravella Oill AM, Plaisier SB, Phung TN, Wilson MA** (2025). *Best practices for improving alignment and variant calling on human sex chromosomes.* bioRxiv. https://doi.org/10.1101/2025.04.29.651297

2. **Van der Auwera GA & O'Connor BD** (2020). *Genomics in the Cloud: Using Docker, GATK, and WDL in Terra.* O'Reilly Media. — GATK Best Practices for Variant Calling: https://gatk.broadinstitute.org/hc/en-us/sections/360007226651-Best-Practices-Workflows

3. **Aguiar-Barra G, Tou RP, Giudicelli GC, Tarazona-Santos E** — *Evaluation of methodologies for variant calling from Next-Generation Sequencing (NGS) data of the human X chromosome.* — UFMG, 2025.

4. **Webster TH, Couse M, Grande BM, Karlins E, Phung TN, Richmond PA, Whitford W, Wilson MA** (2019). *Identifying, understanding, and correcting technical artifacts on the sex chromosomes in next-generation sequencing data.* GigaScience, 8(7). https://doi.org/10.1093/gigascience/giz074

5. **Khramtsova EA, Wilson MA, Martin J, Winham SJ, He KY, Davis LK, Stranger BE** (2023). *Quality control and analytic best practices for testing genetic models of sex differences in large populations.* Cell, 186(10):2044–61.

---
