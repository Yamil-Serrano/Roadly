from typing import Optional
from fastapi import FastAPI, Request
from fastapi import FastAPI, Query, Body
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from handler.vehicle import VehicleHandler
from dao.vehicle import Vehicle

from handler.parking_area import ParkingAreaHandler
from dao.parking_area import ParkingArea

from handler.location_ping import LocationPingHandler
from dao.location_ping import LocationPing



app = FastAPI()

# intercept an 422 error and convert them in 400
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Malformed geometry or invalid JSON."},
    )

# ---------------------------------------- Vehicle endpoints ----------------------------------------
vehicle_handler = VehicleHandler()
@app.post("/api/v1/vehicles")
def create_vehicle(new_vehicle: Vehicle):
    return vehicle_handler.create_vehicle(new_vehicle)

# ---------------------------------------- parking area endpoints ----------------------------------------
parking_handler = ParkingAreaHandler()

@app.post("/api/v1/parking-areas", status_code=201)
def create_parking_area(new_area: ParkingArea):
    return parking_handler.create_parking_area(new_area)

@app.get("/api/v1/parking-areas")
def get_parking_areas(
    bbox: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return parking_handler.get_parking_areas(bbox, limit, offset)

@app.get("/api/v1/parking-areas/{parking_area_id}")
def get_parking_area(parking_area_id: int):
    return parking_handler.get_parking_area_by_id(parking_area_id)

@app.patch("/api/v1/parking-areas/{parking_area_id}")
def update_parking_area(parking_area_id: int, area_update: dict = Body(...)):
    return parking_handler.update_parking_area(parking_area_id, area_update)

@app.delete("/api/v1/parking-areas/{parking_area_id}")
def delete_parking_area(parking_area_id: int):
    return parking_handler.delete_parking_area(parking_area_id)

# ----------------------------------------------- location ping endpoints ---------------------------------------------
location_ping_handler = LocationPingHandler()

@app.post("/api/v1/location-pings", status_code=201)
def create_location_ping(new_ping: LocationPing):
    return location_ping_handler.create_location_ping(new_ping)

@app.get("/api/v1/location-pings")
def get_location_pings(
    vehicle_id: Optional[int] = Query(None),
    from_ts: Optional[str] = Query(None),
    to_ts: Optional[str] = Query(None),
    bbox: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return location_ping_handler.get_location_pings(vehicle_id, from_ts, to_ts, bbox, limit, offset)

@app.get("/api/v1/location-pings/{ping_id}")
def get_location_ping_by_id(ping_id: int):
    return location_ping_handler.get_location_ping_by_id(ping_id)

@app.put("/api/v1/location-pings/{ping_id}")
def update_location_ping(ping_id: int, ping_update: dict):
    return location_ping_handler.update_location_ping(ping_id, ping_update)

@app.delete("/api/v1/location-pings/{ping_id}")
def delete_location_ping(ping_id: int):
    return location_ping_handler.delete_location_ping(ping_id)

@app.get("/api/v1/vehicles/{vehicle_id}/pings")
def get_vehicle_pings_specific(
    vehicle_id: int,
    limit: int = 20,
    offset: int = 0,
    from_ts: Optional[str] = None,
    to_ts: Optional[str] = None
):
    return location_ping_handler.get_vehicle_pings(vehicle_id, limit, offset, from_ts, to_ts)