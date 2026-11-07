from config.dbconfig import PG_DB_CONFIG, POOL_CONFIG
from datetime import datetime, timezone
import json
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool
import math


def _format_timestamp(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        value = datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat()


class Road_Segment(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1)
    speed_limit_kph: Optional[int] = Field(default=None, strict=True, ge=0)
    geom: dict
    is_oneway: Optional[bool] = None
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
            timezone('UTC', NOW()),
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
        road_segment["created_at"] = _format_timestamp(road_segment["created_at"])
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
            data["created_at"] = _format_timestamp(data["created_at"])
            result.append(data)

        return result

    @staticmethod
    def validate_linestring(geom: dict) -> bool:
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

    def get_road_seg_by_id(self, road_id: int) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        query = """
        SELECT road_id, name, speed_limit_kph, is_oneway, direction,
               ST_AsGeoJSON(geom) AS geom, created_at
        FROM road_segment
        WHERE road_id = %s
        """
        params = [road_id]

        cursor.execute(query, tuple(params))
        row = cursor.fetchone()
        cursor.close()
        self.pool.putconn(conn)

        if row is None:
            return None

        road_segment = dict(row)
        road_segment["geom"] = json.loads(road_segment["geom"]) if road_segment["geom"] else None
        road_segment["created_at"] = _format_timestamp(road_segment["created_at"])
        return road_segment
    def update_road_seg(self, road_id: int, road_seg_update: dict) -> Optional[dict]:
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        set_clauses = []
        params = []
        for field, value in road_seg_update.items():
            if field == "geom":
                set_clauses.append(
                    "geom = ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)"
                )
                params.append(json.dumps(value))
            else:
                set_clauses.append(f"{field} = %s")
                params.append(value)

        params.append(road_id)
        query = f"""
        UPDATE road_segment
        SET {", ".join(set_clauses)}
        WHERE road_id = %s
        RETURNING road_id, name, speed_limit_kph, is_oneway, direction,
                  ST_AsGeoJSON(geom) AS geom, created_at;
        """
        cursor.execute(query, tuple(params))
        row = cursor.fetchone()
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)

        if row is None:
            return None

        road_segment = dict(row)
        road_segment["geom"] = json.loads(road_segment["geom"]) if road_segment["geom"] else None
        road_segment["created_at"] = _format_timestamp(road_segment["created_at"])
        return road_segment

    def delete_road_seg(self, road_id: int) -> bool:
        conn = self.pool.getconn()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM road_segment WHERE road_id = %s",
            (road_id,),
        )
        deleted = cursor.rowcount > 0
        conn.commit()
        cursor.close()
        self.pool.putconn(conn)
        return deleted

    def road_seg_geojson(
        self,
        limit: int,
        offset: int,
        name: Optional[str] = None,
        min_speed_kph: Optional[int] = None,
        max_speed_kph: Optional[int] = None,
    ) -> dict:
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

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        conn = self.pool.getconn()
        cursor = conn.cursor(cursor_factory=DictCursor)

        cursor.execute(
            "SELECT COUNT(*) FROM road_segment" + where_clause,
            tuple(params),
        )
        count = cursor.fetchone()[0]

        query = """
        SELECT road_id, name, speed_limit_kph, is_oneway, direction,
               ST_AsGeoJSON(geom) AS geom,
               COALESCE(created_at, timezone('UTC', NOW())) AS created_at
        FROM road_segment
        """ + where_clause + " ORDER BY road_id LIMIT %s OFFSET %s"
        cursor.execute(query, tuple(params + [limit, offset]))
        rows = cursor.fetchall()
        cursor.close()
        self.pool.putconn(conn)

        features = []
        for row in rows:
            segment = dict(row)
            created_at = segment["created_at"]
            properties = {
                "road_id": segment["road_id"],
                "name": segment["name"],
                "speed_limit_kph": segment["speed_limit_kph"],
                "is_oneway": segment["is_oneway"],
                "direction": segment["direction"],
                "created_at": _format_timestamp(created_at),
            }
            features.append({
                "type": "Feature",
                "geometry": json.loads(segment["geom"]) if segment["geom"] else None,
                "properties": properties,
            })

        return {
            "type": "FeatureCollection",
            "count": count,
            "limit": limit,
            "offset": offset,
            "features": features,
        }