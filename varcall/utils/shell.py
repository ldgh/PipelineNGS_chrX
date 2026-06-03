import subprocess
from utils.logger import get_logger

logger = get_logger(__name__)

def run_command(cmd, step_name):
    logger.info(f"Step: {step_name}")
    logger.info(f"Executing command: {cmd}")

    try:
        result = subprocess.run(cmd, check=True, text=True, shell=True, 
                                capture_output=True,
                                executable="/bin/bash")
        logger.info(f"Step '{step_name}' completed successfully.")
        logger.debug(f"Command output: {result.stdout}")

    except subprocess.CalledProcessError as e:
        logger.error(f"Error occurred while running step {step_name}: Command returned non-zero exit status {e.returncode}.")
        logger.error(f"Command stderr: {e.stderr}")
        raise
    except FileNotFoundError:
        logger.error(f"Error: The executable for {step_name} was not found.")
        raise
