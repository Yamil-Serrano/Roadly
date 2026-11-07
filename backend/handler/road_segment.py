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
            raise HTTPException(status_code=400, detail="limit and offset must be non-negative integers.")
        if min_speed_kph is not None and min_speed_kph < 0:
            raise HTTPException(status_code=400, detail="Invalid speed range.")
        if max_speed_kph is not None and max_speed_kph < 0:
            raise HTTPException(status_code=400, detail="Invalid speed range.")
        if (
            min_speed_kph is not None
            and max_speed_kph is not None
            and min_speed_kph > max_speed_kph
        ):
            raise HTTPException(status_code=400, detail="Invalid speed range.")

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
            raise HTTPException(status_code=400, detail="road_id does not exist.")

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

        result = Road_SegmentDAO().get_road_seg_by_id(road_id, bbox)
        if result is None:
            raise HTTPException(status_code=404, detail="road_id does not exist.")
        return result
    