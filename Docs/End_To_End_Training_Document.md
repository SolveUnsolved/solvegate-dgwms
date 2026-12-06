# BFCL Digital Gate & Workforce Management System (DGWMS)
## Comprehensive End-to-End Master Training & Operational Guide

---

## Table of Contents
1. [System Overview & Architecture](#1-system-overview--architecture)
2. [Prerequisites & Environment Setup](#2-prerequisites--environment-setup)
3. [Launching the Applications Step-by-Step](#3-launching-the-applications-step-by-step)
   - [3.1 Central Web Application & REST Server](#31-central-web-application--rest-server)
   - [3.2 Android Mobile & Kiosk Application](#32-android-mobile--kiosk-application)
4. [Exhaustive Module-by-Module Operational Guide](#4-exhaustive-module-by-module-operational-guide)
   - [Module 1: Security Control Tower Dashboard](#module-1-security-control-tower-dashboard)
   - [Module 2: Worker Movement Ingestion (Kiosk & Timewatch)](#module-2-worker-movement-ingestion-kiosk--timewatch)
   - [Module 3: Visitor Management & Configurable PPE Issuance](#module-3-visitor-management--configurable-ppe-issuance)
   - [Module 4: Authorizations (Green Pass, Gate Pass & Missing ID)](#module-4-authorizations-green-pass-gate-pass--missing-id)
   - [Module 5: Material Gate Pass (RGP & NRGP)](#module-5-material-gate-pass-rgp--nrgp)
   - [Module 6: EHS Safety & Alcohol Check](#module-6-ehs-safety--alcohol-check)
   - [Module 7: Emergency Muster Roll Call](#module-7-emergency-muster-roll-call)
5. [Data Flow, Offline Sync & Network Architecture](#5-data-flow-offline-sync--network-architecture)
6. [Troubleshooting, Diagnostics & Edge Case Handling](#6-troubleshooting-diagnostics--edge-case-handling)

---

## 1. System Overview & Architecture

The **BFCL Digital Gate & Workforce Management System (DGWMS)** provides complete real-time accountability for factory personnel, contract labor, visitors, and material movements across multi-site manufacturing facilities (Site 1, Site 2, and future Site 3).

```
+-------------------------------------------------------------------------------------------------+
|                                    BFCL FACTORY GATE SITES                                      |
|                                                                                                 |
|   +-----------------------+     +------------------------+     +----------------------------+   |
|   | Timewatch Biometric   |     | Android Kiosk Tablet   |     | Guard Mobile Handheld      |   |
|   | (Face/Card Readers)   |     | (Worker Movement Scan) |     | (Visitors, Passes, PPE)    |   |
|   +-----------+-----------+     +-----------+------------+     +-------------+--------------+   |
+---------------|-----------------------------|--------------------------------|------------------+
                |                             |                                |
                v                             v                                v
+-------------------------------------------------------------------------------------------------+
|                                 DGWMS BACKEND SERVICE & REST APIs                               |
|                                                                                                 |
|   - Ingestion Controller (`POST /api/v1/ingestion/punch`)                                       |
|   - Journey State Calculator (`IN_TRANSIT`, `COMPLETED`, `WARNING`, `EXCEPTION`)                |
|   - Visitor & PPE Register (`POST /api/v1/visitors/checkin`)                                    |
|   - Pass Manager (`GREEN_PASS`, `GATE_PASS`, `MISSING_ID`)                                      |
|   - Material Pass Tracker (`RGP`, `NRGP`)                                                       |
|   - Emergency Muster Engine (`GET /api/v1/control-tower/summary`)                               |
+---------------------------------------------+---------------------------------------------------+
                                              |
                                              v (5-Second Polling / SSE Updates)
+-------------------------------------------------------------------------------------------------+
|                                  SECURITY CONTROL TOWER                                         |
|                             Web Application (Browser Dashboard)                                 |
|                                                                                                 |
|   - Site 1 & Site 2 Live Headcount Cards                                                        |
|   - Active Journey Transit Stream & Route SLA Tracking                                          |
|   - Warning & Exception Queues with SLA Escalations                                             |
|   - Material Open/Overdue RGP Counters & EHS Safety Flags                                      |
+-------------------------------------------------------------------------------------------------+
```

---

## 2. Prerequisites & Environment Setup

### Software Requirements:
- **Operating System**: Windows 10/11, macOS, or Linux.
- **Python**: Version 3.8 or higher (used for running the central Web Application & REST Server).
- **Android Studio**: Android Studio Jellyfish / Koala or newer with JDK 17.
- **Android SDK**: API Level 34 / 36 (Minimum supported device version: Android 7.0 / API 24).
- **Web Browser**: Google Chrome, Microsoft Edge, or Mozilla Firefox.

### Workspace Directory Structure:
```
D:/SolveUnsolved/BFCL/DGWMS/
├── app/                        # Android Native Mobile & Kiosk Application
│   ├── build.gradle.kts        # App Gradle Build Script (Room, Retrofit, ViewBinding)
│   └── src/main/java/com/solveunsolved/dgwms/
│       ├── db/                 # Room Offline Database Entities & DAOs
│       ├── model/              # Domain Data Models (Punch, Movement, Pass, Visitor)
│       ├── network/            # Retrofit REST Client & Service Interface
│       ├── repository/         # Thread-Safe State & Offline Sync Repository
│       └── ui/                 # Activity & Fragment View Controllers
├── Docs/                       # Documentation & Project Files
│   ├── Proposed_Architecture_Document.md
│   ├── Technical_Design_Document.md
│   └── End_To_End_Training_Document.md
└── web/                        # Live Central Web Application & Server
    ├── server.py               # REST API Server & HTTP Backend
    └── index.html              # Interactive Live Web Application Dashboard
```

---

## 3. Launching the Applications Step-by-Step

### 3.1 Central Web Application & REST Server

1. Open **Command Prompt** or **PowerShell** on your laptop.
2. Change directory to the `web` folder:
   ```cmd
   cd D:\SolveUnsolved\BFCL\DGWMS\web
   ```
3. Execute the Python server startup script:
   ```cmd
   python server.py
   ```
4. You will see terminal output confirming server launch:
   ```text
   =================================================================
    BFCL DGWMS Live Web Application Backend & Control Tower Server  
    Server running live at: http://localhost:8000                  
   =================================================================
   ```
5. Open your laptop web browser and navigate to:
   **`http://localhost:8000`**

---

### 3.2 Android Mobile & Kiosk Application

1. Open **Android Studio**.
2. Select **File -> Open** and choose directory: `D:\SolveUnsolved\BFCL\DGWMS`.
3. **Switching Project View**:
   - By default, Android Studio opens in **Android** view mode (which hides non-Android folders like `web/` and `Docs/`).
   - To view all project files: Click the top-left dropdown in the Project Tool Window (currently showing `Android ∨`) and change it to **`Project`**.
4. **Running on Device / Emulator**:
   - Ensure an Android Emulator (AVD) or physical Android device is connected.
   - Click the green **Run (▶)** button in the top toolbar or press `Shift + F10`.
   - Android Studio compiles the APK (`app-debug.apk`) and launches `MainActivity`.

---

## 4. Exhaustive Module-by-Module Operational Guide

### Module 1: Security Control Tower Dashboard
- **Surface**: Web Application (`http://localhost:8000`) & Android Control Tower Tab.
- **Target Users**: Security Shift In-Charge, HR Managers, EHS Leads, Factory Leadership.

#### Step-by-Step Operation:
1. Access the web dashboard at `http://localhost:8000`.
2. **Review Top Indicator Cards**:
   - **Site 1 Headcount**: Displays total confirmed personnel inside Site 1 (e.g., `1,245`).
   - **Site 2 Headcount**: Displays total confirmed personnel inside Site 2 (e.g., `684`).
   - **Between Sites (In Transit)**: Displays workers currently in movement between Site 1 and Site 2 (e.g., `18`).
   - **Outside Premises**: Displays workers on official exit or approved personal leaves outside plant boundaries (e.g., `63`).
3. **Review Alert Counters**:
   - **Warnings**: Overdue return timers nearing SLA limits (e.g., meal break exceeding 30 minutes).
   - **Exceptions**: Critical discrepancies (e.g., missing destination IN punch).
   - **Open RGP**: Active returnable material passes pending return.
   - **System Health**: Integration feed availability status (`HEALTHY`).
4. **Inspect Live Movement Stream Table**:
   - Each row displays: `Person ID`, `Category`, `Movement Type`, `Source Site`, `Destination`, `OUT Time`, and `Status` (`Normal`, `Warning`, `Review`).
   - The table automatically polls every 5 seconds, updating dynamically as new punches arrive.

---

### Module 2: Worker Movement Ingestion (Kiosk & Timewatch)
- **Surface**: Android Kiosk Tablet (Gate 1 / Gate 2) & Web Kiosk Tab.
- **Target Users**: Shop-floor Workers, Contract Workers, Security Operators.

#### Step-by-Step Operation:
1. Worker approaches the Kiosk terminal at Gate 1 or Gate 2.
2. **Credential Identification**:
   - Scan RFID Card, Face Recognition camera, or enter Person ID in `Person ID` field (e.g., `E1027`).
3. **Movement Classification Selection**:
   - Select one of the 5 movement classification buttons:
     - **`INTER-SITE (SITE 1 -> SITE 2)`**: Official operational transfer between plant sites.
     - **`OFFICIAL WORK`**: External client, vendor, or government office visit.
     - **`MEAL BREAK`**: Staggered lunch break exit.
     - **`PERSONAL EXIT`**: Approved personal exit during shift hours.
     - **`MEDICAL / EMERGENCY`**: Immediate exit for medical treatment or clinic visit.
4. **Submit Movement**:
   - Tap **`RECORD MOVEMENT PUNCH`**.
5. **System Execution & Automated Logic**:
   - Generates immutable raw punch event (`eventId = TW-xxxxxx`).
   - Decrements Source Site headcount and increments **Between Sites (In Transit)** count.
   - Creates a new `MovementJourney` record with expected return SLA timestamp.
   - Displays confirmation banner: `✓ MOVEMENT LOGGED SUCCESSFUL: E1027 (INTER_SITE) OUT at Gate 1`.
   - **Offline Resilience**: If Wi-Fi is down, punch saves locally into Room DB (`offline_punches` table) and auto-syncs when network recovers.

---

### Module 3: Visitor Management & Configurable PPE Issuance
- **Surface**: Web Application Visitor Tab & Android App Visitor Fragment.
- **Target Users**: Reception Security Guards, Host Managers.

#### Step-by-Step Visitor Check-in Procedure:
1. Select the **Visitor Management** tab.
2. Fill in the **New Visitor Check-in Form**:
   - **Visitor Name**: Enter full name (e.g., `Rajesh Sharma`).
   - **Contact Mobile**: Enter 10-digit mobile number (e.g., `9876543210`).
   - **Company / Organization**: Enter visitor's firm (e.g., `Tata Projects`).
   - **Host Employee ID**: Enter employee ID whom visitor is meeting (e.g., `E1005`).
   - **Issued Badge No.**: Enter physical badge issued at gate (e.g., `B-18`).
3. **Configurable PPE Issuance Checklist**:
   - Check required PPE items issued to visitor before shop-floor entry:
     - `[X] Helmet (Qty: 1)`
     - `[X] Safety Shoes (Qty: 1)`
     - `[X] Reflective Vest (Qty: 1)`
4. Tap **`CHECK IN VISITOR`**.
5. **System Result**:
   - Sends HTTP POST request to `/api/v1/visitors/checkin`.
   - Generates unique Visitor ID (e.g., `VIS-1050`).
   - Increments **Visitors Inside** headcount.
   - Appends entry to **Visitors Currently Inside Premises** table displaying IN time, PPE checklist, and status `Inside`.

#### Step-by-Step Visitor Checkout Procedure:
1. When visitor returns to gate, locate entry in the **Visitors Currently Inside** table.
2. Verify return of issued Badge (`B-18`) and PPE gear (Helmet, Shoes, Vest).
3. Click **Record Exit**.
4. System updates visitor status to `Checked Out` and decrements active visitor headcount.

---

### Module 4: Authorizations (Green Pass, Gate Pass & Missing ID)
- **Surface**: Web Application Passes Tab & Android App Passes Fragment.
- **Target Users**: Security Supervisors, Department Managers, HR Ops.

#### 4.1 Green Pass Workflow (Multi-Site Operational Staff)
1. **Purpose**: For employees required to move frequently between Site 1 and Site 2 (e.g., IT engineers, central maintenance crew).
2. Select **Green Pass** from Pass Type dropdown.
3. Enter **Person ID** (e.g., `E1027`) and **Business Reason** (e.g., `Multi-Site Infrastructure Support`).
4. Click **`CREATE AUTHORIZATION PASS`**.
5. **Result**: System grants active status valid for 30 days/365 days across Site 1 and Site 2. The Movement Engine automatically recognizes Green Pass holders at gate exits without requiring individual manager approval per trip.

#### 4.2 Gate Pass Workflow (One-off Official Visits)
1. Select **Gate Pass**.
2. Enter Person ID, Destination, Purpose, and Expected Return Date/Time.
3. Click **Submit Pass for Approval**.
4. Manager reviews request in Approval Inbox. Upon approval, gate Kiosk permits exit.

#### 4.3 Missing ID Temporary Access Workflow
1. **Purpose**: When an employee forgets, loses, or damages their physical RFID card/ID badge.
2. Select **Missing ID Temporary Pass**.
3. Enter Employee ID + **Authorized Verifier Employee ID** (supervisor/colleague verifying identity).
4. Select Reason (`ID Card Forgotten`, `ID Card Lost`, `ID Card Damaged`).
5. Click **`REQUEST TEMPORARY ACCESS`**.
6. **Result**: System logs verifier ID, timestamp, and grants single-shift temporary access pass. Unrestricted manual gate bypass is strictly prohibited.

---

### Module 5: Material Gate Pass (RGP & NRGP)
- **Surface**: Web Application Material Tab & Android App Material Fragment.
- **Target Users**: Stores In-Charge, Material Gate Security.

#### Step-by-Step Material Pass Creation:
1. Select **Material Gate Pass** tab.
2. Choose **Pass Type**:
   - **`RGP (Returnable Gate Pass)`**: Equipment, test benches, tools, or assets sent out for repair/calibration expected back within a due date.
   - **`NRGP (Non-Returnable Gate Pass)`**: Scrap material, sold goods, or non-returnable samples.
3. Complete Form Fields:
   - **Requester Name**: Name of officer initiating dispatch (e.g., `Amit Verma`).
   - **Material Description & Code**: Description of item (e.g., `Calibration Test Bench Set`).
   - **Quantity & UOM**: Quantity (e.g., `1 Unit`).
   - **Responsible Person**: Person taking material out (e.g., `Suresh Kumar`).
   - **Vehicle Number**: Vehicle registration (e.g., `JH-01-AB-1234`).
4. Click **`CREATE MATERIAL GATE PASS`**.
5. **System Execution**:
   - Generates Pass Number (`RGP-1030` or `NRGP-1030`).
   - Increments **Open RGP** metric on Control Tower.
   - Sets expected return due date (Default: 7 days for RGP).

#### Step-by-Step Material Return Recording:
1. When returnable material arrives back at gate, locate pass in **Open Returnable Material** table.
2. Security inspects material and quantity against original pass.
3. Click **Record Full Return** (or **Record Partial Return** if balance remains).
4. System updates status to `FULL_RETURN` / `CLOSED` and decrements Open RGP counter.

---

### Module 6: EHS Safety & Alcohol Check
- **Surface**: Safety & Alcohol Check Module.
- **Target Users**: EHS Officers, Gate Security Guards.

#### Step-by-Step Operation:
1. Person approaches gate for safety screening.
2. EHS / Guard inputs Person ID and conducts breathalyzer testing.
3. Select **Clearance Status**:
   - **`SATISFIED`**: Passed safety/alcohol test. Entry granted.
   - **`REVIEW REQUIRED`**: Retest required per policy.
   - **`RESTRICTED`**: Failed safety test. Entry denied, incident escalated to EHS HOD and HR.
4. Click **`RECORD SAFETY CLEARANCE`**.
5. **Privacy Safeguard Rule**: General security gate displays show a simple binary `GREEN` / `RED` badge. Quantitative breathalyzer numeric readings are restricted to authorized EHS audit logs only.

---

### Module 7: Emergency Muster Roll Call
- **Surface**: Emergency Muster Module.
- **Target Users**: Incident Commanders, Fire Safety Marshals.

#### Step-by-Step Emergency Operation:
1. During a plant emergency (e.g., fire alarm, chemical hazard), Incident Commander opens **Emergency Muster**.
2. Select affected plant site (e.g., `Site 1`).
3. System instantly queries live database and generates the complete list of all personnel currently **`INSIDE`** Site 1 at the time of incident.
4. **Muster Marshals at Assembly Points**:
   - Marshals open roll call list on mobile handhelds.
   - As workers arrive at assembly point, Marshal taps **`Confirm`** next to worker name.
   - System updates headcount:
     - **Expected Inside**: `1,847`
     - **At Muster Point**: `1,322`
     - **Confirmed Out**: `412`
     - **Unknown / Missing**: `113`
5. Rescue teams are immediately dispatched with the exact list and last known gate location of the `Unknown / Missing` 113 individuals.

---

## 5. Data Flow, Offline Sync & Network Architecture

### 5.1 Local Database Schema (Room SQLite)
When running on Android Kiosks or Guard Handhelds, all punches are persisted locally in Room DB before network transmission:

```sql
CREATE TABLE offline_punches (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    eventId TEXT NOT NULL,
    personId TEXT NOT NULL,
    siteId TEXT NOT NULL,
    gateId TEXT NOT NULL,
    direction TEXT NOT NULL,
    timestampMs INTEGER NOT NULL,
    isSynced INTEGER NOT NULL DEFAULT 0
);
```

### 5.2 Offline Synchronization Pipeline
```
  [Worker Punch at Kiosk]
             |
             v
   (Save in Room DB: `isSynced = 0`)
             |
             v
   [Attempt Retrofit HTTP POST /api/v1/ingestion/punch]
             |
     +-------+-------+
     |               |
[HTTP 200 OK]    [Network Down / Failure]
     |               |
     v               v
(Update Room DB:  (Retain in Room DB: `isSynced = 0`)
 `isSynced = 1`)     |
                     v
             [Background Sync Job]
             (Retries automatically on Wi-Fi reconnect)
```

---

## 6. Troubleshooting, Diagnostics & Edge Case Handling

| Symptom / Error | Root Cause | Step-by-Step Resolution |
|---|---|---|
| Kiosk screen shows "Offline" badge | Gate Wi-Fi or LAN cable disconnected | 1. No data is lost; Kiosk saves all scans locally in Room DB.<br>2. Check gate router/switch cabling.<br>3. Once network recovers, `GateRepository.syncPendingOfflinePunches()` auto-flushes pending records to server. |
| Cannot see `web/` or `Docs/` folders in Android Studio | Project view dropdown set to "Android" mode | 1. Look at top-left of Project Tool Window in Android Studio.<br>2. Click dropdown currently showing **`Android ∨`**.<br>3. Change selection to **`Project`**. All folders (`app/`, `web/`, `Docs/`) will immediately appear. |
| Web app shows "Backend: Disconnected" | `server.py` process was stopped | 1. Open terminal on laptop.<br>2. Run `cd D:\SolveUnsolved\BFCL\DGWMS\web`.<br>3. Execute `python server.py`.<br>4. Refresh browser page at `http://localhost:8000`. |
| Timewatch Device Delay Alert on Control Tower | Biometric reader feed latency > 30s | The system automatically engages **Outage Alert Suppression**, downgrading false missing-punch alerts for affected gate workers until reader feed latency recovers. |
| Duplicate Punch Error on Kiosk | Worker scanned card twice in 5 seconds | System deduplication engine recognizes matching `personId` + `timestamp` window (< 10s) and accepts only the first punch, ignoring accidental duplicate taps. |
