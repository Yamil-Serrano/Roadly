from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import json
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool

class Trip(BaseModel):
    trip_id: Optional[int] = None
    vehicle_id: int
    start_ts: str
    end_ts: str
    start_geom: Optional[dict] = None
    end_geom: Optional[dict] = None
    distance_km: Optional[float] = None

class TripDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"], POOL_CONFIG["maxconn"], **PG_DB_CONFIG)

    def create_trip(self, new_trip: Trip) -> int:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # Using ST_GeomFromGeoJSON for both geometries
        query = """
        INSERT INTO trip (vehicle_id, start_ts, end_ts, start_geom, end_geom, distance_km)
        VALUES (
            %(vehicle_id)s, 
            %(start_ts)s::timestamptz, 
            %(end_ts)s::timestamptz, 
            ST_SetSRID(ST_GeomFromGeoJSON(%(start_geom)s), 4326), 
            ST_SetSRID(ST_GeomFromGeoJSON(%(end_geom)s), 4326), 
            %(distance_km)s
        )
        RETURNING trip_id;
        """
        
        params = new_trip.model_dump(exclude_none=True)
        
        # Converting geometries to JSON
        if "start_geom" in params:
            params["start_geom"] = json.dumps(params["start_geom"])
        if "end_geom" in params:
            params["end_geom"] = json.dumps(params["end_geom"])
        
        cursor.execute(query, params)
        trip_id = cursor.fetchone()[0]
        
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)
        
        return trip_id

    def get_trip_by_id(self, trip_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        query = """
        SELECT trip_id, vehicle_id, start_ts, end_ts, 
               ST_AsGeoJSON(start_geom) as start_geom, 
               ST_AsGeoJSON(end_geom) as end_geom, 
               distance_km
        FROM trip
        WHERE trip_id = %s
        """
        cursor.execute(query, (trip_id,))
        result = cursor.fetchone()
        
        cursor.close()
        self.pool.putconn(conn)
        
        if result:
            res_dict = dict(result)
            # Converting geometries back to dictionaries
            if res_dict["start_geom"]:
                res_dict["start_geom"] = json.loads(res_dict["start_geom"])
            if res_dict["end_geom"]:
                res_dict["end_geom"] = json.loads(res_dict["end_geom"])
                
            # Formatting timestamps to ISO 8601 format
            if res_dict["start_ts"]:
                res_dict["start_ts"] = res_dict["start_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            if res_dict["end_ts"]:
                res_dict["end_ts"] = res_dict["end_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
                
            return res_dict
        return None
        
    def get_trips(self, vehicle_id: Optional[int] = None, from_ts: Optional[str] = None, to_ts: Optional[str] = None, limit: int = 20, offset: int = 0) -> list[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # without geometries in the select
        query = """
        SELECT trip_id, vehicle_id, start_ts, end_ts, distance_km
        FROM trip
        """
        
        conditions = []
        params = []
        
        if vehicle_id is not None:
            conditions.append("vehicle_id = %s")
            params.append(vehicle_id)
            
        if from_ts is not None:
            conditions.append("end_ts >= %s::timestamptz")
            params.append(from_ts)
            
        if to_ts is not None:
            conditions.append("start_ts <= %s::timestamptz")
            params.append(to_ts)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY start_ts DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        cursor.close()
        self.pool.putconn(conn)
        
        result = []
        for row in rows:
            data = dict(row)
            if data["start_ts"]:
                data["start_ts"] = data["start_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            if data["end_ts"]:
                data["end_ts"] = data["end_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)
            
        return result

    def update_trip(self, trip_id: int, trip_update: dict) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        set_clauses = []
        params = []
        
        for key, value in trip_update.items():
            if value is not None and key != "trip_id":
                if key in ["start_geom", "end_geom"]:
                    set_clauses.append(f"{key} = ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)")
                    params.append(json.dumps(value))
                elif key in ["start_ts", "end_ts"]:
                    set_clauses.append(f"{key} = %s::timestamptz")
                    params.append(value)
                else:
                    set_clauses.append(f"{key} = %s")
                    params.append(value)
                    
        if not set_clauses:
            cursor.close()
            self.pool.putconn(conn)
            return False
            
        params.append(trip_id)
        query = f"UPDATE trip SET {', '.join(set_clauses)} WHERE trip_id = %s"
        
        cursor.execute(query, tuple(params))
        rows_affected = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        
        return rows_affected > 0

    def delete_trip(self, trip_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = "DELETE FROM trip WHERE trip_id = %s"
        
        cursor.execute(query, (trip_id,))
        rows = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        return rows == 1

    def get_vehicle_trips(self, vehicle_id: int, from_ts: Optional[str] = None, to_ts: Optional[str] = None, limit: int = 20, offset: int = 0) -> list[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # no geometries for this get
        query = """
        SELECT trip_id, vehicle_id, start_ts, end_ts, distance_km
        FROM trip
        WHERE vehicle_id = %s
        """
        params = [vehicle_id]
        
        if from_ts is not None:
            query += " AND end_ts >= %s::timestamptz"
            params.append(from_ts)
        if to_ts is not None:
            query += " AND start_ts <= %s::timestamptz"
            params.append(to_ts)
            
        query += " ORDER BY start_ts DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        cursor.close()
        self.pool.putconn(conn)
        
        result = []
        for row in rows:
            data = dict(row)
            if data["start_ts"]:
                data["start_ts"] = data["start_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            if data["end_ts"]:
                data["end_ts"] = data["end_ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)
            
        return result