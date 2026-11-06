from dao.vehicle import VehicleDAO, Vehicle
from fastapi import HTTPException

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
        vehicle_id = dao.create_vehicle(new_vehicle)
        return {"vehicle_id": vehicle_id}

    def get_vehicles(self, plate_number: str = None, vehicle_status_id: str = None, limit: int = 20, offset: int = 0):
        dao = VehicleDAO()
        vehicles = dao.get_vehicles(plate_number=plate_number, vehicle_status_id=vehicle_status_id, limit=limit, offset=offset)
        return vehicles
    def get_vehicle_by_id(self, vehicle_id: int):
        dao = VehicleDAO()
        result= dao.get_vehicle_by_id(vehicle_id)
        if result is None:
            raise HTTPException(vehicle_status_id_code=404, detail="vehicle_id does not exist.")
        return result
    def update_vehicle(self, vehicle_id: int, updated_vehicle: Vehicle):
        dao = VehicleDAO()
        result = dao.update_vehicle(vehicle_id, updated_vehicle)
        if result is None:
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")
        if result == -1:
            raise HTTPException(status_code=400, detail="Malformed JSON oe empty payload")
        return {"message": "Vehicle updated successfully."}