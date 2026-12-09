from dao.parking_area import ParkingAreaDAO, ParkingArea
from fastapi import HTTPException

class ParkingAreaHandler:
    def create_parking_area(self, new_area: ParkingArea):
        #validate capacity is non-negative if provided
        if new_area.capacity is not None and new_area.capacity < 0:
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")
        dao = ParkingAreaDAO()
        try:
            area_id = dao.create_parking_area(new_area)
            new_area.parking_area_id = area_id
            return dao.get_parking_area_by_id(area_id)
        except Exception as e:
            print(f"DB Error: {e}")
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

    def get_parking_area_by_id(self, parking_area_id: int):
        dao = ParkingAreaDAO()
        result = dao.get_parking_area_by_id(parking_area_id)
        if result is None:
            raise HTTPException(status_code=404, detail="parking_area_id does not exist.")
        return result

    def get_parking_areas(self, name: str = None, bbox: str = None, limit: int = 20, offset: int = 0):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="limit and offset must be non-negative integers.")
        
        if bbox:
            try:
                parts = list(map(float, bbox.split(",")))
                if len(parts) != 4:
                    raise ValueError
                min_lon, min_lat, max_lon, max_lat = parts
                if (min_lon >= max_lon or min_lat >= max_lat) or (min_lon < -180 or max_lon > 180 or min_lat < -90 or max_lat > 90):
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = ParkingAreaDAO()
        results = dao.get_parking_areas(name, bbox, limit, offset)
        
        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }
    def get_parking_areas_geojson(self, name: str = None, bbox: str = None, limit: int = 20, offset: int = 0):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="limit and offset must be non-negative integers.")

        if bbox:
            try:
                parts = list(map(float, bbox.split(",")))
                if len(parts) != 4:
                    raise ValueError
                min_lon, min_lat, max_lon, max_lat = parts
                if (min_lon >= max_lon or min_lat >= max_lat) or (min_lon < -180 or max_lon > 180 or min_lat < -90 or max_lat > 90):
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = ParkingAreaDAO()
        results = dao.get_parking_areas_geojson(name, bbox, limit, offset)

        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }        

    def update_parking_area(self, parking_area_id: int, area_update: dict):
        dao = ParkingAreaDAO()
        if dao.get_parking_area_by_id(parking_area_id) is None:
            raise HTTPException(status_code=404, detail="parking_area_id does not exist.")
        
        allowed_fields = ["name", "capacity", "geom"]
        if not any(k in area_update for k in allowed_fields):
            raise HTTPException(status_code=400, detail="At least one updatable field must be present.")

        if "capacity" in area_update and area_update["capacity"] is not None:
            try:
                capacity_val = int(area_update["capacity"])
                if capacity_val < 0:
                    raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
            except ValueError:
                raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        result = dao.update_parking_area(parking_area_id, area_update)
        if not result:
             raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
        
        return dao.get_parking_area_by_id(parking_area_id)

    def delete_parking_area(self, parking_area_id: int):
        dao = ParkingAreaDAO()
        result = dao.delete_parking_area(parking_area_id)
        if not result:
            raise HTTPException(status_code=404, detail="parking_area_id does not exist.")
        return {"message": "Parking area deleted successfully.", "parking_area_id": parking_area_id}