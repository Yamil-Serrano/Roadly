import re

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException
from psycopg2.errors import UniqueViolation

from dao.user import UserDAO


EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PASSWORD_HASHER = PasswordHasher(type=Type.ID)
INVALID_CREDENTIALS = "Invalid email or password."


class UserHandler:
    def signup(self, email: str, password: str) -> dict:
        if not isinstance(email, str):
            raise HTTPException(status_code=400, detail="Invalid email address.")

        email = email.strip().lower()
        if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
            raise HTTPException(status_code=400, detail="Invalid email address.")

        if not isinstance(password, str) or not 8 <= len(password) <= 128:
            raise HTTPException(
                status_code=400,
                detail="Password must be between 8 and 128 characters."
            )

        password_hash = PASSWORD_HASHER.hash(password)
        dao = UserDAO()

        try:
            user = dao.create_user(email, password_hash)
        except UniqueViolation:
            raise HTTPException(status_code=409, detail="Email already exists.")

        return {"user_id": user["user_id"], "email": user["email"]}

    def login(self, email: str, password: str) -> dict:
        if not isinstance(email, str) or not isinstance(password, str):
            raise HTTPException(status_code=401, detail=INVALID_CREDENTIALS)

        email = email.strip().lower()
        user = UserDAO().get_user_by_email(email)

        if user is None:
            raise HTTPException(status_code=401, detail=INVALID_CREDENTIALS)

        try:
            PASSWORD_HASHER.verify(user["password_hash"], password)
        except VerifyMismatchError:
            raise HTTPException(status_code=401, detail=INVALID_CREDENTIALS)

        return {"user_id": user["user_id"], "email": user["email"]}
