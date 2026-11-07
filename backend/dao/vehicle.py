
from datetime import datetime, timezone
import json

from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import psycopg2
from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional
from psycopg2.extras import DictCursor, DictRow
from psycopg2.pool import SimpleConnectionPool


def _format_timestamp(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat()


class Vehicle(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    vehicle_type_id: int = Field(gt=0)
    vehicle_status_id: int = Field(gt=0)
    plate_number: str = Field(min_length=1)
    make: Optional[str] = None
    model: Optional[str] = None
    year: int = Field(strict=True, ge=1950, le=2100)
    vehicle_id: Optional[int] = None

class VehicleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    vehicle_type_id: Optional[int] = Field(default=None, gt=0)
    vehicle_status_id: Optional[int] = Field(default=None, gt=0)
    plate_number: Optional[str] = Field(default=None, min_length=1)
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = Field(default=None, strict=True, ge=1950, le=2100)

class VehicleDAO:
    def __init__(self):
        self.pool  = SimpleConnectionPool(POOL_CONFIG["minconn"],
                                          POOL_CONFIG["maxconn"],
                                          **PG_DB_CONFIG)

    def create_vehicle(self, new_vehicle: Vehicle) -> dict:
         # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor(cursor_factory=DictCursor)
        data = new_vehicle.model_dump(
            exclude_none=True,
            exclude={"vehicle_id"},
        )
        data["created_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
        # dynamically create the columns and values placeholders for the insert query
        columns = ', '.join(data.keys())
        placeholders = ', '.join(f"%({key})s" for key in data)
        query = f"""
        insert into 
        vehicle ({columns})
        values ({placeholders})
        returning vehicle_id, vehicle_type_id, vehicle_status_id, plate_number,
                  make, model, year, created_at;
        """
        cursor.execute(query, data)
        row = cursor.fetchone()
        vehicle = dict(zip((column.name for column in cursor.description), row))
        vehicle["created_at"] = _format_timestamp(vehicle["created_at"])
        # Commit change to DB
        conn.commit()
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return vehicle

    def get_vehicles(self,
        plate_number: Optional[str] = None,
        status: Optional[str] = None,
        *,
        limit: int,
        offset: int,
    ) -> List[dict]:
        # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
        select vehicle_id, vehicle_type_id, vehicle_status_id, plate_number, make, model, year, created_at
        from vehicle """
        conditions = []
        params = []
        if plate_number is not None:
            conditions.append("plate_number ILIKE %s")
            params.append(f"%{plate_number}%")
        if status is not None:
            conditions.append("vehicle_status_id = %s")
            if status == "active" or status == "1":
                params.append(1)
            if status == "inactive" or status == "2":
                params.append(2)
            

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY vehicle_id LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        cursor.execute(query, tuple(params))
        columns = [column.name for column in cursor.description]
        result = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
        for vehicle in result:
            vehicle["created_at"] = _format_timestamp(vehicle["created_at"])
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return result



    def get_vehicle_by_id(self, vehicle_id: int) -> Optional[dict]:
        # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
        select vehicle_id, vehicle_type_id, vehicle_status_id, plate_number, make, model, year, created_at
        from vehicle
        where vehicle_id = %s"""
        cursor.execute(query, (vehicle_id,))
        row = cursor.fetchone()
        columns = [column.name for column in cursor.description]
        result = dict(zip(columns, row)) if row is not None else None
        if result is not None:
            result["created_at"] = _format_timestamp(result["created_at"])
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return result
    
    def update_vehicle(self, vehicle_id: int, updated_fields: dict[str, object]) -> Optional[dict]:
        conn = self.pool.getconn()
        try:
            allowed_fields = {
                "vehicle_type_id",
                "vehicle_status_id",
                "plate_number",
                "make",
                "model",
                "year",
            }
            if not updated_fields or not updated_fields.keys() <= allowed_fields:
                raise ValueError("Invalid vehicle update fields.")

            set_clause = ", ".join(f"{column} = %s" for column in updated_fields)
            parameters = list(updated_fields.values()) + [vehicle_id]
            query = f"""UPDATE vehicle SET {set_clause}
                        WHERE vehicle_id = %s
                        RETURNING vehicle_id, vehicle_type_id, vehicle_status_id,
                                  plate_number, make, model, year, created_at"""
            with conn.cursor(cursor_factory=DictCursor) as cursor:
                cursor.execute(query, parameters)
                row = cursor.fetchone()
            conn.commit()
            result = dict(row) if row is not None else None
            if result is not None:
                result["created_at"] = _format_timestamp(result["created_at"])
            return result
        except Exception:
            conn.rollback()
            raise
        finally:
            self.pool.putconn(conn)

    def delete_vehicle(self, vehicle_id: int) -> bool:
        conn = self.pool.getconn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM vehicle WHERE vehicle_id = %s",
                    (vehicle_id,),
                )
                deleted = cursor.rowcount == 1
            conn.commit()
            return deleted
        except Exception:
            conn.rollback()
            raise
        finally:
            self.pool.putconn(conn)

    def get_vehicle_current_location(self, vehicle_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        try:
            with conn.cursor(cursor_factory=DictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT
                        v.vehicle_id,
                        v.plate_number,
                        vs.name AS status,
                        vk.name AS vehicle_kind,
                        ft.name AS fuel_type,
                        vt.emissions_rating,
                        lp.ping_id AS last_ping_id,
                        lp.ts AS last_ts,
                        ST_AsGeoJSON(lp.geom) AS last_geom,
                        lp.speed_kph,
                        lp.heading_deg
                    FROM vehicle AS v
                    LEFT JOIN vehicle_status AS vs
                        ON vs.vehicle_status_id = v.vehicle_status_id
                    LEFT JOIN vehicle_type AS vt
                        ON vt.vehicle_type_id = v.vehicle_type_id
                    LEFT JOIN vehicle_kind AS vk
                        ON vk.vehicle_kind_id = vt.vehicle_kind_id
                    LEFT JOIN fuel_type AS ft
                        ON ft.fuel_type_id = vt.fuel_type_id
                    LEFT JOIN (
                        SELECT DISTINCT ON (vehicle_id)
                            ping_id, vehicle_id, ts, geom, speed_kph, heading_deg
                        FROM location_ping
                        ORDER BY vehicle_id, ts DESC NULLS LAST, ping_id DESC
                    ) AS lp
                        ON lp.vehicle_id = v.vehicle_id
                    WHERE v.vehicle_id = %s
                    """,
                    (vehicle_id,),
                )
                row = cursor.fetchone()
                if row is None:
                    return None
                result = dict(row)
                result["last_ts"] = _format_timestamp(result["last_ts"])
                if result["last_geom"] is not None:
                    result["last_geom"] = json.loads(result["last_geom"])
                return result
        finally:
            self.pool.putconn(conn)

    def vehicle_has_references(self, vehicle_id: int) -> bool:
        conn = self.pool.getconn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        EXISTS (SELECT 1 FROM location_ping WHERE vehicle_id = %s)
                        OR EXISTS (SELECT 1 FROM trip WHERE vehicle_id = %s)
                        OR EXISTS (SELECT 1 FROM vehicle_assignment WHERE vehicle_id = %s)
                    """,
                    (vehicle_id, vehicle_id, vehicle_id),
                )
                return cursor.fetchone()[0]
        finally:
            self.pool.putconn(conn)

    # helper functions
    # check if foreign key exists in the table
    def foreign_key_exists(self, vehicle_type_id: int, vehicle_status_id: int) -> tuple[bool, bool]:
        conn = self.pool.getconn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        EXISTS (SELECT 1 FROM vehicle_type WHERE vehicle_type_id = %s),
                        EXISTS (SELECT 1 FROM vehicle_status WHERE vehicle_status_id = %s)
                    """,
                    (vehicle_type_id, vehicle_status_id),
                )
                return cursor.fetchone()
        finally:
            self.pool.putconn(conn)

        # checks if the license plate number doesn't already exist in the database
    def distinct_plate_numbers(
        self,
        plate_number: str,
        exclude_vehicle_id: Optional[int] = None,
    ) -> bool:
        conn = self.pool.getconn()
        try:
            with conn.cursor() as cursor:
                query = "SELECT EXISTS (SELECT 1 FROM vehicle WHERE plate_number = %s"
                params = [plate_number]
                if exclude_vehicle_id is not None:
                    query += " AND vehicle_id <> %s"
                    params.append(exclude_vehicle_id)
                query += ")"
                cursor.execute(query, params)
                return cursor.fetchone()[0]
        finally:
            self.pool.putconn(conn)
