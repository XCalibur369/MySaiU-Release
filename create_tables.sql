-- Create tables for MySaiU application
-- This SQL script will create all necessary tables in the production database

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    role ENUM('admin', 'staff', 'student') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Staff table
CREATE TABLE IF NOT EXISTS staff (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    department VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Lunch batches table
CREATE TABLE IF NOT EXISTS lunch_batch (
    id INT AUTO_INCREMENT PRIMARY KEY,
    batch_name VARCHAR(255) NOT NULL,
    batch_date DATE NOT NULL,
    is_add_drop BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Lunch batch members table
CREATE TABLE IF NOT EXISTS lunch_batch_member (
    id INT AUTO_INCREMENT PRIMARY KEY,
    batch_id INT NOT NULL,
    email VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    status ENUM('pending', 'checked_in') DEFAULT 'pending',
    checked_in_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES lunch_batch(id) ON DELETE CASCADE,
    INDEX idx_batch_email (batch_id, email),
    INDEX idx_email (email)
);

-- Courses table
CREATE TABLE IF NOT EXISTS course (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_name VARCHAR(255) NOT NULL,
    course_code VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Course instructors table
CREATE TABLE IF NOT EXISTS course_instructor (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    instructor_email VARCHAR(255) NOT NULL,
    instructor_name VARCHAR(255) NOT NULL,
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    INDEX idx_course_instructor (course_id, instructor_email)
);

-- Course students table
CREATE TABLE IF NOT EXISTS course_student (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    email VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    status ENUM('enrolled', 'dropped') DEFAULT 'enrolled',
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    INDEX idx_course_student (course_id, email),
    INDEX idx_student_email (email)
);

-- QR codes table
CREATE TABLE IF NOT EXISTS qr_code (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    qr_data TEXT NOT NULL,
    generated_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    INDEX idx_course_date (course_id, generated_date)
);

-- Insert admin user
INSERT IGNORE INTO users (email, role) VALUES ('abhinav.k-28@scds.saiuniversity.edu.in', 'admin');

-- Show created tables
SHOW TABLES;