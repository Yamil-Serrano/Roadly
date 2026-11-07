
from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool


class Driver(BaseModel):
    driver_id: Optional[int] = None
    first_name: str
    last_name: str
    license_number: str
    hired_at: str


class DriverDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(
            POOL_CONFIG["minconn"],
            POOL_CONFIG["maxconn"],
            **PG_DB_CONFIG
        )

    def create_driver(self, new_driver: Driver) -> int:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                INSERT INTO driver (first_name, last_name, license_number, hired_at)
                VALUES (
                    %(first_name)s,
                    %(last_name)s,
                    %(license_number)s,
                    (%(hired_at)s::timestamptz AT TIME ZONE 'UTC')
                )
                RETURNING driver_id;
            """

            params = new_driver.model_dump(exclude={"driver_id"})

            cursor.execute(query, params)
            driver_id = cursor.fetchone()[0]

            conn.commit()
            return driver_id

        except Exception:
            conn.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def get_driver_by_id(self, driver_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                SELECT driver_id, first_name, last_name,
                       license_number, hired_at
                FROM driver
                WHERE driver_id = %s;
            """

            cursor.execute(query, (driver_id,))
            result = cursor.fetchone()

            if result is None:
                return None

            driver = dict(result)

            if driver["hired_at"] is not None:
                driver["hired_at"] = driver["hired_at"].strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                )

            return driver

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def get_drivers(
        self,
        name: Optional[str] = None,
        license_number: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> list[dict]:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                SELECT driver_id, first_name, last_name,
                       license_number, hired_at
                FROM driver
            """

            conditions = []
            params = []

            if name is not None:
                conditions.append(
                    "(first_name ILIKE %s OR last_name ILIKE %s "
                    "OR CONCAT_WS(' ', first_name, last_name) ILIKE %s)"
                )
                params.extend([f"%{name}%"] * 3)

            if license_number is not None:
                conditions.append("license_number ILIKE %s")
                params.append(f"%{license_number}%")

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY driver_id LIMIT %s OFFSET %s"
            params.extend([limit, offset])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()

            drivers = []

            for row in rows:
                driver = dict(row)

                if driver["hired_at"] is not None:
                    driver["hired_at"] = driver["hired_at"].strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    )

                drivers.append(driver)

            return drivers

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def license_exists(
        self,
        license_number: str,
        exclude_id: Optional[int] = None
    ) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()

            query = """
                SELECT 1
                FROM driver
                WHERE license_number = %s
            """
            params = [license_number]

            if exclude_id is not None:
                query += " AND driver_id != %s"
                params.append(exclude_id)

            query += " LIMIT 1"

            cursor.execute(query, tuple(params))
            return cursor.fetchone() is not None

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def update_driver(self, driver_id: int, driver_update: dict) -> bool:
        allowed_fields = {
            "first_name", "last_name",
            "license_number", "hired_at"
        }

        set_clauses = []
        params = []

        for key, value in driver_update.items():
            if key not in allowed_fields:
                continue

            if value is None:
                raise ValueError(f"{key} cannot be null")

            if key == "hired_at":
                set_clauses.append(
                    "hired_at = (%s::timestamptz AT TIME ZONE 'UTC')"
                )
            else:
                set_clauses.append(f"{key} = %s")

            params.append(value)

        if not set_clauses:
            return False

        params.append(driver_id)

        query = f"""
            UPDATE driver
            SET {', '.join(set_clauses)}
            WHERE driver_id = %s;
        """

        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()
            cursor.execute(query, tuple(params))

            rows_affected = cursor.rowcount
            conn.commit()

            return rows_affected > 0

        except Exception:
            conn.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def is_driver_assigned(self, driver_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()

            query = """
                SELECT 1
                FROM vehicle_assignment
                WHERE driver_id = %s
                LIMIT 1;
            """

            cursor.execute(query, (driver_id,))
            return cursor.fetchone() is not None

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def delete_driver(self, driver_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()

            query = """
                DELETE FROM driver
                WHERE driver_id = %s;
            """

            cursor.execute(query, (driver_id,))
            rows_affected = cursor.rowcount

            conn.commit()
            return rows_affected > 0

        except Exception:
            conn.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)
