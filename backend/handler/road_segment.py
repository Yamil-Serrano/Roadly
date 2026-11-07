from dao.road_segment import Road_SegmentDAO, Road_Segment
from fastapi import HTTPException
from typing import Optional

class Road_SegmentHandler:
    def create_Road_Segment(self, new_Road_Seg: Road_Segment):
        dao = Road_SegmentDAO()
        # checking that kph e is not negative
        if new_Road_Seg.speed_limit_kph is not None and new_Road_Seg.speed_limit_kph < 0:
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")
        valid_geom = dao.validate_linestring(new_Road_Seg.geom)
        if not valid_geom:
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

        return dao.create_Road_Segment(new_Road_Seg)

    def get_road_seg(
        self,
        name: Optional[str] = None,
        min_speed_kph: Optional[int] = None,
        max_speed_kph: Optional[int] = None,
        bbox: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")
        if min_speed_kph is not None and min_speed_kph < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")
        if max_speed_kph is not None and max_speed_kph < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")
        if (
            min_speed_kph is not None
            and max_speed_kph is not None
            and min_speed_kph > max_speed_kph
        ):
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        if bbox:
            try:
                parts = list(map(float, bbox.split(",")))
                if len(parts) != 4:
                    raise ValueError
                min_lon, min_lat, max_lon, max_lat = parts

                if min_lon >= max_lon or min_lat >= max_lat:
                    raise ValueError
                if not (
                    -180 <= min_lon <= 180
                    and -90 <= min_lat <= 90
                    and -180 <= max_lon <= 180
                    and -90 <= max_lat <= 90
                ):
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        results = Road_SegmentDAO().get_road_seg(
            name=name,
            min_speed_kph=min_speed_kph,
            max_speed_kph=max_speed_kph,
            bbox=bbox,
            limit=limit,
            offset=offset,
        )
        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results),
        }

    def get_road_seg_by_id(self, road_id: int, bbox: Optional[str] = None):
        if road_id <= 0:
            raise HTTPException(status_code=404, detail="road_id does not exist.")
        result = Road_SegmentDAO().get_road_seg_by_id(road_id)
        if result is None:
            raise HTTPException(status_code=404, detail="road_id does not exist.")
        return result

    def road_seg_geojson(
        self,
        limit: int,
        offset: int,
        name: Optional[str] = None,
        min_speed_kph: Optional[int] = None,
        max_speed_kph: Optional[int] = None,
    ):
        if (
            min_speed_kph is not None
            and max_speed_kph is not None
            and min_speed_kph > max_speed_kph
        ):
            raise HTTPException(status_code=400, detail="Invalid or inconsistent filter values.")

        return Road_SegmentDAO().road_seg_geojson(
            limit=limit,
            offset=offset,
            name=name,
            min_speed_kph=min_speed_kph,
            max_speed_kph=max_speed_kph,
        )

    def update_road_seg(self, road_id: int, road_seg_update: dict):
        dao = Road_SegmentDAO()
        if dao.get_road_seg_by_id(road_id) is None:
            raise HTTPException(status_code=404, detail="road_id does not exist.")

        allowed_fields = {"name", "speed_limit_kph", "geom", "is_oneway", "direction"}
        if not road_seg_update or not road_seg_update.keys() <= allowed_fields:
            raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        if "speed_limit_kph" in road_seg_update and road_seg_update["speed_limit_kph"] < 0:
            raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        if "geom" in road_seg_update and not dao.validate_linestring(road_seg_update["geom"]):
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

        updated_road_seg = dao.update_road_seg(road_id, road_seg_update)
        if updated_road_seg is None:
            raise HTTPException(status_code=404, detail="road_id does not exist.")
        return updated_road_seg

    def delete_road_seg(self, road_id: int):
        if road_id <= 0:
            raise HTTPException(status_code=404, detail="road_id does not exist.")

        deleted = Road_SegmentDAO().delete_road_seg(road_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="road_id does not exist.")
        return {
            "message": "Road segment deleted successfully.",
            "road_id": road_id,
        }
    