from pipeline.steps.base_step import BaseStep
import os
from utils.shell import run_command

class AlignmentStep(BaseStep):
    def __init__(self, config, sample_name):
        super().__init__(config)
        self.sample_name = sample_name

    def validate_inputs(self):
        # Validation for fastq files and reference genome
        self.validate_file(self.config["reference_genome"], "Reference genome")
        self.validate_file(self.config["samples"][self.sample_name]["fastq1"], "FastQ file 1")
        self.validate_file(self.config["samples"][self.sample_name]["fastq2"], "FastQ file 2")

    def run_cmd(self):
        # Run the alignment command using BWA-MEM2 and sort the output BAM file using samtools
        ref = self.config["reference_genome"]   # BWA-MEM2 requires the reference genome to be indexed beforehand (bwa-mem2 index)
        threads = self.config["threads"]

        fastq1 = self.config["samples"][self.sample_name]["fastq1"]
        fastq2 = self.config["samples"][self.sample_name]["fastq2"]
        output_bam = os.path.join(self.config["output_dir"], f"{self.sample_name}_aligned.bam")

        rg = f"@RG\\tID:{self.sample_name}\\tLB:{self.sample_name}\\tPL:ILLUMINA\\tSM:{self.sample_name}\\tPU:N/A\\tCN:{self.sample_name}"

        bwa2_cmd = (
            f"set -o pipefail;"
            f"bwa-mem2 mem -t {threads} -R '{rg}' {ref} {fastq1} {fastq2} | " 
            f"samtools sort -@ {threads} -o {output_bam}"
        )

        run_command(bwa2_cmd, self.step_name)

        # Index the output BAM file using samtools
        index_cmd = f"samtools index -M {output_bam}"
        
        run_command(index_cmd, self.step_name)

    def check_outputs(self):
        # Check if the BAM + index output files was created successfully
        output_bam = os.path.join(self.config["output_dir"], f"{self.sample_name}_aligned.bam")
        self.validate_file(output_bam, "Output BAM file")
        self.validate_file(f"{output_bam}.bai", "BAM index file")

        validation = (
            f"samtools quickcheck {output_bam} && samtools view -H {output_bam} > /dev/null"
        )

        run_command(validation, self.step_name)

        self.logger.info("BAM file validated successfully for {self.samples_name}.")
