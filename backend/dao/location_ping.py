from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import json
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool

class LocationPing(BaseModel):
    ping_id: Optional[int] = None
    vehicle_id: int
    ts: str
    geom: dict
    speed_kph: Optional[float] = None
    heading_deg: Optional[float] = None

class LocationPingDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"], POOL_CONFIG["maxconn"], **PG_DB_CONFIG)

    def create_location_ping(self, new_ping: LocationPing) -> int:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # The query use ST_GeomFromGeoJSON and cast the timestamp
        query = """
        INSERT INTO location_ping (vehicle_id, ts, geom, speed_kph, heading_deg)
        VALUES (
            %(vehicle_id)s, 
            %(ts)s::timestamptz, 
            ST_SetSRID(ST_GeomFromGeoJSON(%(geom)s), 4326), 
            %(speed_kph)s, 
            %(heading_deg)s
        )
        RETURNING ping_id;
        """
        
        params = new_ping.model_dump(exclude_none=True)
        # converting the geom dictionary to a JSON string for insertion so Postgis can understand it
        params["geom"] = json.dumps(params["geom"])
        
        cursor.execute(query, params)
        ping_id = cursor.fetchone()[0]
        
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)
        
        return ping_id

    def get_location_ping_by_id(self, ping_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # we include the geom here
        query = """
        SELECT ping_id, vehicle_id, ts, ST_AsGeoJSON(geom) as geom, speed_kph, heading_deg
        FROM location_ping
        WHERE ping_id = %s
        """
        cursor.execute(query, (ping_id,))
        result = cursor.fetchone()
        
        cursor.close()
        self.pool.putconn(conn)
        
        if result:
            res_dict = dict(result)
            res_dict["geom"] = json.loads(res_dict["geom"])
            if res_dict["ts"]:
                res_dict["ts"] = res_dict["ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            return res_dict
        return None

    def get_location_pings(self, 
                           vehicle_id: Optional[int] = None, 
                           from_ts: Optional[str] = None, 
                           to_ts: Optional[str] = None, 
                           bbox: Optional[str] = None, 
                           limit: int = 20, 
                           offset: int = 0) -> list[dict]:
        
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        query = """
        SELECT ping_id, vehicle_id, ts, speed_kph, heading_deg
        FROM location_ping
        """
        
        conditions = []
        params = []
        
        if vehicle_id is not None:
            conditions.append("vehicle_id = %s")
            params.append(vehicle_id)
            
        if from_ts is not None:
            conditions.append("ts >= %s::timestamptz")
            params.append(from_ts)
            
        if to_ts is not None:
            conditions.append("ts <= %s::timestamptz")
            params.append(to_ts)
            
        if bbox is not None:
            coords = bbox.split(",")
            if len(coords) == 4:
                conditions.append("ST_Intersects(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))")
                params.extend(coords)
                
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY ts DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        cursor.close()
        self.pool.putconn(conn)
        
        result = []
        for row in rows:
            data = dict(row)
            if data["ts"]:
                data["ts"] = data["ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)
            
        return result

    def get_daily_ping_counts(self) -> list[dict]:
        query = """
        SELECT (ts AT TIME ZONE 'UTC')::date AS date, COUNT(*) AS count
        FROM location_ping
        WHERE ts IS NOT NULL
        GROUP BY (ts AT TIME ZONE 'UTC')::date
        ORDER BY date
        """

        conn = self.pool.getconn()
        try:
            with conn.cursor(cursor_factory=DictCursor) as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
        finally:
            self.pool.putconn(conn)

        return [
            {"date": row["date"].strftime("%Y-%m-%d"), "count": row["count"]}
            for row in rows
        ]

    def update_location_ping(self, ping_id: int, ping_update: dict) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        set_clauses = []
        params = []
        
        # Iterate over the ping_update dictionary to build the SET clause dynamically
        for key, value in ping_update.items():
            if value is not None and key not in ["ping_id", "ts"]: # ts cant be updated normally 
                if key == "geom":
                    set_clauses.append("geom = ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)")
                    params.append(json.dumps(value))
                else:
                    set_clauses.append(f"{key} = %s")
                    params.append(value)
                    
        if not set_clauses:
            cursor.close()
            self.pool.putconn(conn)
            return False
            
        params.append(ping_id)
        query = f"UPDATE location_ping SET {', '.join(set_clauses)} WHERE ping_id = %s"
        
        cursor.execute(query, tuple(params))
        rows_affected = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        
        return rows_affected > 0

    def delete_location_ping(self, ping_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = "DELETE FROM location_ping WHERE ping_id = %s"
        
        cursor.execute(query, (ping_id,))
        rows = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        return rows == 1

    # This one have geom
    def get_vehicle_pings(self, vehicle_id: int, from_ts: Optional[str] = None, to_ts: Optional[str] = None, limit: int = 20, offset: int = 0) -> list[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        query = """
        SELECT ping_id, vehicle_id, ts, ST_AsGeoJSON(geom) as geom, speed_kph, heading_deg
        FROM location_ping
        WHERE vehicle_id = %s
        """
        params = [vehicle_id]
        
        if from_ts is not None:
            query += " AND ts >= %s::timestamptz"
            params.append(from_ts)
        if to_ts is not None:
            query += " AND ts <= %s::timestamptz"
            params.append(to_ts)
            
        query += " ORDER BY ts DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        cursor.close()
        self.pool.putconn(conn)
        
        result = []
        for row in rows:
            data = dict(row)
            data["geom"] = json.loads(data["geom"])
            if data["ts"]:
                data["ts"] = data["ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)
            
        return result
    
    # this one is used for the latest pings, it returns the latest ping for each vehicle, optionally filtered by a bounding box
    def get_latest_pings(self, bbox: Optional[str] = None) -> list[dict]:
        params = []
        bbox_clause = ""
        if bbox:
            min_lon, min_lat, max_lon, max_lat = (float(c) for c in bbox.split(","))
            bbox_clause = "WHERE ST_Intersects(l.geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))"
            params = [min_lon, min_lat, max_lon, max_lat]

        query = f"""
        WITH latest AS (
            SELECT DISTINCT ON (vehicle_id)
                   ping_id, vehicle_id, ts, geom, speed_kph, heading_deg
            FROM location_ping
            ORDER BY vehicle_id, ts DESC NULLS LAST, ping_id DESC
        )
        SELECT l.ping_id, l.vehicle_id, v.plate_number, l.ts,
               l.speed_kph, l.heading_deg, ST_AsGeoJSON(l.geom) AS geom
        FROM latest l
        JOIN vehicle v ON v.vehicle_id = l.vehicle_id
        {bbox_clause}
        ORDER BY l.vehicle_id
        """
        conn = self.pool.getconn()
        try:
            with conn.cursor(cursor_factory=DictCursor) as cursor:
                cursor.execute(query, tuple(params))
                rows = cursor.fetchall()
        finally:
            self.pool.putconn(conn)

        result = []
        for row in rows:
            data = dict(row)
            data["geom"] = json.loads(data["geom"])
            if data["ts"]:
                data["ts"] = data["ts"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)
        return result
        

        
    