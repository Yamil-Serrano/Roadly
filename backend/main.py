from typing import Optional
from fastapi import FastAPI, Request
from fastapi import FastAPI, Query, Body

from fastapi.responses import JSONResponse, Response
from fastapi.exceptions import RequestValidationError

from handler.vehicle import VehicleHandler
from dao.vehicle import Vehicle, VehicleUpdate

from handler.road_segment import Road_SegmentHandler
from dao.road_segment import Road_Segment

from handler.parking_area import ParkingAreaHandler
from dao.parking_area import ParkingArea

from handler.location_ping import LocationPingHandler
from dao.location_ping import LocationPing

from handler.trip import TripHandler
from dao.trip import Trip

from handler.driver import DriverHandler
from dao.driver import Driver

from handler.vehicle_assignment import VehicleAssignmentHandler
from dao.vehicle_assignment import VehicleAssignment

from handler.user import UserHandler
from dao.user import User

app = FastAPI()

# GLOBAL EXCEPTION HANDLER
# The professor spec requires 400 Bad Request for malformed JSON in specific
# endpoints (Parking Area and Location Ping). However, other endpoints might 
# require the default 422 Unprocessable Entity.
# Guys if your table requires a 422 for validation errors, add your route prefix
# to the elif block below. Otherwise, it will default to 400.

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    
    if request.url.path == "/api/v1/road-segments/geojson":
        return JSONResponse(status_code=422, content={"detail": exc.errors()})

    # 1. Endpoints that REQUIRE a 400 Bad Request for malformed JSON
    if request.url.path.startswith("/api/v1/parking-areas") or \
        request.url.path.startswith("/api/v1/road-segments") or \
       request.url.path.startswith("/api/v1/location-pings"):
        return JSONResponse(
            status_code=400,
            content={"detail": "Malformed geometry or invalid JSON."},
        )
    if request.url.path.startswith("/api/v1/vehicles"):
        if request.method in {"POST", "PUT"}:
            return JSONResponse(
                status_code=400,
                content={"detail": "Malformed JSON or empty payload."},
            )
        return JSONResponse(
            status_code=400,
            content={"detail": "Invalid query parameter values."},
        )
    
    # Endpoints that REQUIRE a 422 Unprocessable Entity (Validation failed)
    # Add here
    if request.url.path == "/api/v1/drivers" and request.method == "POST":
        if any(
            e["type"] in ("missing", "string_type")
            and len(e["loc"]) > 1
            and e["loc"][0] == "body"
            for e in exc.errors()
        ):
            return JSONResponse(
                status_code=422,
                content={"detail": "A required field is null or invalid."},
            )
    # Fallback for any other route (defaults to 400 as per general instructions 
    # but can be changed to another thing if needed)
    return JSONResponse(
        status_code=400,
        content={"detail": "Malformed JSON or invalid payload shape."},
    )
# ----------------------------------------------- vehicle endpoints ---------------------------------------------
vehicle_handler = VehicleHandler()
@app.post("/api/v1/vehicles", status_code=201)
def create_vehicle(new_vehicle: Vehicle):
    return vehicle_handler.create_vehicle(new_vehicle)

@app.get("/api/v1/vehicles")
def get_vehicles(
    plate_number: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(20),
    offset: int = Query(0),
):
    return vehicle_handler.get_vehicles(plate_number=plate_number, status=status, limit=limit, offset=offset)

@app.get("/api/v1/vehicles/{vehicle_id}")
def get_vehicle_by_id(vehicle_id: int):
    return vehicle_handler.get_vehicle_by_id(vehicle_id)

@app.get("/api/v1/vehicles/{vehicle_id}/current-location")
def get_vehicle_current_location(vehicle_id: int):
    return vehicle_handler.get_vehicle_current_location(vehicle_id)

@app.put("/api/v1/vehicles/{vehicle_id}")
def update_vehicle(vehicle_id: int, updated_vehicle: VehicleUpdate):
    return vehicle_handler.update_vehicle(vehicle_id, updated_vehicle)

@app.delete("/api/v1/vehicles/{vehicle_id}")
def delete_vehicle(vehicle_id: int):
    return vehicle_handler.delete_vehicle(vehicle_id)

# ---------------------------------------- Road Segments endpoints ----------------------------------------
RoadSeg_handler = Road_SegmentHandler()
@app.post("/api/v1/road-segments", status_code=201)
def create_Road_Segment(new_Road_Segment: Road_Segment):
    return RoadSeg_handler.create_Road_Segment(new_Road_Segment)

@app.get("/api/v1/road-segments")
def get_road_segments(
    name: Optional[str] = Query(None),
    min_speed_kph: Optional[int] = Query(None),
    max_speed_kph: Optional[int] = Query(None),
    bbox: Optional[str] = Query(None),
    limit: int = Query(20),
    offset: int = Query(0),
):
    return RoadSeg_handler.get_road_seg(
        name, min_speed_kph, max_speed_kph, bbox, limit, offset
    )



@app.get("/api/v1/road-segments/geojson")
def get_road_segments_geojson(
    limit: int = Query(20, ge=0),
    offset: int = Query(0, ge=0),
    name: Optional[str] = Query(None),
    min_speed_kph: Optional[int] = Query(None, ge=0),
    max_speed_kph: Optional[int] = Query(None, ge=0),
):
    feature_collection = RoadSeg_handler.road_seg_geojson(
        limit=limit,
        offset=offset,
        name=name,
        min_speed_kph=min_speed_kph,
        max_speed_kph=max_speed_kph,
    )
    return JSONResponse(
        content=feature_collection,
        media_type="application/geo+json",
    )

@app.get("/api/v1/road-segments/{road_id}")
def get_road_segment_by_id(
    road_id: int,
):
    return RoadSeg_handler.get_road_seg_by_id(road_id)

@app.put("/api/v1/road-segments/{road_id}")
def update_road_segment(road_id: int, road_seg_update: dict = Body(...)):
    return RoadSeg_handler.update_road_seg(road_id, road_seg_update)

@app.delete("/api/v1/road-segments/{road_id}")
def delete_road_segment(road_id: int):
    return RoadSeg_handler.delete_road_seg(road_id)

# ---------------------------------------- parking area endpoints ----------------------------------------
parking_handler = ParkingAreaHandler()

@app.post("/api/v1/parking-areas", status_code=201)
def create_parking_area(new_area: ParkingArea):
    return parking_handler.create_parking_area(new_area)

@app.get("/api/v1/parking-areas")
def get_parking_areas(
    name: Optional[str] = Query(None),
    bbox: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return parking_handler.get_parking_areas(name, bbox, limit, offset)

@app.get("/api/v1/parking-areas/geojson")
def get_parking_areas_geojson(
    name: Optional[str] = Query(None),
    bbox: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return parking_handler.get_parking_areas_geojson(name, bbox, limit, offset)

@app.get("/api/v1/parking-areas/{parking_area_id}")
def get_parking_area(parking_area_id: int):
    return parking_handler.get_parking_area_by_id(parking_area_id)

@app.put("/api/v1/parking-areas/{parking_area_id}")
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

@app.get("/api/v1/location-pings/daily-counts")
def get_daily_ping_counts():
    return location_ping_handler.get_daily_ping_counts()

@app.get("/api/v1/location-pings/latest")
def get_latest_pings(
    bbox: Optional[str] = Query(None),
):
    return location_ping_handler.get_latest_pings(bbox)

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

#----------------------------------------------- trip endpoints ---------------------------------------------
trip_handler = TripHandler()

@app.post("/api/v1/trips", status_code=201)
def create_trip(new_trip: Trip):
    return trip_handler.create_trip(new_trip)

@app.get("/api/v1/trips/{trip_id}")
def get_trip_by_id(trip_id: int):
    return trip_handler.get_trip_by_id(trip_id)

@app.get("/api/v1/trips")
def get_trips(
    vehicle_id: Optional[int] = Query(None),
    from_ts: Optional[str] = Query(None),
    to_ts: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return trip_handler.get_trips(vehicle_id, from_ts, to_ts, limit, offset)

@app.put("/api/v1/trips/{trip_id}")
def update_trip(trip_id: int, trip_update: dict = Body(...)):
    return trip_handler.update_trip(trip_id, trip_update)

@app.delete("/api/v1/trips/{trip_id}")
def delete_trip(trip_id: int):
    return trip_handler.delete_trip(trip_id)

@app.get("/api/v1/vehicles/{vehicle_id}/trips")
def get_vehicle_trips(
    vehicle_id: int,
    limit: int = 20,
    offset: int = 0,
    from_ts: Optional[str] = None,
    to_ts: Optional[str] = None
):
    return trip_handler.get_vehicle_trips(vehicle_id, limit, offset, from_ts, to_ts)
#----------------------------------------------- driver endpoints ---------------------------------------------

driver_handler = DriverHandler()


@app.post("/api/v1/drivers", status_code=201)
def create_driver(new_driver: Driver):
    return driver_handler.create_driver(new_driver)


@app.get("/api/v1/drivers")
def get_drivers(
    name: Optional[str] = Query(None),
    license_number: Optional[str] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return driver_handler.get_drivers(
        name, license_number, limit, offset
    )


@app.get("/api/v1/drivers/{driver_id}")
def get_driver_by_id(driver_id: int):
    return driver_handler.get_driver_by_id(driver_id)


@app.put("/api/v1/drivers/{driver_id}")
def update_driver(driver_id: int, driver_update: dict = Body(...)):
    return driver_handler.update_driver(driver_id, driver_update)


@app.delete("/api/v1/drivers/{driver_id}")
def delete_driver(driver_id: int):
    return driver_handler.delete_driver(driver_id)

# ---------------------------------------- vehicle assignment endpoints ----------------------------------------

assignment_handler = VehicleAssignmentHandler()


@app.post("/api/v1/vehicle-assignments", status_code=201)
def create_assignment(new_assignment: VehicleAssignment):
    return assignment_handler.create_assignment(new_assignment)


@app.get("/api/v1/vehicle-assignments")
def get_assignments(
    vehicle_id: Optional[int] = Query(None),
    driver_id: Optional[int] = Query(None),
    active: Optional[bool] = Query(None),
    limit: int = 20,
    offset: int = 0
):
    return assignment_handler.get_assignments(
        vehicle_id, driver_id, active, limit, offset
    )


@app.get("/api/v1/vehicle-assignments/{assignment_id}")
def get_assignment_by_id(assignment_id: int):
    return assignment_handler.get_assignment_by_id(assignment_id)


@app.put("/api/v1/vehicle-assignments/{assignment_id}")
def update_assignment(assignment_id: int, assignment_update: dict = Body(...)):
    return assignment_handler.update_assignment(
        assignment_id, assignment_update
    )


@app.delete("/api/v1/vehicle-assignments/{assignment_id}")
def delete_assignment(assignment_id: int):
    return assignment_handler.delete_assignment(assignment_id)

# ----------------------------------------------- user endpoints ---------------------------------------------

user_handler = UserHandler()


@app.post("/api/v1/signup", status_code=201)
def signup(credentials: User):
    return user_handler.signup(credentials.email, credentials.password)


@app.post("/api/v1/login")
def login(credentials: User):
    return user_handler.login(credentials.email, credentials.password)
