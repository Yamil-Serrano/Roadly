-- Create all sequences
CREATE SEQUENCE IF NOT EXISTS vehicle_kind_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS fuel_type_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS vehicle_status_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS parking_area_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS vehicle_type_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS vehicle_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS road_segment_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS driver_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS location_ping_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS trip_id_seq START 1;
CREATE SEQUENCE IF NOT EXISTS vehicle_assignment_id_seq START 1;

-- Set DEFAULT on all tables
ALTER TABLE vehicle_kind ALTER COLUMN vehicle_kind_id SET DEFAULT nextval('vehicle_kind_id_seq');
ALTER TABLE fuel_type ALTER COLUMN fuel_type_id SET DEFAULT nextval('fuel_type_id_seq');
ALTER TABLE vehicle_status ALTER COLUMN vehicle_status_id SET DEFAULT nextval('vehicle_status_id_seq');
ALTER TABLE parking_area ALTER COLUMN parking_area_id SET DEFAULT nextval('parking_area_id_seq');
ALTER TABLE vehicle_type ALTER COLUMN vehicle_type_id SET DEFAULT nextval('vehicle_type_id_seq');
ALTER TABLE vehicle ALTER COLUMN vehicle_id SET DEFAULT nextval('vehicle_id_seq');
ALTER TABLE road_segment ALTER COLUMN road_id SET DEFAULT nextval('road_segment_id_seq');
ALTER TABLE driver ALTER COLUMN driver_id SET DEFAULT nextval('driver_id_seq');
ALTER TABLE location_ping ALTER COLUMN ping_id SET DEFAULT nextval('location_ping_id_seq');
ALTER TABLE trip ALTER COLUMN trip_id SET DEFAULT nextval('trip_id_seq');
ALTER TABLE vehicle_assignment ALTER COLUMN assignment_id SET DEFAULT nextval('vehicle_assignment_id_seq');

-- Synchronize sequences with existing max IDs
SELECT setval('vehicle_kind_id_seq', COALESCE((SELECT MAX(vehicle_kind_id) FROM vehicle_kind), 1));
SELECT setval('fuel_type_id_seq', COALESCE((SELECT MAX(fuel_type_id) FROM fuel_type), 1));
SELECT setval('vehicle_status_id_seq', COALESCE((SELECT MAX(vehicle_status_id) FROM vehicle_status), 1));
SELECT setval('parking_area_id_seq', COALESCE((SELECT MAX(parking_area_id) FROM parking_area), 1));
SELECT setval('vehicle_type_id_seq', COALESCE((SELECT MAX(vehicle_type_id) FROM vehicle_type), 1));
SELECT setval('vehicle_id_seq', COALESCE((SELECT MAX(vehicle_id) FROM vehicle), 1));
SELECT setval('road_segment_id_seq', COALESCE((SELECT MAX(road_id) FROM road_segment), 1));
SELECT setval('driver_id_seq', COALESCE((SELECT MAX(driver_id) FROM driver), 1));
SELECT setval('location_ping_id_seq', COALESCE((SELECT MAX(ping_id) FROM location_ping), 1));
SELECT setval('trip_id_seq', COALESCE((SELECT MAX(trip_id) FROM trip), 1));
SELECT setval('vehicle_assignment_id_seq', COALESCE((SELECT MAX(assignment_id) FROM vehicle_assignment), 1));