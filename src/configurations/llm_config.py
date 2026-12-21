from configurations.logger import AppLogger
logger = AppLogger.get_logger(__name__)

class LlmConfig:

    def __init__(self, env):
        try:
            self.llm_model = env.str('LLM_MODEL_NAME')
            logger.info("Mongo Configs loaded successfully")
        except Exception as e:
            logger.info(f"Error Loading mongo Mongo Configs: {e}")