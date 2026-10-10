-- Enable PostGIS extension (safe to run multiple times)
CREATE EXTENSION IF NOT EXISTS postgis;

-- Do not use "CREATE TABLE IF NOT EXIST"
CREATE TABLE vehicle_kind(
    name TEXT,
    vehicle_kind_id BIGINT PRIMARY KEY
);

CREATE TABLE fuel_type(
    name TEXT,
    fuel_type_id BIGINT PRIMARY KEY
);

CREATE TABLE vehicle_status(
    name TEXT,
    vehicle_status_id BIGINT PRIMARY KEY
);

CREATE TABLE parking_area(
    name TEXT,
    capacity BIGINT,
    geom geometry(polygon,4326),
    created_at TIMESTAMP,
    parking_area_id BIGINT PRIMARY KEY
);

CREATE TABLE vehicle_type(
    vehicle_kind_id BIGINT REFERENCES vehicle_kind(vehicle_kind_id),
    fuel_type_id BIGINT REFERENCES fuel_type(fuel_type_id),
    emissions_rating DOUBLE PRECISION,
    created_at TIMESTAMP,
    vehicle_type_id BIGINT PRIMARY KEY
);

CREATE TABLE vehicle(
    vehicle_type_id BIGINT REFERENCES vehicle_type(vehicle_type_id),
    vehicle_status_id BIGINT REFERENCES vehicle_status(vehicle_status_id),
    plate_number TEXT,
    make TEXT,
    model TEXT,
    year BIGINT,
    created_at TIMESTAMP,
    vehicle_id BIGINT PRIMARY KEY
);

CREATE TABLE road_segment(
    name TEXT,
    speed_limit_kph BIGINT,
    geom geometry(linestring,4326),
    created_at timestamp,
    is_oneway BOOLEAN,
    direction TEXT,
    road_id BIGINT PRIMARY KEY
);

CREATE TABLE driver(
    first_name TEXT,
    last_name TEXT,
    license_number TEXT,
    hired_at TIMESTAMP,
    driver_id BIGINT PRIMARY KEY
);

CREATE TABLE location_ping(
    vehicle_id BIGINT REFERENCES  vehicle(vehicle_id),
    ts TIMESTAMP,
    geom geometry(point,4326),
    speed_kph DOUBLE PRECISION,
    heading_deg DOUBLE PRECISION,
    ping_id BIGINT PRIMARY KEY
);

CREATE TABLE trip(
    vehicle_id BIGINT REFERENCES vehicle(vehicle_id),
    start_ts TIMESTAMP,
    end_ts TIMESTAMP,
    start_geom geometry(point,4326),
    end_geom geometry(point, 4326),
    distance_km DOUBLE PRECISION,
    trip_id BIGINT PRIMARY KEY
);

CREATE TABLE vehicle_assignment(
    vehicle_id BIGINT REFERENCES vehicle(vehicle_id),
    driver_id BIGINT REFERENCES driver(driver_id),
    assigned_from TIMESTAMP,
    assigned_to TIMESTAMP,
    assignment_id BIGINT PRIMARY KEY
);