-- Database Schema for Amel QC System
-- Compatible with phpMyAdmin (MySQL / MariaDB)

CREATE DATABASE IF NOT EXISTS `amel_qc` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `amel_qc`;

-- Table structure for table `users`
CREATE TABLE IF NOT EXISTS `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL UNIQUE,
  `password_hash` varchar(255) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `role` varchar(20) NOT NULL DEFAULT 'operator',
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_users_id` (`id`),
  KEY `ix_users_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table structure for table `inspection_logs`
CREATE TABLE IF NOT EXISTS `inspection_logs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `image_filename` varchar(255) NOT NULL,
  `prediction` varchar(50) NOT NULL,
  `confidence` float NOT NULL,
  `features` text DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `operator_name` varchar(100) DEFAULT 'Operator',
  PRIMARY KEY (`id`),
  KEY `ix_inspection_logs_id` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table structure for table `dataset_items`
CREATE TABLE IF NOT EXISTS `dataset_items` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `filename` varchar(255) NOT NULL,
  `label` varchar(50) NOT NULL,
  `filepath` varchar(500) NOT NULL,
  `added_at` datetime NOT NULL,
  `notes` varchar(500) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_dataset_items_id` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
