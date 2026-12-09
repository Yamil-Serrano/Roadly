from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import json
from pydantic import BaseModel
from typing import Optional, List
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool

class ParkingArea(BaseModel):
    parking_area_id: Optional[int] = None
    name: str
    capacity: Optional[int] = None
    geom: dict
    created_at: Optional[str] = None
class ParkingAreaDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"],POOL_CONFIG["maxconn"],**PG_DB_CONFIG)

    def get_parking_area_by_id(self, parking_area_id: int) -> Optional[ParkingArea]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
        select parking_area_id, name, capacity, ST_AsGeoJSON(geom) as geom, created_at
        from parking_area
        where parking_area_id = %s
        """
        cursor.execute(query, (parking_area_id,))
        row = cursor.fetchone()
        
        cursor.close()
        self.pool.putconn(conn)
        
        if row:
            data = dict(row)
            data["geom"] = json.loads(data["geom"])
            if data["created_at"]:
                data["created_at"] = data["created_at"].strftime("%Y-%m-%dT%H:%M:%SZ")
            return ParkingArea(**data)
        return None

    def create_parking_area(self, new_area: ParkingArea) -> int:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
        insert into 
        parking_area (name, capacity, geom, created_at)
        values (
            %(name)s, 
            %(capacity)s, 
            ST_SetSRID(ST_GeomFromGeoJSON(%(geom)s), 4326), 
            NOW()
        )
        returning parking_area_id;
        """
        
        # Converting the geom dictionary to a JSON string for insertion
        params = new_area.model_dump()
        params["geom"] = json.dumps(params["geom"])
        
        cursor.execute(query, params)
        area_id = cursor.fetchone()[0]
        
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)
        
        return area_id

    def get_parking_areas(self, name: Optional[str] = None, bbox: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # taking out the ST_AsGeoJSON(geom)
        query = """
        select parking_area_id, name, capacity, created_at
        from parking_area
        """
        conditions = []
        params = []
        
        if name:
            conditions.append("name = %s")
            params.append(name)
            
        if bbox:
            coords = bbox.split(",")
            if len(coords) == 4:
                conditions.append("ST_Intersects(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))")
                params.extend(coords)
                
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        
        cursor.close()
        self.pool.putconn(conn)
        
        result = []
        for row in rows:
            data = dict(row)
            if data["created_at"]:
                data["created_at"] = data["created_at"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data) # returning the raw dictionary
            
        return result

    def get_parking_areas_geojson(self, name: Optional[str] = None, bbox: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        query = """
        select parking_area_id, name, capacity, ST_AsGeoJSON(geom) as geom, created_at
        from parking_area
        """
        conditions = []
        params = []

        if name:
            conditions.append("name = %s")
            params.append(name)

        if bbox:
            coords = bbox.split(",")
            if len(coords) == 4:
                conditions.append("ST_Intersects(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))")
                params.extend(coords)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY parking_area_id LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        cursor.close()
        self.pool.putconn(conn)

        result = []
        for row in rows:
            data = dict(row)
            data["geom"] = json.loads(data["geom"])
            if data["created_at"]:
                data["created_at"] = data["created_at"].strftime("%Y-%m-%dT%H:%M:%SZ")
            result.append(data)

        return result
    
    def update_parking_area(self, parking_area_id: int, area_update: dict) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        
        # Construimos el UPDATE dinámicamente para permitir actualizaciones parciales (PATCH)
        set_clauses = []
        params = []
        
        for key, value in area_update.items():
            if value is not None and key not in ["parking_area_id", "created_at"]:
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
            
        params.append(parking_area_id)
        query = f"UPDATE parking_area SET {', '.join(set_clauses)} WHERE parking_area_id = %s"
        
        cursor.execute(query, tuple(params))
        rows_affected = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        
        return rows_affected > 0

    def delete_parking_area(self, parking_area_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)
        query = """
                delete from parking_area
                where parking_area_id = %s
                """
        cursor.execute(query, (parking_area_id,))
        rows = cursor.rowcount
        conn.commit()
        
        cursor.close()
        self.pool.putconn(conn)
        return rows == 1