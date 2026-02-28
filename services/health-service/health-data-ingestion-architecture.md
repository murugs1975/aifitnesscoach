# Health Data Ingestion Architecture

**Wearable Health Data - Relational Schema, Entity Relationships & Ingestion Pipeline**

**Source**: 18 CSV files from Fitabase Data Export (April 12, 2016 - May 12, 2016)
**Target Database**: PostgreSQL
**Cloud Platform**: Google Cloud Platform (GCP)

---

## Table of Contents

1. [Source File Inventory](#1-source-file-inventory)
2. [Data Normalization Strategy](#2-data-normalization-strategy)
3. [PostgreSQL Database Schema](#3-postgresql-database-schema)
4. [Table Definitions & Properties](#4-table-definitions--properties)
5. [Entity Relationship Diagram](#5-entity-relationship-diagram)
6. [Ingestion Pipeline Architecture](#6-ingestion-pipeline-architecture)
7. [Pipeline Implementation Details](#7-pipeline-implementation-details)
8. [Data Quality & Validation Rules](#8-data-quality--validation-rules)

---

## 1. Source File Inventory

### 18 Source CSV Files Mapped to Logical Groups

| # | Source File | Granularity | Columns | Key Metric | Records (Est.) |
|---|-------------|-------------|---------|------------|----------------|
| 1 | dailyActivity_merged.csv | Daily | 15 | Steps, distance, intensity, calories | ~940 |
| 2 | dailyCalories_merged.csv | Daily | 3 | Calories | ~940 |
| 3 | dailyIntensities_merged.csv | Daily | 10 | Intensity minutes & distances | ~940 |
| 4 | dailySteps_merged.csv | Daily | 3 | Steps | ~940 |
| 5 | hourlyCalories_merged.csv | Hourly | 3 | Calories | ~22,000 |
| 6 | hourlyIntensities_merged.csv | Hourly | 4 | Intensity | ~22,000 |
| 7 | hourlySteps_merged.csv | Hourly | 3 | Steps | ~22,000 |
| 8 | minuteCaloriesNarrow_merged.csv | Minute | 3 | Calories | ~1,325,580 |
| 9 | minuteCaloriesWide_merged.csv | Minute (wide) | 62 | Calories (60 cols per hour) | ~22,000 |
| 10 | minuteIntensitiesNarrow_merged.csv | Minute | 3 | Intensity | ~1,325,580 |
| 11 | minuteIntensitiesWide_merged.csv | Minute (wide) | 62 | Intensity (60 cols per hour) | ~22,000 |
| 12 | minuteMETsNarrow_merged.csv | Minute | 3 | METs | ~1,325,580 |
| 13 | minuteStepsNarrow_merged.csv | Minute | 3 | Steps | ~1,325,580 |
| 14 | minuteStepsWide_merged.csv | Minute (wide) | 62 | Steps (60 cols per hour) | ~22,000 |
| 15 | minuteSleep_merged.csv | Minute | 4 | Sleep stage | ~188,521 |
| 16 | sleepDay_merged.csv | Daily | 5 | Sleep summary | ~413 |
| 17 | heartrate_seconds_merged.csv | Seconds | 3 | Heart rate BPM | ~2,483,658 |
| 18 | weightLogInfo_merged.csv | Event | 8 | Weight, BMI, Fat | ~67 |

---

## 2. Data Normalization Strategy

### Redundancy in Source Files

The 18 CSV files contain significant redundancy. The normalization strategy consolidates them into a clean relational model:

**Redundant Files (same data, different format):**

| Normalized Table | Source Files Consolidated | Rationale |
|-----------------|--------------------------|-----------|
| `daily_activity` | dailyActivity_merged.csv | **Master daily table** - already contains all columns from dailyCalories, dailySteps, and dailyIntensities |
| *(skip)* | dailyCalories_merged.csv | Subset of dailyActivity (Id, Date, Calories) |
| *(skip)* | dailySteps_merged.csv | Subset of dailyActivity (Id, Date, StepTotal) |
| *(skip)* | dailyIntensities_merged.csv | Subset of dailyActivity (Id, Date, Intensity columns) |
| `minute_activity` | minuteCaloriesNarrow, minuteIntensitiesNarrow, minuteStepsNarrow, minuteMETsNarrow | **Merged into single table** - all share same (Id, ActivityMinute) key |
| *(skip)* | minuteCaloriesWide_merged.csv | Wide-format of minuteCaloriesNarrow (unpivoted = same data) |
| *(skip)* | minuteIntensitiesWide_merged.csv | Wide-format of minuteIntensitiesNarrow |
| *(skip)* | minuteStepsWide_merged.csv | Wide-format of minuteStepsNarrow |

**18 source files --> 11 normalized database tables** (7 fact + 4 dimension/configuration)

---

## 3. PostgreSQL Database Schema

### Schema: `device`

```sql
-- ==========================================================
-- SCHEMA CREATION
-- ==========================================================
CREATE SCHEMA IF NOT EXISTS device;

-- ==========================================================
-- TABLE 1: ingestion_source (Configuration Table)
-- ==========================================================
-- Source: Application-managed data (admin operations)
-- Purpose: Defines where user data files are stored. Supports
--          multiple storage backends (local filesystem, GCS,
--          S3). Each user's data lives in a dedicated subfolder
--          under the base_path. The folder structure root is
--          configurable via this table.
--
-- Folder Structure:
--   {base_path}/{user_folder_pattern}/
--   e.g. gs://health-device-data/raw/1503960366/
--        C:\device-data\raw\1503960366\
--
-- Each user folder contains their CSV exports:
--   {base_path}/{user_id}/dailyActivity_merged.csv
--   {base_path}/{user_id}/heartrate_seconds_merged.csv
--   {base_path}/{user_id}/...
-- ==========================================================
CREATE TABLE device.ingestion_source (
    source_id             SERIAL       PRIMARY KEY,
    source_name           VARCHAR(100) NOT NULL,
    storage_type          VARCHAR(20)  NOT NULL,
    base_path             VARCHAR(500) NOT NULL,
    user_folder_pattern   VARCHAR(100) NOT NULL DEFAULT '{user_id}',
    is_active             BOOLEAN      DEFAULT TRUE,
    description           TEXT         NULL,
    created_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_source_name UNIQUE (source_name),
    CONSTRAINT chk_storage_type CHECK (storage_type IN ('local', 'gcs', 's3', 'azure_blob'))
);

COMMENT ON TABLE device.ingestion_source IS 'Configuration table defining data storage locations. Each entry represents a storage backend (local folder, GCS bucket, S3 bucket) where per-user data folders reside. The base_path is the root of the folder structure; each user has a subfolder named by user_folder_pattern (default: user_id).';
COMMENT ON COLUMN device.ingestion_source.storage_type IS 'Storage backend type: local = local filesystem, gcs = Google Cloud Storage, s3 = AWS S3, azure_blob = Azure Blob Storage';
COMMENT ON COLUMN device.ingestion_source.base_path IS 'Root path or URI for the storage. Examples: gs://health-device-data/raw/, s3://health-bucket/raw/, C:\device-data\raw\, /mnt/data/raw/';
COMMENT ON COLUMN device.ingestion_source.user_folder_pattern IS 'Pattern for user subfolder names. {user_id} is replaced with actual user_id. Default: {user_id}. Example result: gs://health-device-data/raw/1503960366/';

-- ==========================================================
-- TABLE 2: user_profile (Dimension Table - Authentication)
-- ==========================================================
-- Source: Application registration / external identity provider
-- Purpose: User identity and login mapping. Created at the time
--          of user registration (BEFORE any device pairing or
--          data sync). When a user logs in with their email,
--          this table resolves their identity and links to all
--          wearable data via user_id.
--
-- Lifecycle:
--   Step 1: User registers → row created in user_profile
--   Step 2: User pairs device → row created in user_device
--   Step 3: Device syncs → data flows into fact tables
--
-- No data can be ingested for a user_id that does not exist
-- in this table. The FK constraints on all fact tables enforce
-- this rule. Unregistered user_ids in CSVs are REJECTED.
-- ==========================================================
CREATE TABLE device.user_profile (
    user_id               BIGINT       PRIMARY KEY,
    email                 VARCHAR(255) NOT NULL,
    full_name             VARCHAR(255) NOT NULL,
    date_of_birth         DATE         NULL,
    gender                VARCHAR(10)  NULL,
    ingestion_source_id   INTEGER      NULL REFERENCES device.ingestion_source(source_id),
    created_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_user_email UNIQUE (email),
    CONSTRAINT chk_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

CREATE INDEX idx_user_profile_email ON device.user_profile(email);
CREATE INDEX idx_user_profile_source ON device.user_profile(ingestion_source_id);

COMMENT ON TABLE device.user_profile IS 'User identity and login table. Created at user registration time BEFORE device pairing or data sync. Email is the login credential. ingestion_source_id points to the storage location where this user data folder resides. All fact tables require a valid user_id in this table (FK enforced).';
COMMENT ON COLUMN device.user_profile.ingestion_source_id IS 'FK to ingestion_source. Identifies which storage location holds this user data folder. Set during device pairing. The user data folder path is: ingestion_source.base_path + user_folder_pattern(user_id). NULL if user has registered but not yet configured data source.';

-- ==========================================================
-- TABLE 3: device_type (Reference / Lookup Table)
-- ==========================================================
-- Source: Application-managed reference data (admin operations)
-- Purpose: Master list of supported wearable device types.
--          Stored here (not on user_profile) because:
--          (a) A user can own MULTIPLE devices over time
--          (b) Different data files may come from different devices
--          (c) Device capabilities vary (HR sensor, GPS, etc.)
--          The user_device table links users to their devices.
-- ==========================================================
CREATE TABLE device.device_type (
    device_type_id    SERIAL       PRIMARY KEY,
    manufacturer      VARCHAR(100) NOT NULL,
    model             VARCHAR(100) NOT NULL,
    has_hr_sensor     BOOLEAN      DEFAULT FALSE,
    has_gps           BOOLEAN      DEFAULT FALSE,
    has_sleep_tracking BOOLEAN     DEFAULT FALSE,
    has_weight_sync   BOOLEAN      DEFAULT FALSE,
    release_year      INTEGER      NULL,
    created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_device_model UNIQUE (manufacturer, model)
);

COMMENT ON TABLE device.device_type IS 'Reference table of supported wearable device models. Managed by admin operations through the application. Tracks device capabilities (HR, GPS, sleep, weight sync). A separate table is the best place for device type because: (1) users can have multiple devices, (2) device capabilities determine which data types are available, (3) enables multi-vendor support beyond Fitbit.';

-- ==========================================================
-- TABLE 4: user_device (Junction / Bridge Table)
-- ==========================================================
-- Source: Device pairing step during user onboarding
-- Purpose: Links users to their devices. Created when the user
--          pairs a device AFTER registration. A user can have
--          multiple devices (upgraded, owns multiple). Each
--          device registration has an active date range.
--
-- Lifecycle:
--   Prerequisite: user_profile row must already exist
--   Step 1: User selects device type during pairing
--   Step 2: Row inserted into user_device
--   Step 3: Device begins syncing data to fact tables
-- ==========================================================
CREATE TABLE device.user_device (
    id                SERIAL       PRIMARY KEY,
    user_id           BIGINT       NOT NULL REFERENCES device.user_profile(user_id),
    device_type_id    INTEGER      NOT NULL REFERENCES device.device_type(device_type_id),
    device_serial     VARCHAR(100) NULL,
    registered_at     DATE         NOT NULL DEFAULT CURRENT_DATE,
    deactivated_at    DATE         NULL,
    is_active         BOOLEAN      DEFAULT TRUE,
    created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_user_device UNIQUE (user_id, device_type_id, registered_at)
);

CREATE INDEX idx_user_device_user ON device.user_device(user_id);
CREATE INDEX idx_user_device_type ON device.user_device(device_type_id);

COMMENT ON TABLE device.user_device IS 'Junction table linking users to their wearable devices. Created during device pairing (after user registration). Supports multiple devices per user and device history tracking via registered_at/deactivated_at.';

-- ==========================================================
-- TABLE 5: daily_activity (Fact Table - Daily Grain)
-- ==========================================================
-- Source: dailyActivity_merged.csv
--         (subsumes dailyCalories, dailySteps, dailyIntensities)
-- Purpose: Daily activity summary - the primary analysis table
-- ==========================================================
CREATE TABLE device.daily_activity (
    id                          SERIAL          PRIMARY KEY,
    user_id                     BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    activity_date               DATE            NOT NULL,
    total_steps                 INTEGER         NOT NULL DEFAULT 0,
    total_distance              NUMERIC(10,4)   NOT NULL DEFAULT 0,
    tracker_distance            NUMERIC(10,4)   NOT NULL DEFAULT 0,
    logged_activities_distance  NUMERIC(10,4)   NOT NULL DEFAULT 0,
    very_active_distance        NUMERIC(10,4)   NOT NULL DEFAULT 0,
    moderately_active_distance  NUMERIC(10,4)   NOT NULL DEFAULT 0,
    light_active_distance       NUMERIC(10,4)   NOT NULL DEFAULT 0,
    sedentary_active_distance   NUMERIC(10,4)   NOT NULL DEFAULT 0,
    very_active_minutes         INTEGER         NOT NULL DEFAULT 0,
    fairly_active_minutes       INTEGER         NOT NULL DEFAULT 0,
    lightly_active_minutes      INTEGER         NOT NULL DEFAULT 0,
    sedentary_minutes           INTEGER         NOT NULL DEFAULT 0,
    calories                    INTEGER         NOT NULL DEFAULT 0,
    created_at                  TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_daily_activity UNIQUE (user_id, activity_date),
    CONSTRAINT chk_steps CHECK (total_steps >= 0),
    CONSTRAINT chk_calories CHECK (calories >= 0),
    CONSTRAINT chk_minutes CHECK (
        very_active_minutes >= 0 AND
        fairly_active_minutes >= 0 AND
        lightly_active_minutes >= 0 AND
        sedentary_minutes >= 0
    )
);

CREATE INDEX idx_daily_activity_user_date ON device.daily_activity(user_id, activity_date);
CREATE INDEX idx_daily_activity_date ON device.daily_activity(activity_date);

COMMENT ON TABLE device.daily_activity IS 'Daily activity summary. Consolidates dailyActivity, dailyCalories, dailySteps, dailyIntensities CSVs. One row per user per day. Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 6: hourly_activity (Fact Table - Hourly Grain)
-- ==========================================================
-- Source: hourlyCalories, hourlyIntensities, hourlySteps
--         (merged on Id + ActivityHour)
-- Purpose: Hourly activity metrics for diurnal pattern analysis
-- ==========================================================
CREATE TABLE device.hourly_activity (
    id                  SERIAL          PRIMARY KEY,
    user_id             BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    activity_hour       TIMESTAMP       NOT NULL,
    step_total          INTEGER         NOT NULL DEFAULT 0,
    calories            INTEGER         NOT NULL DEFAULT 0,
    total_intensity     INTEGER         NOT NULL DEFAULT 0,
    average_intensity   NUMERIC(8,6)    NOT NULL DEFAULT 0,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_hourly_activity UNIQUE (user_id, activity_hour),
    CONSTRAINT chk_hourly_steps CHECK (step_total >= 0),
    CONSTRAINT chk_hourly_calories CHECK (calories >= 0)
);

CREATE INDEX idx_hourly_activity_user_hour ON device.hourly_activity(user_id, activity_hour);
CREATE INDEX idx_hourly_activity_hour ON device.hourly_activity(activity_hour);

COMMENT ON TABLE device.hourly_activity IS 'Hourly activity summary. Merges hourlyCalories, hourlyIntensities, hourlySteps on (Id, ActivityHour). One row per user per hour. Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 7: minute_activity (Fact Table - Minute Grain)
-- ==========================================================
-- Source: minuteCaloriesNarrow, minuteIntensitiesNarrow,
--         minuteStepsNarrow, minuteMETsNarrow
--         (all merged on Id + ActivityMinute)
-- Wide-format files (minuteCaloriesWide, minuteIntensitiesWide,
-- minuteStepsWide) are the same data pivoted - NOT ingested.
-- Purpose: Minute-level activity for bout analysis and ML
-- ==========================================================
CREATE TABLE device.minute_activity (
    id                  BIGSERIAL       PRIMARY KEY,
    user_id             BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    activity_minute     TIMESTAMP       NOT NULL,
    steps               INTEGER         NOT NULL DEFAULT 0,
    calories            NUMERIC(10,6)   NOT NULL DEFAULT 0,
    intensity           SMALLINT        NOT NULL DEFAULT 0,
    mets                SMALLINT        NOT NULL DEFAULT 0,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_minute_activity UNIQUE (user_id, activity_minute),
    CONSTRAINT chk_minute_steps CHECK (steps >= 0),
    CONSTRAINT chk_minute_intensity CHECK (intensity BETWEEN 0 AND 3)
);

CREATE INDEX idx_minute_activity_user_minute ON device.minute_activity(user_id, activity_minute);

COMMENT ON TABLE device.minute_activity IS 'Minute-level activity. Merges 4 narrow-format CSVs: steps, calories, intensity, METs. Wide-format CSVs excluded (same data). One row per user per minute. Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 8: sleep_daily (Fact Table - Daily Grain)
-- ==========================================================
-- Source: sleepDay_merged.csv
-- Purpose: Daily sleep summary
-- ==========================================================
CREATE TABLE device.sleep_daily (
    id                      SERIAL      PRIMARY KEY,
    user_id                 BIGINT      NOT NULL REFERENCES device.user_profile(user_id),
    sleep_day               DATE        NOT NULL,
    total_sleep_records     INTEGER     NOT NULL DEFAULT 1,
    total_minutes_asleep    INTEGER     NOT NULL DEFAULT 0,
    total_time_in_bed       INTEGER     NOT NULL DEFAULT 0,
    created_at              TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_sleep_daily UNIQUE (user_id, sleep_day),
    CONSTRAINT chk_sleep_minutes CHECK (total_minutes_asleep >= 0),
    CONSTRAINT chk_bed_minutes CHECK (total_time_in_bed >= 0),
    CONSTRAINT chk_sleep_lte_bed CHECK (total_minutes_asleep <= total_time_in_bed)
);

CREATE INDEX idx_sleep_daily_user_date ON device.sleep_daily(user_id, sleep_day);

COMMENT ON TABLE device.sleep_daily IS 'Daily sleep summary from sleepDay_merged.csv. One row per user per sleep day. Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 9: sleep_minute (Fact Table - Minute Grain)
-- ==========================================================
-- Source: minuteSleep_merged.csv
-- Purpose: Minute-by-minute sleep stage tracking
-- ==========================================================
CREATE TABLE device.sleep_minute (
    id              BIGSERIAL       PRIMARY KEY,
    user_id         BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    log_id          BIGINT          NOT NULL,
    recorded_at     TIMESTAMP       NOT NULL,
    sleep_value     SMALLINT        NOT NULL,
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_sleep_minute UNIQUE (user_id, log_id, recorded_at),
    CONSTRAINT chk_sleep_value CHECK (sleep_value BETWEEN 1 AND 3)
);

CREATE INDEX idx_sleep_minute_user_time ON device.sleep_minute(user_id, recorded_at);
CREATE INDEX idx_sleep_minute_log ON device.sleep_minute(log_id);

COMMENT ON TABLE device.sleep_minute IS 'Minute-level sleep stage data from minuteSleep_merged.csv. sleep_value: 1=asleep, 2=restless, 3=awake. Linked to sleep sessions via log_id. Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 10: heartrate (Fact Table - Seconds Grain)
-- ==========================================================
-- Source: heartrate_seconds_merged.csv
-- Purpose: Second-level heart rate measurements
-- ==========================================================
CREATE TABLE device.heartrate (
    id              BIGSERIAL       PRIMARY KEY,
    user_id         BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    recorded_at     TIMESTAMP       NOT NULL,
    bpm             SMALLINT        NOT NULL,
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_heartrate UNIQUE (user_id, recorded_at),
    CONSTRAINT chk_bpm CHECK (bpm BETWEEN 30 AND 250)
);

CREATE INDEX idx_heartrate_user_time ON device.heartrate(user_id, recorded_at);

COMMENT ON TABLE device.heartrate IS 'Heart rate measurements at ~5-second intervals from heartrate_seconds_merged.csv. Only available from devices with HR sensor (14 users). Requires registered user_id (FK enforced).';

-- ==========================================================
-- TABLE 11: weight_log (Fact Table - Event Grain)
-- ==========================================================
-- Source: weightLogInfo_merged.csv
-- Purpose: Weight and body composition measurements
-- ==========================================================
CREATE TABLE device.weight_log (
    id                  SERIAL          PRIMARY KEY,
    user_id             BIGINT          NOT NULL REFERENCES device.user_profile(user_id),
    recorded_at         TIMESTAMP       NOT NULL,
    weight_kg           NUMERIC(6,2)    NOT NULL,
    weight_lbs          NUMERIC(6,2)    NOT NULL,
    fat_pct             NUMERIC(5,2)    NULL,
    bmi                 NUMERIC(5,2)    NOT NULL,
    is_manual_report    BOOLEAN         NOT NULL DEFAULT TRUE,
    log_id              BIGINT          NOT NULL,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_weight_log UNIQUE (user_id, log_id),
    CONSTRAINT chk_weight_kg CHECK (weight_kg > 0),
    CONSTRAINT chk_bmi CHECK (bmi > 0),
    CONSTRAINT chk_fat_pct CHECK (fat_pct IS NULL OR fat_pct BETWEEN 0 AND 100)
);

CREATE INDEX idx_weight_log_user_date ON device.weight_log(user_id, recorded_at);

COMMENT ON TABLE device.weight_log IS 'Weight and body composition logs from weightLogInfo_merged.csv. 8 users only. fat_pct is nullable (65% missing). Requires registered user_id (FK enforced).';

-- ==========================================================
-- NOTE: No seed data included.
-- Both device_type and ingestion_source are managed as
-- application data, inserted at runtime through the
-- application layer during admin setup and operations.
-- ==========================================================
```

---

## 4. Table Definitions & Properties

### Table 1: `device.ingestion_source` (Configuration)

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| source_id | SERIAL (PK) | NOT NULL | Auto-generated source identifier |
| source_name | VARCHAR(100) | NOT NULL | Human-readable name (e.g., "GCS Production") |
| storage_type | VARCHAR(20) | NOT NULL | Storage backend: `local`, `gcs`, `s3`, `azure_blob` |
| base_path | VARCHAR(500) | NOT NULL | Root path/URI for the storage location |
| user_folder_pattern | VARCHAR(100) | NOT NULL | Subfolder pattern per user. `{user_id}` is replaced at runtime |
| is_active | BOOLEAN | NOT NULL | Whether this source is currently active for ingestion |
| description | TEXT | NULL | Free-text description of this source |
| created_at | TIMESTAMP | NOT NULL | Record creation timestamp |
| updated_at | TIMESTAMP | NOT NULL | Last update timestamp |

**Source**: Application-managed (inserted by admin through the application)
**Unique key**: source_name
**Purpose**: Defines where user data folders are stored. Supports local filesystem, GCS, S3, and Azure Blob.

**Folder Structure Convention:**
```
{base_path}/
├── {user_id_1}/
│   ├── dailyActivity_merged.csv
│   ├── hourlyCalories_merged.csv
│   ├── hourlyIntensities_merged.csv
│   ├── hourlySteps_merged.csv
│   ├── minuteCaloriesNarrow_merged.csv
│   ├── minuteIntensitiesNarrow_merged.csv
│   ├── minuteStepsNarrow_merged.csv
│   ├── minuteMETsNarrow_merged.csv
│   ├── sleepDay_merged.csv
│   ├── minuteSleep_merged.csv
│   ├── heartrate_seconds_merged.csv
│   └── weightLogInfo_merged.csv
├── {user_id_2}/
│   ├── dailyActivity_merged.csv
│   └── ...
└── {user_id_N}/
    └── ...
```

**Storage Type Examples:**

| storage_type | base_path Example | Resolved User Folder |
|--------------|-------------------|---------------------|
| `gcs` | `gs://health-device-data/raw/` | `gs://health-device-data/raw/1503960366/` |
| `local` | `C:\device-data\raw\` | `C:\device-data\raw\1503960366\` |
| `local` | `/mnt/data/raw/` | `/mnt/data/raw/1503960366/` |
| `s3` | `s3://health-bucket/raw/` | `s3://health-bucket/raw/1503960366/` |
| `azure_blob` | `https://store.blob.core.windows.net/raw/` | `https://store.blob.core.windows.net/raw/1503960366/` |

---

### Table 2: `device.user_profile` (Dimension - Authentication)

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| user_id | BIGINT (PK) | NOT NULL | Wearable device user identifier (from Id column in CSVs) |
| email | VARCHAR(255) | NOT NULL | User login email address (unique, validated format) |
| full_name | VARCHAR(255) | NOT NULL | User's full display name |
| date_of_birth | DATE | NULL | Optional, used for age-based health calculations |
| gender | VARCHAR(10) | NULL | Optional, used for BMR/calorie estimation |
| ingestion_source_id | INTEGER (FK) | NULL | References device.ingestion_source - where this user's data folder is |
| created_at | TIMESTAMP | NOT NULL | Account creation timestamp (registration time) |
| updated_at | TIMESTAMP | NOT NULL | Last profile update timestamp |

**Source**: Application registration / identity provider
**Unique keys**: user_id (PK), email (unique)
**Expected rows**: 33 (current dataset) + growth
**Prerequisite**: Must exist BEFORE any device pairing or data ingestion for this user

**Registration-First Enforcement:**
```
User Registration → user_profile row created (email, full_name, ingestion_source_id)
         ↓
Device Pairing   → user_device row created (links user to device type)
         ↓
Device Sync      → fact table rows created (daily_activity, heartrate, etc.)
```

If a CSV file contains a user_id not found in `user_profile`, those rows are **rejected** and routed to the `rejected/` zone. No auto-provisioning of users occurs.

---

### Table 3: `device.device_type` (Reference / Lookup)

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| device_type_id | SERIAL (PK) | NOT NULL | Auto-generated device type identifier |
| manufacturer | VARCHAR(100) | NOT NULL | Device manufacturer (Fitbit, Apple, Garmin, etc.) |
| model | VARCHAR(100) | NOT NULL | Device model name (Charge HR, Surge, etc.) |
| has_hr_sensor | BOOLEAN | NOT NULL | Whether device has heart rate sensor |
| has_gps | BOOLEAN | NOT NULL | Whether device has GPS |
| has_sleep_tracking | BOOLEAN | NOT NULL | Whether device supports sleep tracking |
| has_weight_sync | BOOLEAN | NOT NULL | Whether device syncs weight (smart scales) |
| release_year | INTEGER | NULL | Year device was released |
| created_at | TIMESTAMP | NOT NULL | Record creation timestamp |

**Source**: Application-managed reference data (inserted by admin through the application)
**Unique key**: (manufacturer, model)
**Purpose**: Explains data availability - e.g., why only 14/33 users have HR data (only HR-sensor devices produce it)

---

### Table 4: `device.user_device` (Junction / Bridge)

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| id | SERIAL (PK) | NOT NULL | Auto-generated identifier |
| user_id | BIGINT (FK) | NOT NULL | References device.user_profile |
| device_type_id | INTEGER (FK) | NOT NULL | References device.device_type |
| device_serial | VARCHAR(100) | NULL | Optional device serial number |
| registered_at | DATE | NOT NULL | Date device was paired (after user registration) |
| deactivated_at | DATE | NULL | Date device was deactivated (NULL if active) |
| is_active | BOOLEAN | NOT NULL | Whether device is currently active |
| created_at | TIMESTAMP | NOT NULL | Record creation timestamp |

**Source**: Device pairing step (after user registration, before data sync)
**Unique key**: (user_id, device_type_id, registered_at)
**Purpose**: Tracks which devices each user owns, supports device upgrades and multi-device users

---

### Why Device Type Lives in a Separate Table (Not on user_profile)

> **Design Decision**: Device type is stored in its own `device.device_type` reference table linked through the `device.user_device` junction table, rather than as a column on `user_profile`. This is the best design because:
>
> 1. **One user, many devices**: A user may upgrade from Fitbit Charge to Fitbit Surge. A single column on `user_profile` only captures the latest device.
>
> 2. **Device capabilities drive data availability**: The `has_hr_sensor`, `has_sleep_tracking`, and `has_weight_sync` flags on `device_type` explain why only 14/33 users have heart rate data and only 8/33 have weight data - their devices didn't support those features.
>
> 3. **Multi-vendor extensibility**: Storing device type as a normalized table allows the system to support Apple Watch, Garmin, Samsung, and future devices without schema changes.
>
> 4. **Historical tracking**: The `user_device` junction table with `registered_at` / `deactivated_at` preserves the full device ownership timeline.
>
> 5. **Query convenience**: To find all users with HR-capable devices:
> ```sql
> SELECT up.user_id, up.full_name, dt.manufacturer, dt.model
> FROM device.user_profile up
> JOIN device.user_device ud ON up.user_id = ud.user_id
> JOIN device.device_type dt ON ud.device_type_id = dt.device_type_id
> WHERE dt.has_hr_sensor = TRUE AND ud.is_active = TRUE;
> ```

---

### Table 5: `device.daily_activity` (Fact - Daily)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | SERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| activity_date | DATE | NOT NULL | ActivityDate | Date of activity |
| total_steps | INTEGER | NOT NULL | TotalSteps | Daily step count |
| total_distance | NUMERIC(10,4) | NOT NULL | TotalDistance | Distance in km |
| tracker_distance | NUMERIC(10,4) | NOT NULL | TrackerDistance | Tracker-measured distance |
| logged_activities_distance | NUMERIC(10,4) | NOT NULL | LoggedActivitiesDistance | Manually logged distance |
| very_active_distance | NUMERIC(10,4) | NOT NULL | VeryActiveDistance | Distance during vigorous activity |
| moderately_active_distance | NUMERIC(10,4) | NOT NULL | ModeratelyActiveDistance | Distance during moderate activity |
| light_active_distance | NUMERIC(10,4) | NOT NULL | LightActiveDistance | Distance during light activity |
| sedentary_active_distance | NUMERIC(10,4) | NOT NULL | SedentaryActiveDistance | Distance during sedentary |
| very_active_minutes | INTEGER | NOT NULL | VeryActiveMinutes | Minutes of vigorous activity |
| fairly_active_minutes | INTEGER | NOT NULL | FairlyActiveMinutes | Minutes of moderate activity |
| lightly_active_minutes | INTEGER | NOT NULL | LightlyActiveMinutes | Minutes of light activity |
| sedentary_minutes | INTEGER | NOT NULL | SedentaryMinutes | Minutes of sedentary time |
| calories | INTEGER | NOT NULL | Calories | Total calories burned |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source files**: dailyActivity_merged.csv (also subsumes dailyCalories, dailySteps, dailyIntensities)
**Unique key**: (user_id, activity_date)
**Expected rows**: ~940

---

### Table 6: `device.hourly_activity` (Fact - Hourly)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | SERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| activity_hour | TIMESTAMP | NOT NULL | ActivityHour | Hour timestamp |
| step_total | INTEGER | NOT NULL | StepTotal (hourlySteps) | Hourly step count |
| calories | INTEGER | NOT NULL | Calories (hourlyCalories) | Hourly calories burned |
| total_intensity | INTEGER | NOT NULL | TotalIntensity (hourlyIntensities) | Sum of minute intensities in hour |
| average_intensity | NUMERIC(8,6) | NOT NULL | AverageIntensity (hourlyIntensities) | Average intensity in hour |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source files**: hourlySteps + hourlyCalories + hourlyIntensities (merged on Id + ActivityHour)
**Unique key**: (user_id, activity_hour)
**Expected rows**: ~22,099

---

### Table 7: `device.minute_activity` (Fact - Minute)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | BIGSERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| activity_minute | TIMESTAMP | NOT NULL | ActivityMinute | Minute timestamp |
| steps | INTEGER | NOT NULL | Steps (minuteStepsNarrow) | Steps in this minute |
| calories | NUMERIC(10,6) | NOT NULL | Calories (minuteCaloriesNarrow) | Calories burned in this minute |
| intensity | SMALLINT | NOT NULL | Intensity (minuteIntensitiesNarrow) | Activity intensity (0-3) |
| mets | SMALLINT | NOT NULL | METs (minuteMETsNarrow) | Metabolic equivalents x10 |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source files**: minuteStepsNarrow + minuteCaloriesNarrow + minuteIntensitiesNarrow + minuteMETsNarrow (merged on Id + ActivityMinute)
**Skipped files**: minuteCaloriesWide, minuteIntensitiesWide, minuteStepsWide (same data in pivoted format)
**Unique key**: (user_id, activity_minute)
**Expected rows**: ~1,325,580

---

### Table 8: `device.sleep_daily` (Fact - Daily)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | SERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| sleep_day | DATE | NOT NULL | SleepDay | Date of sleep record |
| total_sleep_records | INTEGER | NOT NULL | TotalSleepRecords | Number of sleep sessions |
| total_minutes_asleep | INTEGER | NOT NULL | TotalMinutesAsleep | Total minutes asleep |
| total_time_in_bed | INTEGER | NOT NULL | TotalTimeInBed | Total minutes in bed |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source file**: sleepDay_merged.csv
**Unique key**: (user_id, sleep_day)
**Expected rows**: ~413

---

### Table 9: `device.sleep_minute` (Fact - Minute)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | BIGSERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| log_id | BIGINT | NOT NULL | logId | Sleep session identifier |
| recorded_at | TIMESTAMP | NOT NULL | date | Minute timestamp |
| sleep_value | SMALLINT | NOT NULL | value | 1=asleep, 2=restless, 3=awake |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source file**: minuteSleep_merged.csv
**Unique key**: (user_id, log_id, recorded_at)
**Expected rows**: ~188,521

---

### Table 10: `device.heartrate` (Fact - Seconds)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | BIGSERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| recorded_at | TIMESTAMP | NOT NULL | Time | Timestamp (~5 second intervals) |
| bpm | SMALLINT | NOT NULL | Value | Heart rate in beats per minute |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source file**: heartrate_seconds_merged.csv
**Unique key**: (user_id, recorded_at)
**Expected rows**: ~2,483,658

---

### Table 11: `device.weight_log` (Fact - Event)

| Column | Type | Nullable | Source CSV Column | Description |
|--------|------|----------|-------------------|-------------|
| id | SERIAL (PK) | NOT NULL | (generated) | Surrogate key |
| user_id | BIGINT (FK) | NOT NULL | Id | References device.user_profile |
| recorded_at | TIMESTAMP | NOT NULL | Date | Timestamp of measurement |
| weight_kg | NUMERIC(6,2) | NOT NULL | WeightKg | Weight in kilograms |
| weight_lbs | NUMERIC(6,2) | NOT NULL | WeightPounds | Weight in pounds |
| fat_pct | NUMERIC(5,2) | NULL | Fat | Body fat percentage (65% missing) |
| bmi | NUMERIC(5,2) | NOT NULL | BMI | Body mass index |
| is_manual_report | BOOLEAN | NOT NULL | IsManualReport | True if manually entered |
| log_id | BIGINT | NOT NULL | LogId | Source log identifier |
| created_at | TIMESTAMP | NOT NULL | (generated) | Ingestion timestamp |

**Source file**: weightLogInfo_merged.csv
**Unique key**: (user_id, log_id)
**Expected rows**: ~67

---

## 5. Entity Relationship Diagram

### ER Diagram (Text-Based)

```
┌─────────────────────────────┐
│  device.ingestion_source    │
│─────────────────────────────│
│ PK  source_id      SERIAL  │
│     source_name     VARCHAR │
│     storage_type    VARCHAR │
│     base_path       VARCHAR │
│     user_folder_    VARCHAR │
│       pattern               │
│     is_active       BOOL   │
│     description     TEXT    │
└──────────┬──────────────────┘
           │  1
           │
           │                              ┌─────────────────────────────┐
           │                              │     device.device_type      │
           │                              │─────────────────────────────│
           │                              │ PK  device_type_id  SERIAL │
           │                              │     manufacturer    VARCHAR│
           │                              │     model           VARCHAR│
           │                              │     has_hr_sensor    BOOL  │
           │                              │     has_gps          BOOL  │
           │                              │     has_sleep_tracking BOOL│
           │                              │     has_weight_sync  BOOL  │
           │                              │     release_year     INT   │
           │                              └──────────┬──────────────────┘
           │                                         │  1
           │                                         │
           ▼  N                                      │
┌─────────────────────────────┐                      │
│    device.user_profile      │                      │
│─────────────────────────────│                      │
│ PK  user_id       BIGINT   │                      │
│     email          VARCHAR  │                      │
│     full_name      VARCHAR  │                      │
│     date_of_birth  DATE     │                      │
│     gender         VARCHAR  │                      │
│ FK  ingestion_     INTEGER  │                      │
│       source_id             │                      │
│     created_at     TIMESTAMP│                      │
│     updated_at     TIMESTAMP│                      │
└──────────┬──────────────────┘                      │
           │                                         │
           │  1                                      │
           │                                         │
           │     ┌───────────────────────────────┐   │
           │     │     device.user_device        │   │
           │     │───────────────────────────────│   │
           ├────→│ PK  id             SERIAL     │←──┘
           │  N  │ FK  user_id        BIGINT     │  N
           │     │ FK  device_type_id INTEGER    │
           │     │     device_serial   VARCHAR    │
           │     │     registered_at   DATE       │
           │     │     deactivated_at  DATE       │
           │     │     is_active       BOOL       │
           │     └───────────────────────────────┘
           │
           │  1
           │
    ┌──────┼──────────────────────────────────────────────────────┐
    │      │              │            │           │              │
    │      │              │            │           │              │
    ▼      ▼              ▼            ▼           ▼              ▼
┌────────┐┌────────┐┌──────────┐┌──────────┐┌──────────┐┌────────┐┌────────┐
│ daily  ││ hourly ││ minute   ││heartrate ││ sleep    ││ sleep  ││ weight │
│activity││activity││ activity ││          ││ daily    ││ minute ││  log   │
│────────││────────││──────────││──────────││──────────││────────││────────│
│PK id   ││PK id   ││PK id     ││PK id     ││PK id     ││PK id   ││PK id   │
│FK user ││FK user ││FK user   ││FK user   ││FK user   ││FK user ││FK user │
│  _id   ││  _id   ││  _id     ││  _id     ││  _id     ││  _id   ││  _id   │
│activity││activity││activity_ ││recorded_ ││sleep_day ││log_id  ││recorded│
│ _date  ││ _hour  ││ minute   ││ at       ││total_min ││recorded││ _at    │
│steps   ││steps   ││steps     ││bpm       ││ _asleep  ││ _at    ││weight  │
│distance││calories││calories  ││          ││time_in   ││sleep_  ││bmi     │
│minutes ││intensty││intensity ││          ││ _bed     ││ value  ││fat_pct │
│calories││        ││mets      ││          ││          ││        ││log_id  │
└────────┘└────────┘└──────────┘└──────────┘└──────────┘└────────┘└────────┘

  DAILY     HOURLY     MINUTE     SECONDS     DAILY      MINUTE     EVENT
  ~940     ~22,099   ~1,325,580  ~2,483,658    ~413     ~188,521      ~67
```

### Relationships

```
device.ingestion_source (1) ──────< (N) device.user_profile
    FK: user_profile.ingestion_source_id → ingestion_source.source_id

device.user_profile (1) ──────< (N) device.user_device
    FK: user_device.user_id → user_profile.user_id

device.device_type (1) ──────< (N) device.user_device
    FK: user_device.device_type_id → device_type.device_type_id

device.user_profile (1) ──────< (N) device.daily_activity
    FK: daily_activity.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.hourly_activity
    FK: hourly_activity.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.minute_activity
    FK: minute_activity.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.heartrate
    FK: heartrate.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.sleep_daily
    FK: sleep_daily.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.sleep_minute
    FK: sleep_minute.user_id → user_profile.user_id

device.user_profile (1) ──────< (N) device.weight_log
    FK: weight_log.user_id → user_profile.user_id
```

### User Onboarding & Data Flow Lifecycle

```
STEP 1: USER REGISTRATION
─────────────────────────────────────────────────────────
  User signs up with email + name
       │
       ▼
  INSERT INTO device.user_profile
    (user_id, email, full_name, ingestion_source_id)
       │
       │  user_profile row MUST exist before Step 2

STEP 2: DEVICE PAIRING
─────────────────────────────────────────────────────────
  User selects/pairs their wearable device
       │
       ▼
  INSERT INTO device.user_device
    (user_id, device_type_id, registered_at)
       │
       │  user_device row MUST exist before Step 3

STEP 3: DATA SYNC (Ingestion)
─────────────────────────────────────────────────────────
  Device exports CSVs to user's data folder
       │
       ▼
  Pipeline reads from:
    ingestion_source.base_path + user_folder_pattern(user_id)
       │
       ▼
  Validates user_id EXISTS in user_profile
    ├── YES → UPSERT into fact tables
    └── NO  → REJECT rows → move to rejected/ zone
```

### Cross-Table Analytical Joins

```
-- User login → data access flow
user_profile (email login) → user_id → all fact tables

-- User → data source location
user_profile → ingestion_source → base_path + user_folder_pattern

-- Device capability → data availability
user_profile → user_device → device_type.has_hr_sensor → heartrate data expected?

-- Activity hierarchy drill-down
daily_activity ← JOIN → hourly_activity
    ON (user_id, activity_date = DATE(activity_hour))

hourly_activity ← JOIN → minute_activity
    ON (user_id, activity_hour = DATE_TRUNC('hour', activity_minute))

-- Sleep correlation
daily_activity ← JOIN → sleep_daily
    ON (user_id, activity_date = sleep_day)

-- Heart rate + activity correlation
minute_activity ← JOIN → heartrate
    ON (user_id, activity_minute = DATE_TRUNC('minute', recorded_at))

-- Weight trend correlation
daily_activity ← JOIN → weight_log
    ON (user_id, activity_date = DATE(recorded_at))

-- Sleep detail drill-down
sleep_daily ← JOIN → sleep_minute
    ON (user_id) + date overlap

-- Resolve user data folder path
SELECT up.user_id, up.email,
       isrc.storage_type,
       isrc.base_path || REPLACE(isrc.user_folder_pattern, '{user_id}', up.user_id::TEXT) AS user_data_folder
FROM device.user_profile up
JOIN device.ingestion_source isrc ON up.ingestion_source_id = isrc.source_id;
```

### Source File to Table Mapping

```
┌─────────────────────────────────┐     ┌─────────────────────────────┐
│    USER DATA FOLDER             │     │     DATABASE TABLES         │
│    {base_path}/{user_id}/       │     │─────────────────────────────│
│─────────────────────────────────│     │                             │
│                                 │     │ device.ingestion_source     │
│                                 │     │   (admin operations)        │
│                                 │     │                             │
│                                 │     │ device.user_profile         │
│                                 │     │   (from app registration)   │
│                                 │     │                             │
│                                 │     │ device.device_type          │
│                                 │     │   (admin operations)        │
│                                 │     │                             │
│                                 │     │ device.user_device          │
│                                 │     │   (from device pairing)     │
│                                 │     │                             │
│ dailyActivity_merged.csv ────────────→│ device.daily_activity       │
│ dailyCalories_merged.csv ───┐   │     │   (15 columns from          │
│ dailySteps_merged.csv ──────┤   │     │    dailyActivity subsumes   │
│ dailyIntensities_merged.csv ┘   │     │    these 3 files)           │
│                                 │     │                             │
│ hourlyCalories_merged.csv ──┐   │     │                             │
│ hourlySteps_merged.csv ─────┤───────→│ device.hourly_activity      │
│ hourlyIntensities_merged.csv┘   │     │   (merged on Id+Hour)       │
│                                 │     │                             │
│ minuteCaloriesNarrow.csv ───┐   │     │                             │
│ minuteStepsNarrow.csv ──────┤───────→│ device.minute_activity      │
│ minuteIntensitiesNarrow.csv ┤   │     │   (merged on Id+Minute)     │
│ minuteMETsNarrow.csv ───────┘   │     │                             │
│                                 │     │                             │
│ minuteCaloriesWide.csv ─────┐   │     │                             │
│ minuteStepsWide.csv ────────┤───────→│ (SKIPPED: redundant with    │
│ minuteIntensitiesWide.csv ──┘   │     │  narrow-format files)       │
│                                 │     │                             │
│ sleepDay_merged.csv ─────────────────→│ device.sleep_daily          │
│                                 │     │                             │
│ minuteSleep_merged.csv ──────────────→│ device.sleep_minute         │
│                                 │     │                             │
│ heartrate_seconds_merged.csv ────────→│ device.heartrate            │
│                                 │     │                             │
│ weightLogInfo_merged.csv ────────────→│ device.weight_log           │
│                                 │     │                             │
└─────────────────────────────────┘     └─────────────────────────────┘

  18 Source Files     ──→      11 Database Tables
  (7 redundant/merged)         (7 fact + 4 dimension/configuration)
```

---

## 6. Ingestion Pipeline Architecture

### High-Level Architecture

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│ User Data    │    │ Configurable │    │ Cloud        │    │ Dataflow     │    │ Cloud SQL    │
│ Folders      │    │ Storage      │    │ Functions    │    │ /Dataproc    │    │ PostgreSQL   │
│ (Per-User)   │───→│ (GCS/Local)  │───→│ (Trigger)    │───→│ (Transform)  │───→│ (Target)     │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
                         │                    │                    │                    │
                   ┌─────┴─────┐        ┌────┴─────┐       ┌─────┴─────┐        ┌─────┴─────┐
                   │ Per-user  │        │ Validate │       │ Parse     │        │ Schema    │
                   │ folders   │        │ User Reg │       │ Transform │        │ device.*  │
                   │ from      │        │ + File   │       │ Merge     │        │ 11 tables │
                   │ ingestion │        │ Format   │       │ Dedupe    │        └───────────┘
                   │ _source   │        │ Schema   │       │ Load      │
                   └───────────┘        └──────────┘       └───────────┘
```

### Detailed Pipeline Flow

```
                    GOOGLE CLOUD PLATFORM
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              CONFIGURABLE STORAGE SOURCE                        │   │
│  │              (Defined in device.ingestion_source)               │   │
│  │                                                                 │   │
│  │  Storage Type: gcs | local | s3 | azure_blob                   │   │
│  │  Base Path:    Configurable per ingestion_source record         │   │
│  │                                                                 │   │
│  │  Example (GCS):                                                 │   │
│  │  gs://health-device-data/raw/                                   │   │
│  │  ├── 1503960366/              ← User 1503960366's folder       │   │
│  │  │   ├── dailyActivity_merged.csv                               │   │
│  │  │   ├── hourlyCalories_merged.csv                              │   │
│  │  │   ├── heartrate_seconds_merged.csv                           │   │
│  │  │   └── ... (up to 18 files per user)                          │   │
│  │  ├── 2026352035/              ← User 2026352035's folder       │   │
│  │  │   ├── dailyActivity_merged.csv                               │   │
│  │  │   └── ...                                                    │   │
│  │  └── {user_id_N}/            ← One folder per registered user  │   │
│  │                                                                 │   │
│  │  Example (Local):                                               │   │
│  │  C:\device-data\raw\                                            │   │
│  │  ├── 1503960366\                                                │   │
│  │  │   ├── dailyActivity_merged.csv                               │   │
│  │  │   └── ...                                                    │   │
│  │  └── {user_id_N}\                                               │   │
│  │                                                                 │   │
│  │  Pipeline Zones (within base_path parent):                      │   │
│  │  ├── raw/{user_id}/       ← CSV files land here from device    │   │
│  │  ├── staging/{user_id}/   ← Validated & cleaned files          │   │
│  │  ├── archive/{user_id}/   ← Successfully processed files       │   │
│  │  └── rejected/{user_id}/  ← Failed files for manual review     │   │
│  └──────────┬──────────────────────────────────────────────────────┘   │
│             │                                                           │
│             │  New file detected (GCS event / filesystem watcher)       │
│             ▼                                                           │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │           CLOUD FUNCTIONS (Trigger Layer)                 │          │
│  │                                                          │          │
│  │  Function: device_file_router                            │          │
│  │  ┌────────────────────────────────────────────────────┐  │          │
│  │  │ 1. Detect new file in {base_path}/{user_id}/      │  │          │
│  │  │ 2. Extract user_id from folder path               │  │          │
│  │  │ 3. VERIFY user_id exists in device.user_profile   │  │          │
│  │  │    ├── NOT FOUND → move file to rejected/{user_id}│  │          │
│  │  │    │              log: "Unregistered user"         │  │          │
│  │  │    │              STOP processing                  │  │          │
│  │  │    └── FOUND → continue                           │  │          │
│  │  │ 4. Validate filename against expected patterns    │  │          │
│  │  │ 5. Read header row, validate column schema        │  │          │
│  │  │ 6. Route to appropriate Dataflow pipeline         │  │          │
│  │  │ 7. Log event to application logs                    │  │          │
│  │  └────────────────────────────────────────────────────┘  │          │
│  └──────────┬───────────────────────────────────────────────┘          │
│             │                                                           │
│             │  Triggers appropriate pipeline                            │
│             ▼                                                           │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │        CLOUD DATAFLOW / APACHE BEAM (ETL Engine)         │          │
│  │                                                          │          │
│  │  Pipeline: device_etl_pipeline                           │          │
│  │                                                          │          │
│  │  STEP 1: RESOLVE SOURCE                                  │          │
│  │  ┌──────────────────────────────────────────┐            │          │
│  │  │ Read ingestion_source config from DB     │            │          │
│  │  │ Resolve storage adapter (GCS/Local/S3)   │            │          │
│  │  │ Build user folder path:                  │            │          │
│  │  │   base_path + user_folder_pattern(uid)   │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 2: READ                                            │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ Read CSV from user's folder              │            │          │
│  │  │ Parse headers, detect encoding           │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 3: VALIDATE USER REGISTRATION                      │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ Extract user_id from CSV Id column       │            │          │
│  │  │ Query: SELECT 1 FROM user_profile        │            │          │
│  │  │        WHERE user_id = ?                 │            │          │
│  │  │ NOT FOUND → REJECT entire file           │            │          │
│  │  │             Move to rejected/ zone       │            │          │
│  │  │             Alert: "Unregistered user"   │            │          │
│  │  │ FOUND → continue to schema validation    │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 4: VALIDATE SCHEMA                                 │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ Schema validation (column names & types) │            │          │
│  │  │ Null/empty checks on required fields     │            │          │
│  │  │ Date format parsing (M/D/YYYY mixed)     │            │          │
│  │  │ Range checks (BPM 30-250, steps >= 0)    │            │          │
│  │  │ Route invalid rows to rejected/          │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 5: TRANSFORM                                       │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ Map CSV columns to DB column names       │            │          │
│  │  │ Standardize dates → ISO 8601             │            │          │
│  │  │ Merge hourly files (Steps+Cal+Intensity) │            │          │
│  │  │ Merge minute files (Steps+Cal+Int+METs)  │            │          │
│  │  │ Skip wide-format CSVs (redundant)        │            │          │
│  │  │ Deduplicate on (user_id, timestamp)      │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 6: LOAD                                            │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ UPSERT into Cloud SQL PostgreSQL         │            │          │
│  │  │ ON CONFLICT (natural key) DO UPDATE      │            │          │
│  │  │ Batch size: 5000 rows per transaction    │            │          │
│  │  │ FK constraint enforces registered users  │            │          │
│  │  └──────────────┬───────────────────────────┘            │          │
│  │                 │                                         │          │
│  │  STEP 7: POST-LOAD                                       │          │
│  │  ┌──────────────┴───────────────────────────┐            │          │
│  │  │ Move processed CSV to archive/{user_id}/ │            │          │
│  │  │ Run row count validation                 │            │          │
│  │  │ Update user_profile.updated_at           │            │          │
│  │  │ Send notification to Pub/Sub             │            │          │
│  │  └──────────────────────────────────────────┘            │          │
│  └──────────────────────────────────────────────────────────┘          │
│             │                                                           │
│             ▼                                                           │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │              CLOUD SQL - PostgreSQL                       │          │
│  │                                                          │          │
│  │  Database: health_device_db                              │          │
│  │  Schema:   device                                        │          │
│  │                                                          │          │
│  │  ┌────────────────┐  ┌────────────────┐                  │          │
│  │  │ingestion_source│  │ device_type    │                  │          │
│  │  │ (config)       │  │ (12 rows)      │                  │          │
│  │  └────────────────┘  └────────────────┘                  │          │
│  │  ┌────────────────┐  ┌────────────────┐                  │          │
│  │  │ user_profile   │  │ user_device    │                  │          │
│  │  │ (33 rows)      │  │ (33+ rows)     │                  │          │
│  │  └────────────────┘  └────────────────┘                  │          │
│  │  ┌────────────────┐  ┌────────────────┐                  │          │
│  │  │ daily_activity │  │ hourly_activity│                  │          │
│  │  │ (940 rows)     │  │ (22K rows)     │                  │          │
│  │  └────────────────┘  └────────────────┘                  │          │
│  │  ┌────────────────┐  ┌────────────────┐                  │          │
│  │  │ minute_activity│  │ heartrate      │                  │          │
│  │  │ (1.3M rows)    │  │ (2.5M rows)    │                  │          │
│  │  └────────────────┘  └────────────────┘                  │          │
│  ��  ┌────────────────┐  ┌────────────────┐                  │          │
│  │  │ sleep_daily    │  │ sleep_minute   │                  │          │
│  │  │ (413 rows)     │  │ (188K rows)    │                  │          │
│  │  └────────────────┘  └────────────────┘                  │          │
│  │  ┌────────────────┐                                      │          │
│  │  │ weight_log     │                                      │          │
│  │  │ (67 rows)      │                                      │          │
│  │  └────────────────┘                                      │          │
│  └──────────────────────────────────────────────────────────┘          │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │              MONITORING & OBSERVABILITY                    │          │
│  │                                                          │          │
│  │  Pub/Sub          → Pipeline completion notifications    │          │
│  │  Error Reporting  → Alerts on unregistered user rejects  │          │
│  │                     Alerts on schema/validation failures │          │
│  └──────────────────────────────────────────────────────────┘          │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Pipeline Implementation Details

### 7.1 Storage Source Resolution

The pipeline reads storage configuration from `device.ingestion_source` at startup:

```sql
-- Get active ingestion source configuration
SELECT source_id, source_name, storage_type, base_path, user_folder_pattern
FROM device.ingestion_source
WHERE is_active = TRUE;
```

**Storage Adapter Pattern:**

```
storage_type = 'gcs'        → Use Google Cloud Storage client (gs:// protocol)
storage_type = 'local'      → Use local filesystem reader
storage_type = 's3'         → Use AWS S3 client (s3:// protocol)
storage_type = 'azure_blob' → Use Azure Blob Storage client
```

**User Folder Path Resolution:**

```
user_data_path = base_path + REPLACE(user_folder_pattern, '{user_id}', user_id)

Examples:
  GCS:   gs://health-device-data/raw/ + 1503960366 → gs://health-device-data/raw/1503960366/
  Local: C:\device-data\raw\          + 1503960366 → C:\device-data\raw\1503960366\
  S3:    s3://health-bucket/raw/      + 1503960366 → s3://health-bucket/raw/1503960366/
```

### 7.2 File Routing Logic

The Cloud Function routes each CSV to its target table based on filename pattern:

| Filename Pattern | Pipeline Action | Target Table |
|------------------|-----------------|--------------|
| `dailyActivity_*.csv` | Direct load (15 columns) | `device.daily_activity` |
| `dailyCalories_*.csv` | **SKIP** - subset of dailyActivity | *(none)* |
| `dailySteps_*.csv` | **SKIP** - subset of dailyActivity | *(none)* |
| `dailyIntensities_*.csv` | **SKIP** - subset of dailyActivity | *(none)* |
| `hourlyCalories_*.csv` | Stage -> merge with hourlySteps + hourlyIntensities | `device.hourly_activity` |
| `hourlyIntensities_*.csv` | Stage -> merge with hourlySteps + hourlyCalories | `device.hourly_activity` |
| `hourlySteps_*.csv` | Stage -> merge with hourlyCalories + hourlyIntensities | `device.hourly_activity` |
| `minuteCaloriesNarrow_*.csv` | Stage -> merge with other minute narrows | `device.minute_activity` |
| `minuteIntensitiesNarrow_*.csv` | Stage -> merge with other minute narrows | `device.minute_activity` |
| `minuteStepsNarrow_*.csv` | Stage -> merge with other minute narrows | `device.minute_activity` |
| `minuteMETsNarrow_*.csv` | Stage -> merge with other minute narrows | `device.minute_activity` |
| `minuteCaloriesWide_*.csv` | **SKIP** - redundant wide format | *(none)* |
| `minuteIntensitiesWide_*.csv` | **SKIP** - redundant wide format | *(none)* |
| `minuteStepsWide_*.csv` | **SKIP** - redundant wide format | *(none)* |
| `sleepDay_*.csv` | Direct load (5 columns) | `device.sleep_daily` |
| `minuteSleep_*.csv` | Direct load (4 columns) | `device.sleep_minute` |
| `heartrate_seconds_*.csv` | Direct load (3 columns) | `device.heartrate` |
| `weightLogInfo_*.csv` | Direct load with null handling (Fat) | `device.weight_log` |

### 7.3 Merge Strategy for Multi-File Tables

**Hourly Activity (3 files -> 1 table):**
```
hourlySteps     ──┐
                  ├── FULL OUTER JOIN ON (Id, ActivityHour) ──→ hourly_activity
hourlyCalories  ──┤
                  │
hourlyIntensity ──┘
```

**Minute Activity (4 files -> 1 table):**
```
minuteStepsNarrow       ──┐
                          ├── FULL OUTER JOIN ON (Id, ActivityMinute) ──→ minute_activity
minuteCaloriesNarrow    ──┤
                          │
minuteIntensitiesNarrow ──┤
                          │
minuteMETsNarrow        ──┘
```

### 7.4 Registration-First Enforcement (No Auto-Provisioning)

The pipeline strictly enforces the registration-first lifecycle. **No users are auto-created from CSV data.** The user must register through the application before any data can be ingested.

**Enforcement at two levels:**

**Level 1: Cloud Function (Early Rejection)**
```
File arrives at: {base_path}/{user_id}/dailyActivity_merged.csv
                                ↑
                        Extract user_id from folder name

Query: SELECT 1 FROM device.user_profile WHERE user_id = {extracted_user_id}

├── NOT FOUND → Move entire file to rejected/{user_id}/
│               Log: "REJECTED: user_id {id} not registered. File: {filename}"
│               Alert sent via error reporting
│               Pipeline STOPS for this file
│
└── FOUND → Proceed to Dataflow pipeline
```

**Level 2: PostgreSQL FK Constraint (Final Safety Net)**
```sql
-- All fact tables have FK to user_profile
-- INSERT will fail if user_id does not exist in user_profile

INSERT INTO device.daily_activity (user_id, activity_date, ...)
VALUES (9999999999, '2016-04-12', ...);
-- ERROR: insert or update on table "daily_activity" violates
-- foreign key constraint "daily_activity_user_id_fkey"
-- Detail: Key (user_id)=(9999999999) is not present in table "user_profile".
```

**Registration SQL (Application Layer):**

```sql
-- Step 1: User registers via application (email + name)
INSERT INTO device.user_profile (user_id, email, full_name, ingestion_source_id)
VALUES (
    1503960366,
    'john.doe@example.com',
    'John Doe',
    (SELECT source_id FROM device.ingestion_source WHERE source_name = 'GCS Production')
);

-- Step 2: User pairs a device (after login)
INSERT INTO device.user_device (user_id, device_type_id, registered_at)
VALUES (
    1503960366,
    (SELECT device_type_id FROM device.device_type WHERE manufacturer = 'Fitbit' AND model = 'Charge HR'),
    CURRENT_DATE
);

-- Step 3: Device begins syncing data → CSVs arrive in user's folder
-- Pipeline can now ingest data for user_id 1503960366
```

**Querying a user's data folder path:**

```sql
-- Resolve where a user's data folder is located
SELECT up.user_id,
       up.email,
       up.full_name,
       isrc.source_name,
       isrc.storage_type,
       isrc.base_path,
       isrc.base_path || REPLACE(isrc.user_folder_pattern, '{user_id}', up.user_id::TEXT)
           AS user_data_folder
FROM device.user_profile up
JOIN device.ingestion_source isrc ON up.ingestion_source_id = isrc.source_id;

-- Example output:
-- user_id    | 1503960366
-- email      | john.doe@example.com
-- full_name  | John Doe
-- source_name| GCS Production
-- storage_type| gcs
-- base_path  | gs://health-device-data/raw/
-- user_data_folder | gs://health-device-data/raw/1503960366
```

### 7.5 Load Strategy: UPSERT

All fact table loads use `INSERT ... ON CONFLICT DO UPDATE` to handle re-processing:

```sql
-- Example: daily_activity upsert
INSERT INTO device.daily_activity (
    user_id, activity_date, total_steps, total_distance, ..., calories
)
VALUES ($1, $2, $3, $4, ..., $15)
ON CONFLICT (user_id, activity_date)
DO UPDATE SET
    total_steps = EXCLUDED.total_steps,
    total_distance = EXCLUDED.total_distance,
    ...,
    calories = EXCLUDED.calories;
```

---

## 8. Data Quality & Validation Rules

### 8.1 Pre-Ingestion Validation (Registration Check)

| Check | Rule | Action on Failure |
|-------|------|-------------------|
| User exists | user_id from folder path must exist in `device.user_profile` | **REJECT entire file** -> `rejected/{user_id}/` |
| Device paired | user_id must have active row in `device.user_device` | **WARN** (log warning, allow ingestion) |
| Source active | `ingestion_source.is_active` must be TRUE | **SKIP** source entirely |

### 8.2 Schema Validation (Pre-Load)

| Check | Rule | Action on Failure |
|-------|------|-------------------|
| Column count | Must match expected column count per file | Reject file -> `rejected/{user_id}/` |
| Column names | Must match expected header names (case-insensitive) | Reject file |
| File encoding | Must be UTF-8 or ASCII | Reject file |
| File size | Must be > 0 bytes | Skip file |
| Date format | Must parse with `M/D/YYYY` or `M/D/YYYY H:MM:SS AM/PM` | Reject row |

### 8.3 Data Validation (Row-Level)

| Table | Field | Validation Rule |
|-------|-------|----------------|
| All tables | user_id | Must be > 0, must exist in `device.user_profile` (FK enforced) |
| user_profile | email | Must match email regex pattern |
| ingestion_source | storage_type | Must be one of: local, gcs, s3, azure_blob |
| ingestion_source | base_path | Must not be empty |
| daily_activity | total_steps | Must be >= 0 |
| daily_activity | calories | Must be >= 0 |
| daily_activity | *_minutes | Each must be >= 0; sum should be <= 1440 |
| hourly_activity | step_total | Must be >= 0 |
| minute_activity | intensity | Must be 0, 1, 2, or 3 |
| minute_activity | steps | Must be >= 0 |
| heartrate | bpm | Must be between 30 and 250 |
| sleep_daily | total_minutes_asleep | Must be <= total_time_in_bed |
| sleep_minute | sleep_value | Must be 1, 2, or 3 |
| weight_log | weight_kg | Must be > 0 and < 500 |
| weight_log | bmi | Must be > 0 and < 100 |
| weight_log | fat_pct | NULL allowed; if present, must be 0-100 |

### 8.4 Post-Load Validation

```sql
-- Row count reconciliation
SELECT 'ingestion_source' AS tbl, COUNT(*) AS db_rows FROM device.ingestion_source
UNION ALL
SELECT 'user_profile', COUNT(*) FROM device.user_profile
UNION ALL
SELECT 'device_type', COUNT(*) FROM device.device_type
UNION ALL
SELECT 'user_device', COUNT(*) FROM device.user_device
UNION ALL
SELECT 'daily_activity', COUNT(*) FROM device.daily_activity
UNION ALL
SELECT 'hourly_activity', COUNT(*) FROM device.hourly_activity
UNION ALL
SELECT 'minute_activity', COUNT(*) FROM device.minute_activity
UNION ALL
SELECT 'sleep_daily', COUNT(*) FROM device.sleep_daily
UNION ALL
SELECT 'sleep_minute', COUNT(*) FROM device.sleep_minute
UNION ALL
SELECT 'heartrate', COUNT(*) FROM device.heartrate
UNION ALL
SELECT 'weight_log', COUNT(*) FROM device.weight_log;

-- Referential integrity check (should return 0 violations)
SELECT 'orphan_daily' AS check_name, COUNT(*) AS violations
FROM device.daily_activity da
LEFT JOIN device.user_profile up ON da.user_id = up.user_id
WHERE up.user_id IS NULL;

-- Verify all users have an ingestion source configured
SELECT up.user_id, up.email, up.full_name
FROM device.user_profile up
WHERE up.ingestion_source_id IS NULL;

-- Verify user data folders exist (query only - actual check done by pipeline)
SELECT up.user_id,
       isrc.storage_type,
       isrc.base_path || REPLACE(isrc.user_folder_pattern, '{user_id}', up.user_id::TEXT)
           AS expected_folder
FROM device.user_profile up
JOIN device.ingestion_source isrc ON up.ingestion_source_id = isrc.source_id;

-- Duplicate check
SELECT user_id, activity_date, COUNT(*) AS dupes
FROM device.daily_activity
GROUP BY user_id, activity_date
HAVING COUNT(*) > 1;

-- Cross-table consistency: Daily steps vs hourly sum
SELECT da.user_id, da.activity_date,
       da.total_steps AS daily_steps,
       COALESCE(h.hourly_sum, 0) AS hourly_sum,
       da.total_steps - COALESCE(h.hourly_sum, 0) AS diff
FROM device.daily_activity da
LEFT JOIN (
    SELECT user_id, DATE(activity_hour) AS dt, SUM(step_total) AS hourly_sum
    FROM device.hourly_activity
    GROUP BY user_id, DATE(activity_hour)
) h ON da.user_id = h.user_id AND da.activity_date = h.dt
WHERE ABS(da.total_steps - COALESCE(h.hourly_sum, 0)) > 0;

-- Device data availability vs device capability check
SELECT up.user_id, up.full_name, dt.model,
       dt.has_hr_sensor,
       EXISTS(SELECT 1 FROM device.heartrate hr WHERE hr.user_id = up.user_id) AS has_hr_data,
       dt.has_sleep_tracking,
       EXISTS(SELECT 1 FROM device.sleep_daily sd WHERE sd.user_id = up.user_id) AS has_sleep_data
FROM device.user_profile up
JOIN device.user_device ud ON up.user_id = ud.user_id AND ud.is_active = TRUE
JOIN device.device_type dt ON ud.device_type_id = dt.device_type_id;

-- Rejected files audit (check pipeline logs)
-- Files rejected due to unregistered user_ids should be investigated
-- and resolved by completing user registration first
```

---

## Summary

### Tables Overview

| # | Table | Type | Grain | Rows (Est.) | Source | Key |
|---|-------|------|-------|-------------|--------|-----|
| 1 | `device.ingestion_source` | Configuration | Source | 1-5 | Application (admin operations) | source_name |
| 2 | `device.user_profile` | Dimension | User | 33 | Application (user registration) | user_id, email |
| 3 | `device.device_type` | Reference | Device model | 12 | Application (admin operations) | (manufacturer, model) |
| 4 | `device.user_device` | Junction | User-Device | 33+ | Application (device pairing) | (user_id, device_type_id, registered_at) |
| 5 | `device.daily_activity` | Fact | Day | 940 | 1 file (subsumes 3 others) | (user_id, activity_date) |
| 6 | `device.hourly_activity` | Fact | Hour | 22,099 | 3 files merged | (user_id, activity_hour) |
| 7 | `device.minute_activity` | Fact | Minute | 1,325,580 | 4 narrow files merged | (user_id, activity_minute) |
| 8 | `device.sleep_daily` | Fact | Day | 413 | 1 file | (user_id, sleep_day) |
| 9 | `device.sleep_minute` | Fact | Minute | 188,521 | 1 file | (user_id, log_id, recorded_at) |
| 10 | `device.heartrate` | Fact | Seconds | 2,483,658 | 1 file | (user_id, recorded_at) |
| 11 | `device.weight_log` | Fact | Event | 67 | 1 file | (user_id, log_id) |

### Pipeline Summary

- **Source**: 18 CSV files in per-user folders under configurable storage root
- **Storage**: Configurable via `device.ingestion_source` (supports local, GCS, S3, Azure Blob)
- **Folder structure**: `{base_path}/{user_id}/` - one folder per registered user
- **Folder root configuration**: Defined in `ingestion_source.base_path`, linked to users via `user_profile.ingestion_source_id`
- **Redundant files skipped**: 7 (3 daily subsets + 3 wide-format + 1 already subsumed)
- **Files actively processed**: 11 per user
- **Target**: 11 PostgreSQL tables in `device` schema (7 fact + 4 dimension/configuration)
- **Registration-first**: Users MUST be registered before data can be ingested (no auto-provisioning)
- **Lifecycle**: Registration -> Device Pairing -> Data Sync
- **Load strategy**: UPSERT (idempotent, re-runnable)
- **Architecture**: Configurable Storage -> Cloud Functions (trigger) -> Dataflow/Beam (ETL) -> Cloud SQL PostgreSQL
- **Monitoring**: Pub/Sub notifications + Error Reporting
- **User login**: Email-based authentication via `device.user_profile`
- **Device tracking**: Multi-device support via `device.device_type` + `device.user_device`
- **Unregistered user handling**: CSV files for unknown user_ids are REJECTED and moved to `rejected/` zone
