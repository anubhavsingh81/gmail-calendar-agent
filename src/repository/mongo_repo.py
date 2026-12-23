from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Any, Dict, List, Optional

from pymongo.collection import Collection
from pymongo.results import (
    InsertOneResult,
    UpdateResult,
    DeleteResult,
)
from pymongo import MongoClient
from configurations.container import Container
from configurations.mongo_config import MongoConfig
from configurations.logger import AppLogger

logger = AppLogger.get_logger(__name__)


class MongoRepository:

    def __init__(self, timezone=ZoneInfo("Asia/Kolkata")):
        self.mongo_client = Container().resolve(MongoClient)
        self.db_name = Container().resolve(MongoConfig).mongo_database
        self.default_timezone = timezone

    def _collection(self, collection_name: str) -> Collection:
        return self.mongo_client[self.db_name][collection_name]

    def list_collections(self, database_name: str | None = None) -> List[str]:
        try:
            database_name = database_name or self.db_name

            collections = self.mongo_client[
                database_name
            ].list_collection_names()

            logger.info(
                f"Fetched collections from database '{database_name}'"
            )

            return collections

        except Exception:
            logger.exception("Failed to list collections")
            raise

    def find_one(
        self,
        collection_name: str,
        query: Dict[str, Any],
        projection: Optional[Dict[str, int]] = None,
    ) -> Optional[Dict[str, Any]]:

        try:
            return self._collection(collection_name).find_one(
                query,
                projection,
            )

        except Exception:
            logger.exception(
                f"Failed to find document in '{collection_name}'"
            )
            raise

    def insert_one(
        self,
        collection_name: str,
        document: Dict[str, Any],
    ) -> InsertOneResult:

        try:
            return self._collection(collection_name).insert_one(document)

        except Exception:
            logger.exception(
                f"Failed to insert document into '{collection_name}'"
            )
            raise

    def update_one(
        self,
        collection_name: str,
        query: Dict[str, Any],
        update: Dict[str, Any],
        upsert: bool = False,
    ) -> UpdateResult:

        try:
            return self._collection(collection_name).update_one(
                filter=query,
                update=update,
                upsert=upsert,
            )

        except Exception:
            logger.exception(
                f"Failed to update document in '{collection_name}'"
            )
            raise

    def delete_one(
        self,
        collection_name: str,
        query: Dict[str, Any],
    ) -> DeleteResult:

        try:
            return self._collection(collection_name).delete_one(query)

        except Exception:
            logger.exception(
                f"Failed to delete document from '{collection_name}'"
            )
            raise

    def find(
        self,
        collection_name: str,
        query: Dict[str, Any],
        projection: Optional[Dict[str, int]] = None,
    ):

        try:
            return self._collection(collection_name).find(
                query,
                projection,
            )

        except Exception:
            logger.exception(
                f"Failed to query documents from '{collection_name}'"
            )
            raise

    def insert_many(
        self,
        collection_name: str,
        documents: List[Dict[str, Any]],
    ):

        try:
            return self._collection(collection_name).insert_many(documents)

        except Exception:
            logger.exception(
                f"Failed to insert documents into '{collection_name}'"
            )
            raise

    def delete_many(
        self,
        collection_name: str,
        query: Dict[str, Any],
    ):

        try:
            return self._collection(collection_name).delete_many(query)

        except Exception:
            logger.exception(
                f"Failed to delete documents from '{collection_name}'"
            )
            raise