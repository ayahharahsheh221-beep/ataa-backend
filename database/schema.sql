-- Ataa: Mini Donation & Needy Family Sponsorship System
-- Tier 3 database schema (SQLite) - matches models.py and the Stage 2 data dictionary
-- Tables: users, campaigns, donations

PRAGMA foreign_keys = ON;

CREATE TABLE users (
    user_id INTEGER NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'DONOR',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT ck_user_role CHECK (role IN ('DONOR', 'ADMIN')),
    UNIQUE (email)
);

CREATE TABLE campaigns (
    campaign_id INTEGER NOT NULL,
    created_by INTEGER NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    target_amount NUMERIC(10, 2) NOT NULL,
    collected_amount NUMERIC(10, 2) NOT NULL DEFAULT 0,
    status VARCHAR(10) NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (campaign_id),
    CONSTRAINT ck_campaign_target CHECK (target_amount > 0),
    CONSTRAINT ck_campaign_collected CHECK (collected_amount >= 0),
    CONSTRAINT ck_campaign_status CHECK (status IN ('ACTIVE', 'CLOSED')),
    FOREIGN KEY(created_by) REFERENCES users (user_id)
);

CREATE TABLE donations (
    donation_id INTEGER NOT NULL,
    donor_id INTEGER NOT NULL,
    campaign_id INTEGER NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'PENDING',
    note VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (donation_id),
    CONSTRAINT ck_donation_amount CHECK (amount > 0),
    CONSTRAINT ck_donation_status CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED')),
    FOREIGN KEY(donor_id) REFERENCES users (user_id),
    FOREIGN KEY(campaign_id) REFERENCES campaigns (campaign_id)
);
