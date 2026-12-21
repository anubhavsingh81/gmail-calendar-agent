from configurations.logger import AppLogger

logger = AppLogger.get_logger(__name__)


class GoogleAuthConfig:

    def __init__(self, env):
        try:
            # Google OAuth
            self.google_api_key = env.str("GOOGLE_API_KEY")
            self.groq_api_key = env.str("GROQ_API_KEY")
            self.google_oauth_redirect_uri = env.str("GOOGLE_OAUTH_REDIRECT_URI")
            self.google_client_secrets_path = env.str("GOOGLE_CLIENT_SECRETS_PATH")
            self.token_encryption_key = env.str("TOKEN_ENCRYPTION_KEY")
            logger.info("Google Auth configuration loaded successfully.")

        except Exception as e:
            logger.exception(f"Failed to load Google Auth configuration: {e}")
            raise