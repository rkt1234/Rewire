from typing import Any

from appwrite.exception import AppwriteException
from appwrite.id import ID
from appwrite.query import Query
from appwrite.services.tables_db import TablesDB
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.models.user import User


class UserRepo:
    @staticmethod
    async def create_user(db: TablesDB, user_data: dict[str, Any]) -> User:
        row = await run_in_threadpool(
            db.create_row,
            database_id=settings.APPWRITE_DATABASE_ID,
            table_id=settings.APPWRITE_USERS_TABLE_ID,
            row_id=ID.unique(),
            data=user_data,
        )
        return User.from_row(row)

    @staticmethod
    async def get_user_by_id(db: TablesDB, user_id: str) -> User | None:
        try:
            row = await run_in_threadpool(
                db.get_row,
                database_id=settings.APPWRITE_DATABASE_ID,
                table_id=settings.APPWRITE_USERS_TABLE_ID,
                row_id=user_id,
            )
            return User.from_row(row)
        except AppwriteException as e:
            if e.code == 404:
                return None
            raise e

    @staticmethod
    async def get_user_by_email(db: TablesDB, email: str) -> User | None:
        result = await run_in_threadpool(
            db.list_rows,
            database_id=settings.APPWRITE_DATABASE_ID,
            table_id=settings.APPWRITE_USERS_TABLE_ID,
            queries=[Query.equal("email", email), Query.limit(1)],
        )
        if not result.rows:
            return None
        return User.from_row(result.rows[0])

    @staticmethod
    async def update_user(db: TablesDB, user_id: str, data: dict[str, Any]) -> User | None:
        try:
            row = await run_in_threadpool(
                db.update_row,
                database_id=settings.APPWRITE_DATABASE_ID,
                table_id=settings.APPWRITE_USERS_TABLE_ID,
                row_id=user_id,
                data=data,
            )
            return User.from_row(row)
        except AppwriteException as e:
            if e.code == 404:
                return None
            raise e

    @staticmethod
    async def delete_user(db: TablesDB, user_id: str) -> bool:
        try:
            await run_in_threadpool(
                db.delete_row,
                database_id=settings.APPWRITE_DATABASE_ID,
                table_id=settings.APPWRITE_USERS_TABLE_ID,
                row_id=user_id,
            )
            return True
        except AppwriteException as e:
            if e.code == 404:
                return False
            raise e
