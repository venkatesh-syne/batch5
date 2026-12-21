CREATE DATABASE IF NOT EXISTS pharmacy;
USE pharmacy;

CREATE TABLE IF NOT EXISTS patients (
    patient_id BIGINT PRIMARY KEY,
    patient_name VARCHAR(120) NOT NULL,
    age INT NOT NULL,
    city VARCHAR(80) NOT NULL
);

CREATE TABLE IF NOT EXISTS pharmacies (
    pharmacy_id BIGINT PRIMARY KEY,
    pharmacy_name VARCHAR(120) NOT NULL,
    city VARCHAR(80) NOT NULL
);

CREATE TABLE IF NOT EXISTS medicines (
    medicine_id BIGINT PRIMARY KEY,
    medicine_name VARCHAR(160) NOT NULL,
    category VARCHAR(80) NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    requires_prescription BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id BIGINT PRIMARY KEY,
    patient_id BIGINT NOT NULL,
    medicine_id BIGINT NOT NULL,
    pharmacy_id BIGINT NOT NULL,
    quantity INT NOT NULL,
    sale_date DATE NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id),
    FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(pharmacy_id)
);

CREATE TABLE IF NOT EXISTS sales_analytics (
    sale_id BIGINT NOT NULL,
    sale_date DATE NOT NULL,
    quantity INT NOT NULL,
    patient_id BIGINT NOT NULL,
    patient_name VARCHAR(120) NOT NULL,
    age INT NOT NULL,
    patient_city VARCHAR(80) NOT NULL,
    pharmacy_id BIGINT NOT NULL,
    pharmacy_name VARCHAR(120) NOT NULL,
    pharmacy_city VARCHAR(80) NOT NULL,
    medicine_id BIGINT NOT NULL,
    medicine_name VARCHAR(160) NOT NULL,
    category VARCHAR(80) NOT NULL,
    requires_prescription BOOLEAN NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    sale_total DECIMAL(12, 2) NOT NULL
);
