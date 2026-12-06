# BFCL Digital Gate & Workforce Management System (DGWMS)
## Technical Design Document (TDD - Minimum Complexity)

---

### 1. Minimal Relational Data Schema (PostgreSQL)

#### 1.1. `punches` (Immutable Raw Timewatch Data)
```sql
CREATE TABLE punches (
    id SERIAL PRIMARY KEY,
    event_id VARCHAR(64) UNIQUE NOT NULL,
    person_id VARCHAR(64) NOT NULL,
    site_id VARCHAR(32) NOT NULL,
    gate_id VARCHAR(32) NOT NULL,
    direction VARCHAR(8) NOT NULL, -- 'IN' or 'OUT'
    punch_time TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_punches_person ON punches(person_id, punch_time);
CREATE INDEX idx_punches_site_dir ON punches(site_id, direction);
```

#### 1.2. `movements` (Active & Completed Journeys)
```sql
CREATE TABLE movements (
    id SERIAL PRIMARY KEY,
    person_id VARCHAR(64) NOT NULL,
    person_type VARCHAR(16) NOT NULL, -- 'EMPLOYEE', 'CONTRACTOR', 'VISITOR'
    movement_type VARCHAR(32) NOT NULL, -- 'INTER_SITE', 'MEAL', 'OFFICIAL', 'PERSONAL'
    source_site VARCHAR(32) NOT NULL,
    dest_site VARCHAR(32),
    out_punch_id VARCHAR(64) REFERENCES punches(event_id),
    in_punch_id VARCHAR(64) REFERENCES punches(event_id),
    out_time TIMESTAMP NOT NULL,
    in_time TIMESTAMP,
    expected_return TIMESTAMP,
    status VARCHAR(16) NOT NULL DEFAULT 'IN_TRANSIT', -- 'IN_TRANSIT', 'COMPLETED', 'WARNING', 'EXCEPTION'
    pass_id VARCHAR(64)
);

CREATE INDEX idx_movements_status ON movements(status, out_time);
```

#### 1.3. `passes` (Green Pass, Gate Pass, Missing ID)
```sql
CREATE TABLE passes (
    pass_id VARCHAR(64) PRIMARY KEY,
    pass_type VARCHAR(16) NOT NULL, -- 'GREEN_PASS', 'GATE_PASS', 'MISSING_ID'
    person_id VARCHAR(64) NOT NULL,
    allowed_sites TEXT NOT NULL, -- Comma-separated: 'Site 1,Site 2'
    valid_from TIMESTAMP NOT NULL,
    valid_until TIMESTAMP NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'APPROVED', -- 'PENDING', 'APPROVED', 'EXPIRED'
    reason TEXT
);
```

#### 1.4. `visitors` (Visitor Check-in & PPE)
```sql
CREATE TABLE visitors (
    id SERIAL PRIMARY KEY,
    visitor_name VARCHAR(128) NOT NULL,
    contact_no VARCHAR(16) NOT NULL,
    company VARCHAR(128),
    host_emp_id VARCHAR(64) NOT NULL,
    purpose VARCHAR(64) NOT NULL,
    badge_no VARCHAR(32) NOT NULL,
    checkin_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checkout_time TIMESTAMP,
    helmet_qty INT DEFAULT 0,
    shoes_qty INT DEFAULT 0,
    vest_qty INT DEFAULT 0,
    status VARCHAR(16) DEFAULT 'INSIDE' -- 'INSIDE', 'CHECKED_OUT'
);
```

#### 1.5. `material_passes` (RGP & NRGP)
```sql
CREATE TABLE material_passes (
    pass_no VARCHAR(64) PRIMARY KEY,
    pass_type VARCHAR(8) NOT NULL, -- 'RGP' or 'NRGP'
    requester VARCHAR(128) NOT NULL,
    material_desc TEXT NOT NULL,
    quantity VARCHAR(64) NOT NULL,
    responsible_person VARCHAR(128) NOT NULL,
    vehicle_no VARCHAR(32),
    out_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expected_return DATE,
    return_status VARCHAR(16) DEFAULT 'OPEN' -- 'OPEN', 'RETURNED', 'OVERDUE'
);
```

---

### 2. Core API Contracts (Simple REST)

#### 2.1. Punch Ingestion Endpoint
- **URL**: `POST /api/ingestion/punch`
- **Body**:
```json
{
  "eventId": "TW-1001",
  "personId": "E1027",
  "siteId": "Site 1",
  "gateId": "Gate 1",
  "direction": "OUT",
  "timestamp": "2026-11-09T13:12:00Z"
}
```
- **Logic**:
  1. Insert into `punches`.
  2. If `direction == 'OUT'`, create `movements` record (`status = 'IN_TRANSIT'`).
  3. If `direction == 'IN'`, find open `movements` record for `personId`, attach `in_punch_id`, and update status to `COMPLETED`.

#### 2.2. Control Tower Dashboard Endpoint
- **URL**: `GET /api/control-tower/summary`
- **Response**:
```json
{
  "site1Inside": 1245,
  "site2Inside": 684,
  "inTransit": 18,
  "outside": 63,
  "warnings": 8,
  "exceptions": 7,
  "openRgp": 42
}
```

#### 2.3. Emergency Muster API
- **URL**: `GET /api/muster/list?siteId=Site1`
- **Response**: Array of workers currently inside `Site 1` for fast digital roll call.

---

### 3. Step-by-Step Implementation Roadmap for BFCL

1. **Step 1: Database Setup**
   - Execute the 5 SQL table creation scripts in PostgreSQL.
2. **Step 2: Backend API Development**
   - Build REST API endpoints for Punch Ingestion, Movement Calculation, Pass Management, and Control Tower Summary.
3. **Step 3: Android App Integration (`dgwms`)**
   - Connect the Kiosk scan screen & guard forms to backend REST endpoints.
4. **Step 4: Web Control Tower UI**
   - Implement simple, fast HTML/JS dashboard based on `GateManagementSystemMockUp.html`.
5. **Step 5: Testing & Deployment**
   - Conduct end-to-end punch simulation test for Site 1 & Site 2 gate flows.
