from pipeline.steps.base_step import BaseStep
import os
from utils.shell import run_command

class AlignmentStep(BaseStep):
    def __init__(self, config, sample_name):
        super().__init__(config)
        self.sample_name = sample_name

    def validate_inputs(self):

        # Implement validation logic for input files and parameters
        self.validate_file(self.config["reference_genome"], "Reference genome")
        self.validate_file(self.config["samples"][self.sample_name]["fastq1"], "FastQ file 1")
        self.validate_file(self.config["samples"][self.sample_name]["fastq2"], "FastQ file 2")

    def run_cmd(self):
        # Implement the logic to run the alignment command
        ref = self.config["reference_genome"]
        threads = self.config["threads"]

        fastq1 = self.config["samples"][self.sample_name]["fastq1"]
        fastq2 = self.config["samples"][self.sample_name]["fastq2"]
        output_bam = os.path.join(self.config["output_dir"], f"{self.sample_name}_aligned.bam")

        rg = f"@RG\\tID:{self.sample_name}\\tLB:{self.sample_name}\\tPL:ILLUMINA\\tSM:{self.sample_name}\\tPU:N/A\\tCN:{self.sample_name}"

        cmd = (
            f"set -o pipefail; "
            f"bwa-mem2 mem -t {threads} -R '{rg}' {ref} {fastq1} {fastq2} | " 
            f"samtools sort -@ {threads} -o {output_bam}"
        )

        run_command(cmd, self.step_name)

        # Implement logic to index the output BAM file using samtools
        cmd_index = f"samtools index -M {output_bam}"
        
        run_command(cmd_index, self.step_name)

    def check_outputs(self):
        # Implement logic to check if the output BAM file was created successfully
        output_bam = os.path.join(self.config["output_dir"], f"{self.sample_name}_aligned.bam")
        self.validate_file(output_bam, "Output BAM file")
        self.validate_file(f"{output_bam}.bai", "BAM index file")

        # Validate if the output files are not corrupted
        validation = (
            f"samtools quickcheck {output_bam} && samtools view -H {output_bam} > /dev/null"
        )

        run_command(validation, self.step_name)
        
        self.logger.info("BAM file validated successfully for {self.samples_name}.")

 
if __name__ == "__main__":
    print("TESTING ALIGNMENT STEP")

# 1. Criamos um config fictício apontando para dados de teste
    test_config = {
        "reference_genome": "/mnt/c/Users/Giovanne/Desktop/MOOC.yml/MN908947.fasta/MN908947.fasta",  # Exemplo de referência
        "threads": 2,
        "samtools": "samtools",  # Se estiver no seu PATH do Linux
        "output_dir": "/mnt/c/Users/Giovanne/Desktop/MOOC.yml/teste_varcall",
        "samples": {
            "amostra_teste": {
                "fastq1": "/mnt/c/Users/Giovanne/Desktop/MOOC.yml/CV1537_S1_L001_R1_001.fastq",
                "fastq2": "/mnt/c/Users/Giovanne/Desktop/MOOC.yml/CV1537_S1_L001_R2_001.fastq"
            }
        }
    }

    try:
        # 2. Instanciamos a classe passando o config e o nome da amostra de teste
        step = AlignmentStep(config=test_config, sample_name="amostra_teste")

        # 3. Testamos a validação de entrada
        print("\n[TESTE 1] Executando validate_inputs()...")
        step.validate_inputs()
        print("-> validate_inputs() passou com sucesso!")

        # 4. Testamos a execução do comando
        print("\n[TESTE 2] Executando run()...")
        step.run_cmd()
        print("-> run_cmd() finalizado!")

        # 5. Testamos a validação de saída
        print("\n[TESTE 3] Executando check_outputs()...")
        step.check_outputs()
        print("-> check_outputs() passou! Arquivos gerados corretamente.")

        print("\n--- TESTE ISOLADO CONCLUÍDO COM SUCESSO! ---")

    except Exception as e:
        print(f"\n❌ O TESTE FALHOU! Erro encontrado: {e}")