from datetime import datetime

from configurations.container import Container
from configurations.mongo_config import MongoConfig
from repository.mongo_repo import MongoRepository


class MongoService:

    def __init__(self):
        self.mongo_config = Container().resolve(MongoConfig)
        self.repository = MongoRepository()

    # --------------------------------------------------
    # Google Credentials
    # --------------------------------------------------

    def save_google_credentials(self, user_id: str, encrypted_blob: bytes, updated_at: datetime):
        return self.repository.update_one(
            collection_name=self.mongo_config.google_credentials_collection,
            query={"_id": user_id},
            update={
                "$set": {
                    "encrypted_blob": encrypted_blob,
                    "updated_at": updated_at,
                }
            },
            upsert=True,
        )

    def get_google_credentials(self, user_id: str):
        return self.repository.find_one(
            collection_name=self.mongo_config.google_credentials_collection,
            query={"_id": user_id},
        )

    # --------------------------------------------------
    # Sessions
    # --------------------------------------------------

    def create_session(self, session_document: dict):
        return self.repository.insert_one(
            collection_name=self.mongo_config.sessions_collection,
            document=session_document,
        )

    def get_session(self, token_hash: str):
        return self.repository.find_one(
            collection_name=self.mongo_config.sessions_collection,
            query={
                "token_hash": token_hash
            },
        )

    def delete_session(self, token_hash: str):
        return self.repository.delete_one(
            collection_name=self.mongo_config.sessions_collection,
            query={
                "token_hash": token_hash
            },
        )

    # --------------------------------------------------
    # Users
    # --------------------------------------------------

    def get_user(self, user_id: str):
        return self.repository.find_one(
            collection_name=self.mongo_config.users_collection,
            query={
                "_id": user_id
            },
        )

    def upsert_user(self, query: dict, update: dict):
        return self.repository.update_one(
            collection_name=self.mongo_config.users_collection,
            query=query,
            update=update,
            upsert=True,
        )