-- MySQL schema for Lab 10 (the app also creates this automatically)
CREATE DATABASE IF NOT EXISTS insurance_db;
USE insurance_db;

CREATE TABLE IF NOT EXISTS policyholders (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    age      INT NOT NULL,
    sex      ENUM('male','female') NOT NULL,
    bmi      DECIMAL(5,2) NOT NULL,
    children INT NOT NULL DEFAULT 0,
    smoker   ENUM('yes','no') NOT NULL,
    region   VARCHAR(20) NOT NULL,
    charges  DECIMAL(10,2) NOT NULL
);
