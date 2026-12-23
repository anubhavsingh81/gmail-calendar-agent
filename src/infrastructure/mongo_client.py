from pymongo import MongoClient
import certifi

from configurations.mongo_config import MongoConfig
from configurations.container import Container
from configurations.logger import AppLogger
logger = AppLogger.get_logger(__name__)


class MongoClientProvider:

    @staticmethod
    def create_mongo_client() -> MongoClient:
        try:
            mongo_config = Container().resolve(MongoConfig)
            mongo_uri = mongo_config.mongo_uri
            mongo_client = MongoClient(mongo_uri,
                                                    tls=True,
                                                    tlsCAFile=certifi.where(),
                                                    serverSelectionTimeoutMS=5000
                                                    )
            return mongo_client
        except Exception as e:
            logger.error(f"Error creating mongo client, MongoClientProvider:{e}")
            raise