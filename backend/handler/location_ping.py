from dao.location_ping import LocationPingDAO, LocationPing
from fastapi import HTTPException

class LocationPingHandler:
    def create_location_ping(self, new_ping: LocationPing):
        if new_ping.speed_kph is not None and new_ping.speed_kph < 0:
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")
        if new_ping.heading_deg is not None and (new_ping.heading_deg < 0 or new_ping.heading_deg >= 360):
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

        dao = LocationPingDAO()
        try:
            ping_id = dao.create_location_ping(new_ping)
            
            return {
                "ping_id": ping_id,
                "vehicle_id": new_ping.vehicle_id,
                "ts": new_ping.ts,
                "geom": new_ping.geom,
                "speed_kph": new_ping.speed_kph,
                "heading_deg": new_ping.heading_deg
            }
        except Exception as e:
            print(f"Error en DB: {e}")
            if "foreign key constraint" in str(e).lower():
                raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

    def get_location_pings(self, vehicle_id: int = None, from_ts: str = None, to_ts: str = None, bbox: str = None, limit: int = 20, offset: int = 0):
        if vehicle_id is not None and vehicle_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")
            
        if bbox:
            try:
                parts = list(map(float, bbox.split(",")))
                if len(parts) != 4:
                    raise ValueError
                min_lon, min_lat, max_lon, max_lat = parts
                
                if min_lon >= max_lon or min_lat >= max_lat:
                    raise ValueError
                if not (-180 <= min_lon <= 180 and -90 <= min_lat <= 90 and -180 <= max_lon <= 180 and -90 <= max_lat <= 90):
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = LocationPingDAO()
     
        # Note we dont check if the vehicle_id exists in the database here, as per the professor instructions. 
        # We only return 200 or 400 based on the query parameters.

        results = dao.get_location_pings(vehicle_id, from_ts, to_ts, bbox, limit, offset)
        
        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }

    def get_daily_ping_counts(self):
        dao = LocationPingDAO()
        results = dao.get_daily_ping_counts()
        return {
            "items": results,
            "count": len(results)
        }

    def get_location_ping_by_id(self, ping_id: int):
        dao = LocationPingDAO()
        result = dao.get_location_ping_by_id(ping_id)
        if result is None:
            raise HTTPException(status_code=404, detail="ping_id does not exist.")
        return result

    def update_location_ping(self, ping_id: int, ping_update: dict):
        dao = LocationPingDAO()
        
        if dao.get_location_ping_by_id(ping_id) is None:
            raise HTTPException(status_code=404, detail="ping_id or referenced vehicle_id does not exist.")

        # Validations for the update fields, validate that the vehicle exists 
        if "vehicle_id" in ping_update and ping_update["vehicle_id"] is not None:
            conn = dao.pool.getconn()
            cursor = conn.cursor()
            cursor.execute("SELECT vehicle_id FROM vehicle WHERE vehicle_id = %s", (ping_update["vehicle_id"],))
            existe = cursor.fetchone()
            cursor.close()
            dao.pool.putconn(conn)
            if not existe:
                raise HTTPException(status_code=404, detail="ping_id or referenced vehicle_id does not exist.")

        if "speed_kph" in ping_update and ping_update["speed_kph"] is not None:
            try:
                speed_val = float(ping_update["speed_kph"])
                if speed_val < 0:
                    raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
            except (ValueError, TypeError):
                raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
                
        if "heading_deg" in ping_update and ping_update["heading_deg"] is not None:
            try:
                heading_val = float(ping_update["heading_deg"])
                if heading_val < 0 or heading_val >= 360:
                    raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
            except (ValueError, TypeError):
                raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        allowed_fields = ["vehicle_id", "geom", "speed_kph", "heading_deg"]
        if not any(k in ping_update for k in allowed_fields):
            raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        result = dao.update_location_ping(ping_id, ping_update)
        if not result:
             raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
        
        return dao.get_location_ping_by_id(ping_id)

    def get_vehicle_pings(self, vehicle_id: int, limit: int = 20, offset: int = 0, from_ts: str = None, to_ts: str = None):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameters.")
            
        dao = LocationPingDAO()
        
        # validate that vehicle exists (404)
        conn = dao.pool.getconn()
        cursor = conn.cursor()
        cursor.execute("SELECT vehicle_id FROM vehicle WHERE vehicle_id = %s", (vehicle_id,))
        existe = cursor.fetchone()
        cursor.close()
        dao.pool.putconn(conn)
        if not existe:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")

        results = dao.get_vehicle_pings(vehicle_id, from_ts, to_ts, limit, offset)
        
        return {
            "vehicle_id": vehicle_id,
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }

    def delete_location_ping(self, ping_id: int):
        dao = LocationPingDAO()
        result = dao.delete_location_ping(ping_id)
        if not result:
            raise HTTPException(status_code=404, detail="ping_id does not exist.")
        return {"message": "Location ping deleted successfully.", "ping_id": ping_id}

    def get_latest_pings(self, bbox: str = None):
        if bbox:
            try:
                parts = list(map(float, bbox.split(",")))
                if len(parts) != 4:
                    raise ValueError
                min_lon, min_lat, max_lon, max_lat = parts

                if min_lon >= max_lon or min_lat >= max_lat:
                    raise ValueError
                if not (-180 <= min_lon <= 180 and -90 <= min_lat <= 90 and -180 <= max_lon <= 180 and -90 <= max_lat <= 90):
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = LocationPingDAO()
        results = dao.get_latest_pings(bbox)

        return {
            "items": results,
            "count": len(results)
        }