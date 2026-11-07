from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
import json
from typing import Literal, Optional
from pydantic import BaseModel
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool
import math

class Road_Segment(BaseModel):
    name: str
    speed_limit_kph: Optional[int] = None
    geom: dict
    is_oneway: bool
    direction: Literal["both", "forward"]
    road_id: Optional[int] = None

class Road_SegmentDAO:
    def __init__(self):
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"], POOL_CONFIG["maxconn"], **PG_DB_CONFIG)

    def create_Road_Segment(self, new_Road_Seg: Road_Segment) -> dict:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        query = """
        INSERT INTO road_segment (name, speed_limit_kph, geom, created_at, is_oneway, direction)
        VALUES (
            %(name)s,
            %(speed_limit_kph)s,
            ST_SetSRID(ST_GeomFromGeoJSON(%(geom)s), 4326),
            NOW(),
            %(is_oneway)s,
            %(direction)s
        )
        RETURNING road_id, name, speed_limit_kph, is_oneway, direction,
                  ST_AsGeoJSON(geom) AS geom, created_at;
        """
        params = {
            "name": new_Road_Seg.name,
            "speed_limit_kph": new_Road_Seg.speed_limit_kph,
            "geom": json.dumps(new_Road_Seg.geom),
            "is_oneway": new_Road_Seg.is_oneway,
            "direction": new_Road_Seg.direction,
        }
        cursor.execute(query, params)
        road_segment = dict(cursor.fetchone())
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)
        road_segment["geom"] = json.loads(road_segment["geom"])
        if road_segment["created_at"] is not None:
            road_segment["created_at"] = road_segment["created_at"].isoformat()
        return road_segment


    def get_road_seg(
        self,
        name: Optional[str] = None,
        min_speed_kph: Optional[int] = None,
        max_speed_kph: Optional[int] = None,
        bbox: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        query = """
        SELECT road_id, name, speed_limit_kph, is_oneway, direction,
               ST_AsGeoJSON(geom) AS geom, created_at
        FROM road_segment
        """
        conditions = []
        params = []

        if name is not None:
            conditions.append("name ILIKE %s")
            params.append(f"%{name}%")
        if min_speed_kph is not None:
            conditions.append("speed_limit_kph >= %s")
            params.append(min_speed_kph)
        if max_speed_kph is not None:
            conditions.append("speed_limit_kph <= %s")
            params.append(max_speed_kph)
        if bbox:
            coords = bbox.split(",")
            if len(coords) == 4:
                conditions.append(
                    "ST_Intersects(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))"
                )
                params.extend(coords)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY road_id LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        cursor.close()
        self.pool.putconn(conn)

        result = []
        for row in rows:
            data = dict(row)
            data["geom"] = json.loads(data["geom"]) if data["geom"] else None
            if data["created_at"] is not None:
                data["created_at"] = data["created_at"].isoformat()
            result.append(data)

        return result

    def validate_linestring(self, geom: dict) -> bool:
            if geom.get("type") != "LineString":
                return False
    
            coordinates = geom.get("coordinates")
            if not isinstance(coordinates, list) or len(coordinates) < 2:
                return False
    
            for position in coordinates:
                if (
                    not isinstance(position, (list, tuple))
                    or len(position) not in (2, 3)
                    or any(
                        isinstance(value, bool)
                        or not isinstance(value, (int, float))
                        or not math.isfinite(value)
                        for value in position
                    )
                ):
                    return False
    
                longitude, latitude = position[:2]
                if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
                    return False
    
            return True

    def get_road_seg_by_id(self, road_id: int, bbox: Optional[str] = None) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        query = """
        SELECT road_id, name, speed_limit_kph, is_oneway, direction,
               ST_AsGeoJSON(geom) AS geom, created_at
        FROM road_segment
        WHERE road_id = %s
        """
        params = [road_id]

        if bbox:
            coords = bbox.split(",")
            if len(coords) == 4:
                query += """
                AND ST_Intersects(geom, ST_MakeEnvelope(%s, %s, %s, %s, 4326))
                """
                params.extend(coords)

        cursor.execute(query, tuple(params))
        row = cursor.fetchone()
        cursor.close()
        self.pool.putconn(conn)

        if row is None:
            return None

        road_segment = dict(row)
        road_segment["geom"] = json.loads(road_segment["geom"]) if road_segment["geom"] else None
        if road_segment["created_at"] is not None:
            road_segment["created_at"] = road_segment["created_at"].isoformat()
        return road_segment
    