import os
from utils.logger import get_logger

logger = get_logger("CHECKPOINTS")

def get_checkpoint_path(step_name, sample_name):
    return os.path.join("checkpoints", step_name, f"{step_name}.{sample_name}.done")

def mark_done(step_name, sample_name):
    checkpoint_file = get_checkpoint_path(step_name, sample_name)
    
    os.makedirs(os.path.dirname(checkpoint_file), exist_ok=True)
    
    with open(checkpoint_file, "w") as f:
        f.write("done")
    
    logger.info(f"Marked {step_name} for {sample_name} as done.")
        
def is_done(step_name, sample_name):
    checkpoint_file = get_checkpoint_path(step_name, sample_name)
    done = os.path.exists(checkpoint_file)

    if done:
        logger.info(f"Step {step_name} for {sample_name} is already done.")

    return done