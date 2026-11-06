
from datetime import datetime

from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import psycopg2
from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional
from psycopg2.extras import DictCursor, DictRow
from psycopg2.pool import SimpleConnectionPool

class Vehicle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vehicle_type_id: int
    vehicle_status_id: int
    plate_number: str
    make: Optional[str] = None
    model: Optional[str] = None
    year: int = Field(ge=1950, le=2100)
    vehicle_id: Optional[int] = None

class VehicleDAO:
    def __init__(self):
        self.pool  = SimpleConnectionPool(POOL_CONFIG["minconn"],
                                          POOL_CONFIG["maxconn"],
                                          **PG_DB_CONFIG)

    def create_vehicle(self, new_vehicle: Vehicle) -> int:
         # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor(cursor_factory=DictCursor)
        data = new_vehicle.model_dump(
            exclude_none=True,
            exclude={"vehicle_id"},
        )
        data["created_at"] = datetime.now()
        # dynamically create the columns and values placeholders for the insert query
        columns = ', '.join(data.keys())
        placeholders = ', '.join(f"%({key})s" for key in data)
        query = f"""
        insert into 
        vehicle ({columns})
        values ({placeholders})
        returning vehicle_id;
        """
        cursor.execute(query, data)
        vehicle_id = cursor.fetchone()[0]
        # Commit change to DB
        conn.commit()
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return vehicle_id

    def get_vehicles(self,
        plate_number: Optional[str] = None,
        vehicle_status_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0,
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
            conditions.append("plate_number = %s")
            params.append(plate_number)
        if vehicle_status_id is not None:
            conditions.append("vehicle_status_id = %s")
            params.append(vehicle_status_id)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        cursor.execute(query, tuple(params))
        result : List[DictRow]
        result = cursor.fetchall()
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return result



    def  get_vehicle_by_id(self, vehicle_id: int) -> Optional[Vehicle]:
        # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
        select vehicle_type_id, vehicle_status_id, plate_number, make, model, year, created_at
        from vehicle
        where vehicle_id = %s"""
        cursor.execute(query, (vehicle_id,))
        result : Optional[Vehicle] = None
        result = cursor.fetchone()
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return -1

    def update_vehicle(self, vehicle_id: int,
        vehicle_type_id: Optional[int] = None,
        vehicle_status_id: Optional[int] = None,
        plate_number: Optional[str] = None,
        make: Optional[str] = None,
        model: Optional[str] = None,
        year: Optional[int] = None,
        created_at: Optional[datetime] = None):
        # Get connection from pool
        conn = self.pool.getconn()
        # now get the cursor
        cursor = conn.cursor()  
        # Dynamically create the update query based on provided fields
        data = {"vehicle_type_id": vehicle_type_id,
            "vehicle_status_id": vehicle_status_id,
            "plate_number": plate_number,
            "make": make,
            "model": model,
            "year": year,
            "created_at": created_at,
}
        data = {column: value for column, value in data.items() if value is not None}
        if not data:
            cursor.close()
            self.pool.putconn(conn)
            return False  # No fields to update
        set_clause = ', '.join(f"{column} = %s" for column in data)
        parameters = list(data.values()) + [vehicle_id]

        # query to update the vehicle record
        query = f"""UPDATE vehicle SET {set_clause} WHERE vehicle_id = %s"""
        cursor.execute(query, parameters)
        conn.commit()
        # Always close cursor
        cursor.close()
        # Return the connection to the pool
        self.pool.putconn(conn)
        return Vehicle

    def delete_vehicle(self, vehicle_id: int) -> bool:
        pass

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
    def distinct_plate_numbers(self):
        pass
