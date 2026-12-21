from configurations.logger import AppLogger

logger = AppLogger.get_logger(__name__)


class GoogleAuthConfig:

    def __init__(self, env):
        try:
            # Google OAuth
            self.google_api_key = env.str("GOOGLE_API_KEY")
            self.groq_api_key = env.str("GROQ_API_KEY")

        except Exception as e:
            logger.exception(f"Failed to load Google Auth configuration: {e}")
            raise