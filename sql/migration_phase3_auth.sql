BEGIN;

CREATE SEQUENCE user_id_seq START 1;

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY DEFAULT nextval('user_id_seq'),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

ALTER SEQUENCE user_id_seq OWNED BY users.user_id;

COMMIT;
