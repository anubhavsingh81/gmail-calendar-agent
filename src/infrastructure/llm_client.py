from langchain_groq import ChatGroq

from configurations import llm_config
from configurations.llm_config import LlmConfig
from configurations.container import Container
from configurations.logger import AppLogger
logger = AppLogger.get_logger(__name__)


class LlmClientProvider:

    def __init__(self):
        self.llm_config = Container().resolve(LlmConfig)

    def get_llm(self):
        llm = ChatGroq(model=self.llm_config.llm_model)
        return llm
