from abc import ABC, abstractmethod
from utils.logger import get_logger
import os

class BaseStep(ABC):
    def __init__(self, config):
        self.config = config
        self.step_name = self.__class__.__name__
        self.logger = get_logger(self.step_name)

    @abstractmethod
    def validate_inputs(self):
        pass

    @abstractmethod
    def run_cmd(self):
        pass

    @abstractmethod
    def check_outputs(self):
        pass

    def validate_file(self, file_path, description):
        if not file_path:
            self.logger.error(f"{description} path is not provided.")
            raise ValueError(f"{description} path is required.")
        if not os.path.isfile(file_path):
            self.logger.error(f"{description} file not found: {file_path}")
            raise FileNotFoundError(f"{description} file not found: {file_path}")
        
    def execute(self):
        self.logger.info(f"Starting step: {self.step_name}")
        self.validate_inputs()
        self.run_cmd()
        self.check_outputs()
        self.logger.info(f"Completed step: {self.step_name}")