# BFCL Digital Gate & Workforce Management System (DGWMS)
## Complete Step-by-Step Production Setup & Deployment Master Manual

---

## Table of Contents
1. [Phase 1: Central Server Infrastructure & Operating System Setup](#phase-1-central-server-infrastructure--operating-system-setup)
2. [Phase 2: PostgreSQL Database Installation, Hardening & DDL Schema](#phase-2-postgresql-database-installation-hardening--ddl-schema)
3. [Phase 3: Python Backend Server & Systemd Service Deployment](#phase-3-python-backend-server--systemd-service-deployment)
4. [Phase 4: NGINX Reverse Proxy, Security Headers & TLS 1.3 SSL Setup](#phase-4-nginx-reverse-proxy-security-headers--tls-13-ssl-setup)
5. [Phase 5: Timewatch Biometric Terminal Integration](#phase-5-timewatch-biometric-terminal-integration)
6. [Phase 6: Android App Build, Keystore Signing & Kiosk Lockdown](#phase-6-android-app-build-keystore-signing--kiosk-lockdown)
7. [Phase 7: Automated Database Backup & Maintenance Setup](#phase-7-automated-database-backup--maintenance-setup)
8. [Phase 8: Complete Production User Acceptance Testing (UAT) Matrix](#phase-8-complete-production-user-acceptance-testing-uat-matrix)

---

## Phase 1: Central Server Infrastructure & Operating System Setup

### Step 1.1: Server OS Installation & Initial Host Configuration
1. Provision Primary Application Server (`10.10.1.50`) running **Ubuntu Server 22.04 LTS**.
2. Connect via SSH:
   ```bash
   ssh admin@10.10.1.50
   ```
3. Update system repositories and upgrade installed packages:
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```
4. Set system timezone to Indian Standard Time (IST):
   ```bash
   sudo timedatectl set-timezone Asia/Kolkata
   ```
5. Install required system packages:
   ```bash
   sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx curl git ufw fail2ban
   ```

### Step 1.2: System Firewall (UFW) Configuration
1. Set default firewall policies:
   ```bash
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   ```
2. Allow SSH (Port 22), HTTP (Port 80), and HTTPS (Port 443):
   ```bash
   sudo ufw allow 22/tcp
   sudo ufw allow 80/tcp
   sudo ufw allow 443/tcp
   ```
3. Enable firewall:
   ```bash
   sudo ufw enable
   sudo ufw status verbose
   ```

---

## Phase 2: PostgreSQL Database Installation, Hardening & DDL Schema

### Step 2.1: PostgreSQL Database & User Creation
1. Switch to PostgreSQL superuser:
   ```bash
   sudo -u postgres psql
   ```
2. Create production database, dedicated user, and grant privileges:
   ```sql
   CREATE DATABASE dgwms_prod;
   CREATE USER dgwms_user WITH ENCRYPTED PASSWORD 'BFCL_Production_DB_Key_2026!';
   GRANT ALL PRIVILEGES ON DATABASE dgwms_prod TO dgwms_user;
   \c dgwms_prod
   GRANT ALL ON SCHEMA public TO dgwms_user;
   \q
   ```

### Step 2.2: Execute Complete Production DDL Schema (`schema.sql`)
1. Create schema script file `/opt/dgwms/database/schema.sql`:
   ```sql
   -- 1. Punches Table (Immutable Raw Timewatch Log)
   CREATE TABLE IF NOT EXISTS punches (
       id SERIAL PRIMARY KEY,
       event_id VARCHAR(64) UNIQUE NOT NULL,
       person_id VARCHAR(64) NOT NULL,
       site_id VARCHAR(32) NOT NULL,
       gate_id VARCHAR(32) NOT NULL,
       direction VARCHAR(8) NOT NULL CHECK (direction IN ('IN', 'OUT')),
       punch_time TIMESTAMP WITH TIME ZONE NOT NULL,
       created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
   );

   CREATE INDEX IF NOT EXISTS idx_punches_person ON punches(person_id, punch_time);
   CREATE INDEX IF NOT EXISTS idx_punches_site_dir ON punches(site_id, direction);

   -- 2. Movements Table (Active & Completed Journeys)
   CREATE TABLE IF NOT EXISTS movements (
       id SERIAL PRIMARY KEY,
       person_id VARCHAR(64) NOT NULL,
       person_type VARCHAR(16) NOT NULL CHECK (person_type IN ('EMPLOYEE', 'CONTRACTOR', 'VISITOR')),
       movement_type VARCHAR(32) NOT NULL CHECK (movement_type IN ('INTER_SITE', 'MEAL', 'OFFICIAL', 'PERSONAL', 'EMERGENCY', 'UNCLASSIFIED')),
       source_site VARCHAR(32) NOT NULL,
       dest_site VARCHAR(32),
       out_punch_id VARCHAR(64) REFERENCES punches(event_id),
       in_punch_id VARCHAR(64) REFERENCES punches(event_id),
       out_time TIMESTAMP WITH TIME ZONE NOT NULL,
       in_time TIMESTAMP WITH TIME ZONE,
       expected_return TIMESTAMP WITH TIME ZONE,
       status VARCHAR(16) NOT NULL DEFAULT 'IN_TRANSIT' CHECK (status IN ('IN_TRANSIT', 'COMPLETED', 'WARNING', 'EXCEPTION')),
       pass_id VARCHAR(64)
   );

   CREATE INDEX IF NOT EXISTS idx_movements_status ON movements(status, out_time);

   -- 3. Passes Table (Green Pass, Gate Pass, Missing ID)
   CREATE TABLE IF NOT EXISTS passes (
       pass_id VARCHAR(64) PRIMARY KEY,
       pass_type VARCHAR(16) NOT NULL CHECK (pass_type IN ('GREEN_PASS', 'GATE_PASS', 'MISSING_ID')),
       person_id VARCHAR(64) NOT NULL,
       allowed_sites TEXT NOT NULL,
       valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
       valid_until TIMESTAMP WITH TIME ZONE NOT NULL,
       status VARCHAR(16) NOT NULL DEFAULT 'APPROVED' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'EXPIRED')),
       reason TEXT,
       created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
   );

   -- 4. Visitors Table (Check-in, Checkout & PPE Tracking)
   CREATE TABLE IF NOT EXISTS visitors (
       id SERIAL PRIMARY KEY,
       visitor_id VARCHAR(32) UNIQUE NOT NULL,
       visitor_name VARCHAR(128) NOT NULL,
       contact_no VARCHAR(16) NOT NULL,
       company VARCHAR(128),
       host_emp_id VARCHAR(64) NOT NULL,
       purpose VARCHAR(64) NOT NULL,
       badge_no VARCHAR(32) NOT NULL,
       checkin_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
       checkout_time TIMESTAMP WITH TIME ZONE,
       helmet_qty INT DEFAULT 0,
       shoes_qty INT DEFAULT 0,
       vest_qty INT DEFAULT 0,
       status VARCHAR(16) DEFAULT 'INSIDE' CHECK (status IN ('INSIDE', 'CHECKED_OUT'))
   );

   -- 5. Material Passes Table (RGP / NRGP)
   CREATE TABLE IF NOT EXISTS material_passes (
       pass_no VARCHAR(64) PRIMARY KEY,
       pass_type VARCHAR(8) NOT NULL CHECK (pass_type IN ('RGP', 'NRGP')),
       requester VARCHAR(128) NOT NULL,
       material_desc TEXT NOT NULL,
       quantity VARCHAR(64) NOT NULL,
       responsible_person VARCHAR(128) NOT NULL,
       vehicle_no VARCHAR(32),
       out_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
       expected_return DATE,
       return_status VARCHAR(16) DEFAULT 'OPEN' CHECK (return_status IN ('OPEN', 'PARTIAL_RETURN', 'FULL_RETURN', 'OVERDUE'))
   );
   ```

2. Run the SQL script to create production tables:
   ```bash
   psql -U dgwms_user -d dgwms_prod -h localhost -f /opt/dgwms/database/schema.sql
   ```

---

## Phase 3: Python Backend Server & Systemd Service Deployment

### Step 3.1: Directory Structure & Code Deployment
1. Create system application directory:
   ```bash
   sudo mkdir -p /opt/dgwms/web
   sudo mkdir -p /var/log/dgwms
   sudo chown -R ubuntu:ubuntu /opt/dgwms
   sudo chown -R ubuntu:ubuntu /var/log/dgwms
   ```
2. Copy `server.py` and `index.html` to `/opt/dgwms/web/`.

### Step 3.2: Virtual Environment Setup
1. Initialize virtual environment and install Gunicorn:
   ```bash
   cd /opt/dgwms/web
   python3 -m venv venv
   source venv/bin/activate
   pip install gunicorn psycopg2-binary
   ```

### Step 3.3: Systemd Daemon Service Configuration
1. Create `/etc/systemd/system/dgwms.service`:
   ```ini
   [Unit]
   Description=BFCL DGWMS Production Backend Service
   After=network.target postgresql.service

   [Service]
   User=ubuntu
   Group=ubuntu
   WorkingDirectory=/opt/dgwms/web
   Environment="PORT=8000"
   Environment="DATABASE_URL=postgresql://dgwms_user:BFCL_Production_DB_Key_2026!@localhost:5432/dgwms_prod"
   ExecStart=/opt/dgwms/web/venv/bin/python server.py
   Restart=always
   RestartSec=5
   StandardOutput=append:/var/log/dgwms/access.log
   StandardError=append:/var/log/dgwms/error.log

   [Install]
   WantedBy=multi-user.target
   ```

2. Reload systemd manager and enable service:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable dgwms
   sudo systemctl start dgwms
   sudo systemctl status dgwms
   ```

---

## Phase 4: NGINX Reverse Proxy, Security Headers & TLS 1.3 SSL Setup

### Step 4.1: TLS/SSL Certificate Generation & Installation
1. For internal enterprise domain `dgwms.bfcl.com`, install your enterprise CA certificate or generate SSL certificate:
   ```bash
   sudo mkdir -p /etc/ssl/bfcl
   ```
2. Copy SSL certificate (`bfcl_dgwms.crt`) and private key (`bfcl_dgwms.key`) to `/etc/ssl/bfcl/`.
3. Set secure permissions:
   ```bash
   sudo chmod 600 /etc/ssl/bfcl/bfcl_dgwms.key
   ```

### Step 4.2: NGINX Configuration File Setup
1. Create `/etc/nginx/sites-available/dgwms.conf`:
   ```nginx
   server {
       listen 80;
       server_name dgwms.bfcl.com dgwms-api.bfcl.com;
       return 301 https://$host$request_uri;
   }

   server {
       listen 443 ssl http2;
       server_name dgwms.bfcl.com dgwms-api.bfcl.com;

       ssl_certificate /etc/ssl/bfcl/bfcl_dgwms.crt;
       ssl_certificate_key /etc/ssl/bfcl/bfcl_dgwms.key;
       ssl_protocols TLSv1.2 TLSv1.3;
       ssl_ciphers HIGH:!aNULL:!MD5;

       # Security Headers
       add_header X-Frame-Options "SAMEORIGIN";
       add_header X-XSS-Protection "1; mode=block";
       add_header X-Content-Type-Options "nosniff";

       client_max_body_size 25M;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

2. Enable configuration and restart NGINX:
   ```bash
   sudo ln -s /etc/nginx/sites-available/dgwms.conf /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl restart nginx
   ```

---

## Phase 5: Timewatch Biometric Terminal Integration

### Step 5.1: Device IP & Subnet Setup
1. Assign static IP addresses to Gate Biometric Readers:
   - Gate 1 Primary Reader: `10.10.2.101`
   - Gate 1 Turnstile Reader: `10.10.2.102`
   - Gate 2 Primary Reader: `10.10.2.201`
   - Gate 2 Material Reader: `10.10.2.202`

### Step 5.2: Timewatch Push Server Configuration
1. Open device web admin portal for each reader (e.g. `http://10.10.2.101`).
2. Navigate to **Communication Settings -> Push Server Options**.
3. Set the following parameters:
   - **Server Address**: `dgwms-api.bfcl.com` (or IP `10.10.1.50`)
   - **Server Port**: `443`
   - **Target Endpoint**: `/api/v1/ingestion/punch`
   - **Request Method**: `POST`
   - **Content-Type**: `application/json`
   - **Heartbeat / Ping Frequency**: `10 Seconds`
   - **API Key Header**: `X-Device-API-Key: BFCL_Gate_Secret_Key_2026`

---

## Phase 6: Android App Build, Keystore Signing & Kiosk Lockdown

### Step 6.1: Keystore Generation
1. Generate enterprise release signing keystore on build machine:
   ```cmd
   keytool -genkeypair -v -keystore bfcl-dgwms-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias dgwms-key
   ```

### Step 6.2: Configure Signed Gradle Release Build
1. In `app/build.gradle.kts`, configure signing configs:
   ```kotlin
   android {
       signingConfigs {
           create("release") {
               storeFile = file("bfcl-dgwms-release.jks")
               storePassword = "BFCL_Keystore_Password!"
               keyAlias = "dgwms-key"
               keyPassword = "BFCL_Keystore_Password!"
           }
       }
       buildTypes {
           getByName("release") {
               isMinifyEnabled = false
               signingConfig = signingConfigs.getByName("release")
           }
       }
   }
   ```

2. Compile release APK:
   ```cmd
   cd D:\SolveUnsolved\BFCL\DGWMS
   .\gradlew assembleRelease
   ```
   Output file: `app/build/outputs/apk/release/app-release.apk`.

### Step 6.3: Deploy & Lock Kiosk Tablets (Android MDM Lockdown)
1. Install release APK on Kiosk tablet via USB/PoE:
   ```cmd
   adb install -r app/build/outputs/apk/release/app-release.apk
   ```
2. Enable Device Owner mode:
   ```cmd
   adb shell dpm set-device-owner com.solveunsolved.dgwms/.AdminReceiver
   ```
3. Lock tablet to `MainActivity` single-app mode (Lock Task Mode) disabling status bar, home button, and unauthorized app exits.

---

## Phase 7: Automated Database Backup & Maintenance Setup

### Step 7.1: Automated Daily Backup Script
1. Create backup script `/opt/dgwms/scripts/db_backup.sh`:
   ```bash
   #!/bin/bash
   BACKUP_DIR="/var/backups/dgwms_db"
   TIMESTAMP=$(date +%Y%m%d_%H%M%S)
   mkdir -p $BACKUP_DIR

   pg_dump -U dgwms_user -h localhost dgwms_prod | gzip > $BACKUP_DIR/dgwms_backup_$TIMESTAMP.sql.gz

   # Delete backups older than 90 days
   find $BACKUP_DIR -type f -name "*.sql.gz" -mtime +90 -exec rm {} \;
   ```
2. Make script executable:
   ```bash
   chmod +x /opt/dgwms/scripts/db_backup.sh
   ```

### Step 7.2: Configure Nightly Cron Job
1. Edit crontab:
   ```bash
   sudo crontab -e
   ```
2. Add scheduled nightly backup job at 2:00 AM:
   ```text
   0 2 * * * /opt/dgwms/scripts/db_backup.sh > /var/log/dgwms/backup.log 2>&1
   ```

---

## Phase 8: Complete Production User Acceptance Testing (UAT) Matrix

| Test ID | Module | Action / Steps | Expected Outcome | Verification |
|---|---|---|---|---|
| **UAT-01** | **Ingestion** | Perform biometric punch on Timewatch Gate 1 reader. | Ingested into `punches` table; Control Tower live feed updates within 1s. | `SELECT * FROM punches ORDER BY id DESC LIMIT 1;` |
| **UAT-02** | **Kiosk Movement** | Enter Person ID `E1027` on Kiosk tablet -> tap `INTER-SITE`. | Creates `movements` record; decreases Site 1 count; increments In Transit count. | Check Control Tower card values. |
| **UAT-03** | **Offline Resilience** | Unplug Kiosk Ethernet cable -> log 3 movement punches -> reconnect network cable. | Punches stored locally in Room DB (`offline_punches`), then auto-synced to server upon network reconnect. | `SELECT * FROM offline_punches;` in SQLite. |
| **UAT-04** | **Visitor & PPE** | Enter visitor details (`Rajesh Sharma`), check Helmet + Shoes, tap `CHECK IN VISITOR`. | Visitor count increases; visitor table shows IN time and PPE checklist; checkout returns gear. | Verify Web Visitor Table. |
| **UAT-05** | **Material RGP** | Issue RGP pass for `Calibration Test Bench` with 7-day due date. | Open RGP count increments; recording material return marks status `FULL_RETURN`. | Verify Material Table. |
| **UAT-06** | **Emergency Muster** | Trigger Incident EM-001 for Site 1. | System pulls exact `INSIDE` personnel headcount; Marshals confirm presence on mobile. | Verify Muster Roll Call View. |

---

## Production Go-Live Sign-Off

Upon successful verification of all 6 UAT tests:
1. System Administrator signs off: **PRODUCTION READY**.
2. Plant Security In-Charge receives production Web URL: **`https://dgwms.bfcl.com`**.
3. Project state set to: **LIVE IN PRODUCTION**.
