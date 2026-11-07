
from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool


class VehicleAssignment(BaseModel):
    assignment_id: Optional[int] = None
    vehicle_id: int
    driver_id: int
    assigned_from: str
    assigned_to: Optional[str] = None


class VehicleAssignmentDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(
            POOL_CONFIG["minconn"],
            POOL_CONFIG["maxconn"],
            **PG_DB_CONFIG
        )

    def create_assignment(self, new_assignment: VehicleAssignment) -> int:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                INSERT INTO vehicle_assignment
                    (vehicle_id, driver_id, assigned_from, assigned_to)
                VALUES (
                    %(vehicle_id)s,
                    %(driver_id)s,
                    (%(assigned_from)s::timestamptz AT TIME ZONE 'UTC'),
                    (%(assigned_to)s::timestamptz AT TIME ZONE 'UTC')
                )
                RETURNING assignment_id;
            """

            params = new_assignment.model_dump(exclude={"assignment_id"})

            cursor.execute(query, params)
            assignment_id = cursor.fetchone()[0]

            conn.commit()
            return assignment_id

        except Exception:
            conn.rollback()
            raise

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def get_assignment_by_id(self, assignment_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                SELECT assignment_id, vehicle_id, driver_id,
                       assigned_from, assigned_to
                FROM vehicle_assignment
                WHERE assignment_id = %s;
            """

            cursor.execute(query, (assignment_id,))
            result = cursor.fetchone()

            if result is None:
                return None

            assignment = dict(result)

            for field in ("assigned_from", "assigned_to"):
                if assignment[field] is not None:
                    assignment[field] = assignment[field].strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    )

            return assignment

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def get_assignments(
        self,
        vehicle_id: Optional[int] = None,
        driver_id: Optional[int] = None,
        active: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0
    ) -> list[dict]:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)

            query = """
                SELECT assignment_id, vehicle_id, driver_id,
                       assigned_from, assigned_to
                FROM vehicle_assignment
            """

            conditions = []
            params = []

            if vehicle_id is not None:
                conditions.append("vehicle_id = %s")
                params.append(vehicle_id)

            if driver_id is not None:
                conditions.append("driver_id = %s")
                params.append(driver_id)

            if active is True:
                conditions.append("assigned_to IS NULL")
            elif active is False:
                conditions.append("assigned_to IS NOT NULL")

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY assignment_id LIMIT %s OFFSET %s"
            params.extend([limit, offset])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()

            assignments = []

            for row in rows:
                assignment = dict(row)

                for field in ("assigned_from", "assigned_to"):
                    if assignment[field] is not None:
                        assignment[field] = assignment[field].strftime(
                            "%Y-%m-%dT%H:%M:%SZ"
                        )

                assignments.append(assignment)

            return assignments

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def update_assignment(self, assignment_id: int, assignment_update: dict) -> bool:
        allowed_fields = {
            "vehicle_id", "driver_id", "assigned_from", "assigned_to"
        }

        set_clauses = []
        params = []

        for key, value in assignment_update.items():
            if key not in allowed_fields:
                continue

            if value is None and key != "assigned_to":
                raise ValueError(f"{key} cannot be null")

            if key in ("assigned_from", "assigned_to") and value is not None:
                set_clauses.append(
                    f"{key} = (%s::timestamptz AT TIME ZONE 'UTC')"
                )
            else:
                set_clauses.append(f"{key} = %s")

            params.append(value)

        if not set_clauses:
            return False

        params.append(assignment_id)

        query = f"""
            UPDATE vehicle_assignment
            SET {', '.join(set_clauses)}
            WHERE assignment_id = %s;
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

    def delete_assignment(self, assignment_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()

            query = """
                DELETE FROM vehicle_assignment
                WHERE assignment_id = %s;
            """

            cursor.execute(query, (assignment_id,))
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

    def vehicle_exists(self, vehicle_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM vehicle WHERE vehicle_id = %s LIMIT 1",
                (vehicle_id,)
            )
            return cursor.fetchone() is not None

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)

    def driver_exists(self, driver_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = None

        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM driver WHERE driver_id = %s LIMIT 1",
                (driver_id,)
            )
            return cursor.fetchone() is not None

        finally:
            if cursor is not None:
                cursor.close()
            self.pool.putconn(conn)
