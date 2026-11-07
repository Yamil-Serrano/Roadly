
import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from psycopg2.errors import ForeignKeyViolation

from dao.vehicle_assignment import VehicleAssignment, VehicleAssignmentDAO


RFC3339_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})"
)


def parse_timestamp(value: str) -> datetime:
    if not isinstance(value, str) or not RFC3339_PATTERN.fullmatch(value):
        raise HTTPException(status_code=422, detail="Invalid assignment timestamp.")

    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid assignment timestamp.")


class VehicleAssignmentHandler:

    def create_assignment(self, new_assignment: VehicleAssignment):
        if new_assignment.vehicle_id <= 0 or new_assignment.driver_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid payload shape.")

        start = parse_timestamp(new_assignment.assigned_from)

        if new_assignment.assigned_to is not None:
            end = parse_timestamp(new_assignment.assigned_to)

            if end <= start:
                raise HTTPException(status_code=422, detail="Invalid assignment time interval.")

            new_assignment.assigned_to = end.isoformat().replace("+00:00", "Z")

        new_assignment.assigned_from = start.isoformat().replace("+00:00", "Z")

        dao = VehicleAssignmentDAO()

        if not dao.vehicle_exists(new_assignment.vehicle_id):
            raise HTTPException(status_code=404, detail="vehicle_id does not exist.")

        if not dao.driver_exists(new_assignment.driver_id):
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        try:
            assignment_id = dao.create_assignment(new_assignment)
        except ForeignKeyViolation:
            raise HTTPException(status_code=404, detail="Referenced vehicle or driver does not exist.")

        return dao.get_assignment_by_id(assignment_id)

    def get_assignment_by_id(self, assignment_id: int):
        dao = VehicleAssignmentDAO()
        result = dao.get_assignment_by_id(assignment_id)

        if result is None or assignment_id <= 0:
            raise HTTPException(status_code=404, detail="assignment_id does not exist.")

        return result

    def get_assignments(
        self,
        vehicle_id: Optional[int] = None,
        driver_id: Optional[int] = None,
        active: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0
    ):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        if vehicle_id is not None and vehicle_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        if driver_id is not None and driver_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = VehicleAssignmentDAO()
        results = dao.get_assignments(vehicle_id, driver_id, active, limit, offset)

        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }

    def update_assignment(self, assignment_id: int, assignment_update: dict):
        dao = VehicleAssignmentDAO()

        existing = dao.get_assignment_by_id(assignment_id)
        if existing is None or assignment_id <= 0:
            raise HTTPException(status_code=404, detail="assignment_id does not exist.")

        allowed_fields = {"vehicle_id", "driver_id", "assigned_from", "assigned_to"}

        if not assignment_update or any(
            key not in allowed_fields for key in assignment_update
        ):
            raise HTTPException(status_code=400, detail="Malformed JSON or empty update payload.")

        for field in ("vehicle_id", "driver_id"):
            if field in assignment_update:
                value = assignment_update[field]

                if type(value) is not int or value <= 0:
                    raise HTTPException(status_code=422, detail=f"Invalid {field}.")

                exists = (
                    dao.vehicle_exists(value)
                    if field == "vehicle_id"
                    else dao.driver_exists(value)
                )

                if not exists:
                    raise HTTPException(status_code=404, detail=f"{field} does not exist.")

        if "assigned_from" in assignment_update:
            start = parse_timestamp(assignment_update["assigned_from"])
            assignment_update["assigned_from"] = start.isoformat().replace("+00:00", "Z")

        if "assigned_to" in assignment_update and assignment_update["assigned_to"] is not None:
            end = parse_timestamp(assignment_update["assigned_to"])
            assignment_update["assigned_to"] = end.isoformat().replace("+00:00", "Z")

        start_str = assignment_update.get("assigned_from", existing["assigned_from"])
        end_str = assignment_update.get("assigned_to", existing["assigned_to"])

        start_dt = parse_timestamp(start_str)

        if end_str is not None:
            end_dt = parse_timestamp(end_str)

            if end_dt <= start_dt:
                raise HTTPException(status_code=422, detail="Invalid assignment time interval.")

        try:
            updated = dao.update_assignment(assignment_id, assignment_update)
        except ForeignKeyViolation:
            raise HTTPException(status_code=404, detail="Referenced vehicle or driver does not exist.")

        if not updated:
            raise HTTPException(status_code=404, detail="assignment_id does not exist.")

        return dao.get_assignment_by_id(assignment_id)

    def delete_assignment(self, assignment_id: int):
        dao = VehicleAssignmentDAO()

        deleted = dao.delete_assignment(assignment_id)

        if not deleted:
            raise HTTPException(status_code=404, detail="assignment_id does not exist.")

        return {
            "message": "Vehicle assignment deleted successfully.",
            "assignment_id": assignment_id
        }
