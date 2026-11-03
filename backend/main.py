from fastapi import FastAPI, Query, Body
from typing import Optional
from handler.parking_area import ParkingAreaHandler
from dao.parking_area import ParkingArea
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

app = FastAPI()

# intercept an 422 error and convert them in 400
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Malformed geometry or invalid JSON."},
    )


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
# -------------------------------------------------------------------------------------------------------