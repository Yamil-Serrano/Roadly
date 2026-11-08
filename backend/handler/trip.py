from dao.trip import TripDAO, Trip
from fastapi import HTTPException
from datetime import datetime

class TripHandler:
    def create_trip(self, new_trip: Trip):
        # checking that distance is not negative
        if new_trip.distance_km is not None:
            try:
                distance_val = float(new_trip.distance_km)
                if distance_val < 0:
                    raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")
            except (ValueError, TypeError):
                raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

        # checking that end_ts > start_ts
        try:
            start_dt = datetime.fromisoformat(new_trip.start_ts.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(new_trip.end_ts.replace('Z', '+00:00'))
            if end_dt <= start_dt:
                raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

        dao = TripDAO()
        try:
            trip_id = dao.create_trip(new_trip)
            return dao.get_trip_by_id(trip_id)
        except Exception as e:
            print(f"Error en DB: {e}")
            if "foreign key constraint" in str(e).lower():
                raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
            raise HTTPException(status_code=400, detail="Malformed geometry or invalid JSON.")

    def get_trip_by_id(self, trip_id: int):
        dao = TripDAO()
        result = dao.get_trip_by_id(trip_id)
        if result is None:
            raise HTTPException(status_code=404, detail="trip_id does not exist.")
        return result

    def get_trips(self, vehicle_id: int = None, from_ts: str = None, to_ts: str = None, limit: int = 20, offset: int = 0):
        # check if vehicle is positive
        if vehicle_id is not None and vehicle_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        # check if limit and offset are positive
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")
            
        # validate dates and order of the dates to be logical
        from_dt = None
        to_dt = None
        try:
            if from_ts:
                from_dt = datetime.fromisoformat(from_ts.replace('Z', '+00:00'))
            if to_ts:
                to_dt = datetime.fromisoformat(to_ts.replace('Z', '+00:00'))
            
            if from_dt and to_dt and from_dt > to_dt:
                raise HTTPException(status_code=400, detail="Invalid query parameter values.")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = TripDAO()
        results = dao.get_trips(vehicle_id, from_ts, to_ts, limit, offset)
        
        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }

    def update_trip(self, trip_id: int, trip_update: dict):
        dao = TripDAO()
        
        # verify that the trip exists (404)
        existing_trip = dao.get_trip_by_id(trip_id)
        if existing_trip is None:
            raise HTTPException(status_code=404, detail="trip_id or referenced vehicle_id does not exist.")

        # validate that atleast one field is being updated (400)
        allowed_fields = ["vehicle_id", "start_ts", "end_ts", "start_geom", "end_geom", "distance_km"]
        if not any(k in trip_update for k in allowed_fields):
            raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        # validate that vehicle_id exists if being updated (404)
        if "vehicle_id" in trip_update and trip_update["vehicle_id"] is not None:
            conn = dao.pool.getconn()
            cursor = conn.cursor()
            cursor.execute("SELECT vehicle_id FROM vehicle WHERE vehicle_id = %s", (trip_update["vehicle_id"],))
            existe = cursor.fetchone()
            cursor.close()
            dao.pool.putconn(conn)
            if not existe:
                raise HTTPException(status_code=404, detail="trip_id or referenced vehicle_id does not exist.")

        # validating that distance is not negative (400)
        if "distance_km" in trip_update and trip_update["distance_km"] is not None:
            try:
                # we try to convert it to a float, if it fails, we raise an error (422)
                distance_val = float(trip_update["distance_km"])
                if distance_val < 0:
                    raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
            except ValueError:
                # catch the error if the conversion fails and raise a 422 error
                raise HTTPException(status_code=422, detail="Validation failed.")

        # check the logic of the timestamps if they are being updated (400)
        # if both timestamps are being updated, check that end_ts > start_ts
        # if only one timestamp is being updated, check that it is consistent with the existing timestamp
        try:
            start_str = trip_update.get("start_ts", existing_trip["start_ts"])
            end_str = trip_update.get("end_ts", existing_trip["end_ts"])
            
            # formating to compare
            start_dt = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
            
            if end_dt <= start_dt:
                raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")

        result = dao.update_trip(trip_id, trip_update)
        if not result:
             raise HTTPException(status_code=400, detail="Malformed JSON or empty patch payload.")
        
        return dao.get_trip_by_id(trip_id)

    def delete_trip(self, trip_id: int):
        dao = TripDAO()
        result = dao.delete_trip(trip_id)
        if not result:
            raise HTTPException(status_code=404, detail="trip_id does not exist.")
        return {"message": "Trip deleted successfully.", "trip_id": trip_id}

    def get_vehicle_trips(self, vehicle_id: int, limit: int = 20, offset: int = 0, from_ts: str = None, to_ts: str = None):
        # validating limit and offset to be positive
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameters.")
            
        # validating times and logical order of the times
        from_dt = None
        to_dt = None
        try:
            if from_ts:
                from_dt = datetime.fromisoformat(from_ts.replace('Z', '+00:00'))
            if to_ts:
                to_dt = datetime.fromisoformat(to_ts.replace('Z', '+00:00'))
            
            if from_dt and to_dt and from_dt > to_dt:
                raise HTTPException(status_code=400, detail="Invalid query parameters.")
        except ValueError:
            # if time format is invalid, raise 400
            raise HTTPException(status_code=400, detail="Invalid query parameters.")

        dao = TripDAO()
        
        # check vehicle exists (404)
        conn = dao.pool.getconn()
        cursor = conn.cursor()
        cursor.execute("SELECT vehicle_id FROM vehicle WHERE vehicle_id = %s", (vehicle_id,))
        existe = cursor.fetchone()
        cursor.close()
        dao.pool.putconn(conn)
        if not existe:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")

        results = dao.get_vehicle_trips(vehicle_id, from_ts, to_ts, limit, offset)
        
        return {
            "vehicle_id": vehicle_id,
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }