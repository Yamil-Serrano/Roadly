from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool


class User(BaseModel):
    email: str
    password: str


class UserDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(
            POOL_CONFIG["minconn"],
            POOL_CONFIG["maxconn"],
            **PG_DB_CONFIG
        )

    def create_user(self, email: str, password_hash: str) -> dict:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                INSERT INTO users (email, password_hash)
                VALUES (%s, %s)
                RETURNING user_id, email;
            """

            cursor.execute(query, (email, password_hash))
            user = dict(cursor.fetchone())

            conn.commit()
            return user

        except Exception:
            conn.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def get_user_by_email(self, email: str) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                SELECT user_id, email, password_hash
                FROM users
                WHERE email = %s;
            """

            cursor.execute(query, (email,))
            result = cursor.fetchone()

            if result is None:
                return None

            return dict(result)

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)
