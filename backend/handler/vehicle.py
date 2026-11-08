from dao.vehicle import VehicleDAO, Vehicle, VehicleUpdate
from fastapi import HTTPException
from fastapi.responses import Response

class VehicleHandler:
    def create_vehicle(self, new_vehicle: Vehicle):
        dao = VehicleDAO()
        vehicle_type_exists, vehicle_status_exists = dao.foreign_key_exists(
            new_vehicle.vehicle_type_id,
            new_vehicle.vehicle_status_id,
        )
        if not vehicle_type_exists or not vehicle_status_exists:
            raise HTTPException(
                status_code=404,
                detail= "Referenced vehicle_type_id or vehicle_status_id does not exist",
            )
        if dao.distinct_plate_numbers(new_vehicle.plate_number):
            raise HTTPException(
                status_code=409,
                detail="Plate number already exists.",
            )
        return dao.create_vehicle(new_vehicle)

    def get_vehicles(
        self,
        plate_number: str = None,
        status: str = None,
        *,
        limit: int,
        offset: int,
    ):
        if limit < 0 or offset < 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid query parameter values.",
            )

        if status is not None:
            status = status.strip().lower()
            if status not in {"active", "inactive", "1", "2"}:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid query parameter values.",
                )

        dao = VehicleDAO()
        vehicles = dao.get_vehicles(plate_number=plate_number, status=status, limit=limit, offset=offset)
        return {
            "items": vehicles,
            "limit": limit,
            "offset": offset,
            "count": len(vehicles),
        }
    def get_vehicle_by_id(self, vehicle_id: int):
        if vehicle_id <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid vehicle_id.",
            )
        dao = VehicleDAO()
        result= dao.get_vehicle_by_id(vehicle_id)
        if result is None:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
        return result

    def get_vehicle_current_location(self, vehicle_id: int):
        if vehicle_id <= 0:
            raise HTTPException(status_code=400, detail="vehicle_id is not a positive integer.")

        result = VehicleDAO().get_vehicle_current_location(vehicle_id)
        if result is None:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
        if result["last_ping_id"] is None:
            return Response(status_code=204)
        result.pop("last_ping_id")
        return result

    def update_vehicle(self, vehicle_id: int, updated_vehicle: VehicleUpdate):
        if vehicle_id <= 0 or updated_vehicle is None:
            raise HTTPException(
                status_code=400,
                detail="Malformed JSON or empty payload.",
            )

        updates = updated_vehicle.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(status_code=400, detail="Vehicle update payload is empty.")
        if any(
            field in updates and updates[field] is None
            for field in ("vehicle_type_id", "vehicle_status_id", "plate_number", "year")
        ):
            raise HTTPException(status_code=400, detail="Invalid vehicle update payload.")

        dao = VehicleDAO()
        existing_vehicle = dao.get_vehicle_by_id(vehicle_id)
        if existing_vehicle is None:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")

        if "vehicle_type_id" in updates or "vehicle_status_id" in updates:
            vehicle_type_exists, vehicle_status_exists = dao.foreign_key_exists(
                updates.get("vehicle_type_id", existing_vehicle["vehicle_type_id"]),
                updates.get("vehicle_status_id", existing_vehicle["vehicle_status_id"]),
            )
            if not vehicle_type_exists or not vehicle_status_exists:
                raise HTTPException(
                    status_code=404,
                    detail="vehicle_id or referenced foreign key does not exist.",
                )

        if "plate_number" in updates and dao.distinct_plate_numbers(
            updates["plate_number"],
            exclude_vehicle_id=vehicle_id,
        ):
            raise HTTPException(
                status_code=409,
                detail="Updated plate_number conflicts with another vehicle.",
            )

        result = dao.update_vehicle(vehicle_id, updates)
        if result is None:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
        return result
    def delete_vehicle(self, vehicle_id: int):
        dao = VehicleDAO()
        if dao.vehicle_has_references(vehicle_id):
            raise HTTPException(
                status_code=409,
                detail="Deletion is blocked by business rules /foreign key constraints.",
            )

        result = dao.delete_vehicle(vehicle_id)
        if not result:
            raise HTTPException(
                status_code=404,
                detail="vehicle_id does not exist.",
            )
        return {"message": "Vehicle deleted successfully.", "vehicle_id": vehicle_id}
