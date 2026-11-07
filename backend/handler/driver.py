
import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from psycopg2.errors import ForeignKeyViolation, UniqueViolation

from dao.driver import Driver, DriverDAO


# Require RFC 3339 with seconds and a timezone.
RFC3339_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})"
)


def normalize_timestamp(value: str) -> str:
    if not isinstance(value, str) or not RFC3339_PATTERN.fullmatch(value):
        raise HTTPException(status_code=422, detail="Invalid hired_at timestamp.")

    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid hired_at timestamp.")


class DriverHandler:

    def create_driver(self, new_driver: Driver):
        new_driver.first_name = new_driver.first_name.strip()
        new_driver.last_name = new_driver.last_name.strip()
        new_driver.license_number = new_driver.license_number.strip()

        if not all([
            new_driver.first_name,
            new_driver.last_name,
            new_driver.license_number
        ]):
            raise HTTPException(status_code=422, detail="Required fields cannot be empty.")

        new_driver.hired_at = normalize_timestamp(new_driver.hired_at)

        dao = DriverDAO()

        if dao.license_exists(new_driver.license_number):
            raise HTTPException(status_code=409, detail="License number already exists.")

        try:
            driver_id = dao.create_driver(new_driver)
        except UniqueViolation:
            raise HTTPException(status_code=409, detail="License number already exists.")

        return dao.get_driver_by_id(driver_id)

    def get_driver_by_id(self, driver_id: int):
        dao = DriverDAO()
        result = dao.get_driver_by_id(driver_id)

        if result is None:
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        return result

    def get_drivers(
        self,
        name: Optional[str] = None,
        license_number: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ):
        if limit < 0 or offset < 0:
            raise HTTPException(status_code=400, detail="Invalid query parameter values.")

        dao = DriverDAO()
        results = dao.get_drivers(name, license_number, limit, offset)

        return {
            "items": results,
            "limit": limit,
            "offset": offset,
            "count": len(results)
        }

    def update_driver(self, driver_id: int, driver_update: dict):
        dao = DriverDAO()

        existing_driver = dao.get_driver_by_id(driver_id)
        if existing_driver is None:
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        allowed_fields = {
            "first_name", "last_name", "license_number", "hired_at"
        }

        if not driver_update or any(
            key not in allowed_fields for key in driver_update
        ):
            raise HTTPException(status_code=400, detail="Malformed JSON or empty update payload.")

        for key, value in driver_update.items():
            if key == "hired_at":
                driver_update[key] = normalize_timestamp(value)
            else:
                if not isinstance(value, str) or not value.strip():
                    raise HTTPException(status_code=422, detail=f"Invalid {key}.")
                driver_update[key] = value.strip()

        if "license_number" in driver_update:
            if dao.license_exists(driver_update["license_number"], driver_id):
                raise HTTPException(status_code=409, detail="License number already exists.")

        try:
            updated = dao.update_driver(driver_id, driver_update)
        except UniqueViolation:
            raise HTTPException(status_code=409, detail="License number already exists.")

        if not updated:
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        return dao.get_driver_by_id(driver_id)

    def delete_driver(self, driver_id: int):
        dao = DriverDAO()

        if dao.get_driver_by_id(driver_id) is None:
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        if dao.is_driver_assigned(driver_id):
            raise HTTPException(status_code=409, detail="Driver has existing assignments.")

        try:
            deleted = dao.delete_driver(driver_id)
        except ForeignKeyViolation:
            raise HTTPException(status_code=409, detail="Driver has existing assignments.")

        if not deleted:
            raise HTTPException(status_code=404, detail="driver_id does not exist.")

        return {
            "message": "Driver deleted successfully.",
            "driver_id": driver_id
        }
