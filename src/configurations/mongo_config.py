from configurations.logger import AppLogger
logger = AppLogger.get_logger(__name__)

class MongoConfig:

    def __init__(self, env):
        try:
            self.mongo_uri = env.str('MONGO_URI')
            self.mongo_database = env.str('MONGO_DATABASE_NAME')
            self.google_credentials_collection = env.str('GOOGLE_CREDENTIALS_COLLECTION')
            self.sessions_collection = env.str('SESSIONS_COLLECTION')
            self.users_collection = env.str('USERS_COLLECTION')
            logger.info("Mongo Configs loaded successfully")
        except Exception as e:
            logger.info(f"Error Loading mongo Mongo Configs: {e}")