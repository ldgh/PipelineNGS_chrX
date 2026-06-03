from pipeline.steps.base_step import BaseStep
import os
from utils.shell import run_command

class FastqQCStep(BaseStep):
    def __init__(self, config, sample_name):
        super().__init__(config)
        self.sample_name = sample_name

    def validate_inputs(self):
        # Validation for fastq files
        self.validate_file(self.config["samples"][self.sample_name]["fastq1"], "FastQ file 1")
        self.validate_file(self.config["samples"][self.sample_name]["fastq2"], "FastQ file 2")

    def run_cmd(self):
        # Run the quality control command using fastp to trim adapters and filter low-quality reads
        threads = self.config["threads"]

        r1_in = self.config["samples"][self.sample_name]["fastq1"]
        r2_in = self.config["samples"][self.sample_name]["fastq2"]
        r1_out = os.path.join(self.config["trimmed"], f"{self.sample_name}_trimmed_R1.fastq.gz")
        r2_out = os.path.join(self.config["trimmed"], f"{self.sample_name}_trimmed_R2.fastq.gz")
        # Unpaired reads (similar to the output of trimmomatic)
        unpaired_r1 = os.path.join(self.config["unpaired"], f"{self.sample_name}_unpaired_R1.fastq.gz")
        unpaired_r2 = os.path.join(self.config["unpaired"], f"{self.sample_name}_unpaired_R2.fastq.gz")

        html = os.path.join(self.config["qc_reports"], f"{self.sample_name}_fastp.html")
        json = os.path.join(self.config["qc_reports"], f"{self.sample_name}_fastp.json")

        fastp_cmd = (
            f'fastp -i {r1_in} -o {r1_out} '
            f'-I {r2_in} -O {r2_out} '
            f'--unpaired1 {unpaired_r1} --unpaired2 {unpaired_r2} '
            f'--thread {threads} --html {html} --json {json}'
        )

        run_command(fastp_cmd, self.step_name)

    def check_outputs(self):
        # Check if the trimmed fastq files was created successfully
        output_fastq = os.path.join(self.config["trimmed"], f"{self.sample_name}_trimmed_R1.fastq.gz",
                                    f" {self.config['trimmed']}/{self.sample_name}_trimmed_R2.fastq.gz")
        self.validate_file(output_fastq, "Output trimmed FastQ file")

        validation = (
            f"seqfu check {output_fastq} > /dev/null"
        )

        run_command(validation, self.step_name)

        self.logger.info("Trimmed FastQ files validated successfully for {self.samples_name}.")

    def run_multiqc(self):
        # Run MultiQC to aggregate the FastQC reports
        multiqc_cmd = f'multiqc {self.config["qc_reports"]} -o {self.config["multiqc_report"]}'
        run_command(multiqc_cmd, self.step_name)
