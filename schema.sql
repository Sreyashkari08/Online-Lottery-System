-- Online Lottery System (OLS) - database schema (MySQL 8.0)
CREATE DATABASE IF NOT EXISTS ols_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ols_db;

CREATE TABLE IF NOT EXISTS users (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL,
    phone         VARCHAR(20)  NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lottery_draws (
    id                 INT UNSIGNED NOT NULL AUTO_INCREMENT,
    title              VARCHAR(120) NOT NULL,
    description        VARCHAR(500) NULL,
    ticket_price       DECIMAL(10,2) NOT NULL,
    numbers_per_ticket TINYINT UNSIGNED NOT NULL DEFAULT 6,
    max_number         TINYINT UNSIGNED NOT NULL DEFAULT 49,
    draw_date          DATETIME NOT NULL,
    status             ENUM('open', 'closed', 'completed') NOT NULL DEFAULT 'open',
    created_by         INT UNSIGNED NULL,
    created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_draws_creator FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL,
    CONSTRAINT chk_draws_price  CHECK (ticket_price > 0),
    CONSTRAINT chk_draws_count  CHECK (numbers_per_ticket BETWEEN 4 AND 10),
    CONSTRAINT chk_draws_max    CHECK (max_number BETWEEN 10 AND 99 AND max_number > numbers_per_ticket)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS tickets (
    id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id      INT UNSIGNED NOT NULL,
    draw_id      INT UNSIGNED NOT NULL,
    total_price  DECIMAL(10,2) NOT NULL,
    purchased_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_tickets_user (user_id),
    KEY idx_tickets_draw (draw_id),
    CONSTRAINT fk_tickets_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_tickets_draw FOREIGN KEY (draw_id) REFERENCES lottery_draws (id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ticket_numbers (
    id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
    ticket_id    INT UNSIGNED NOT NULL,
    number_value TINYINT UNSIGNED NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_ticket_number (ticket_id, number_value),
    CONSTRAINT fk_ticket_numbers_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT chk_ticket_number_range CHECK (number_value BETWEEN 1 AND 99)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lottery_results (
    id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
    draw_id         INT UNSIGNED NOT NULL,
    winning_numbers VARCHAR(60) NOT NULL,
    published_by    INT UNSIGNED NULL,
    published_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_results_draw (draw_id),
    CONSTRAINT fk_results_draw FOREIGN KEY (draw_id) REFERENCES lottery_draws (id) ON DELETE CASCADE,
    CONSTRAINT fk_results_admin FOREIGN KEY (published_by) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB;
