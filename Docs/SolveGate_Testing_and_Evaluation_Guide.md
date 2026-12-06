# SolveGate™ Enterprise System Testing & Verification Manual
**Product:** SolveGate™ Enterprise Digital Gate & Workforce Management System (DGWMS)  
**Developer:** SolveUnsolved LLP  
**Target Client:** Bihar Foundry & Castings Limited (BFCL)  

---

## 📌 Executive Testing Summary

This document provides a step-by-step verification guide to test all key modules of **SolveGate™ Enterprise**, including:
1. **Local Server Execution** (`server.py`)
2. **Hands-Free Automated Demo Tour** (Recording Tool)
3. **Role-Based Access Control (RBAC) Accounts**
4. **Visitor Operations & Stealth Red-Flag Watchlist (`ERR-SLOT-409`)**
5. **Pass Authorizations & Dual Notifications (Free WhatsApp + Email)**
6. **Telephonic Call Fallback Override (`CALL OVERRIDE 📞`)**
7. **Worker Kiosk & Green Pass Auto-Verification**
8. **15-Day POC License Engine & Remote Kill-Switch**
9. **White-Label Subscriber Branding Customizer**

---

## Step 1: Launch Local Server & Database

1. Open your terminal or Command Prompt and change directory:
   ```cmd
   cd D:\SolveUnsolved\BFCL\DGWMS\web
   ```
2. Start the Python web application server:
   ```cmd
   python server.py
   ```
3. Verify terminal output:
   ```text
   =================================================================
    SolveGate™ Enterprise Relational Database Web Application Server
    Product: SolveGate™ by SolveUnsolved LLP                        
    Database: dgwms.db (SQLite Relational Schema)                   
    Server running live at: http://localhost:8000                  
   =================================================================
   ```
4. Open your web browser and navigate to:  
   👉 **`http://localhost:8000/`**

---

## Step 2: Run the Hands-Free Guided Product Demo Tour 🎬

1. In the top-right corner of the header, click **`🎬 Record Demo Tour 🎥`**.
2. **What to Observe**: The portal will automatically execute a hands-free tour:
   - Switches tabs and demonstrates Control Tower headcount metrics.
   - Auto-populates worker ID `E1027` to show Green Pass clearance.
   - Verifies pre-approved visitor pass `VP-7041`.
   - Displays the smartphone QR self-registration simulator.
   - Switches roles to Shift In-Charge and demonstrates Telephonic Call Override.
   - Live-switches subscriber branding between **BFCL** and **Tata Steel Edition**.

---

## Step 3: Test Role-Based Access Control (RBAC Login) 🔄

1. Click **`Switch Role 🔄`** in the top header.
2. Select and test different user role accounts:
   - **Suresh Guard (`SEC-101`)**: Access to frontline Gate Operations (Control Tower, Kiosk, Visitor Express Check-in). Restricted from pass approvals or system settings.
   - **Vikram Shift In-Charge (`SEC-201`)**: Access to Gate Pass Inboxes, Telephonic Overrides, and EHS Breathalyzer.
   - **Amit Varma HOD (`MGR-301`)**: Access to Manager Approval Inbox and Returnable Material Passes (RGP).
   - **Priya Safety (`EHS-401`)**: Full EHS Breathalyzer BAC readings & Red-Flag Watchlist management.
   - **System Admin (`ADM-001`)**: Unrestricted access & White-Label Subscriber Customizer.

---

## Step 4: Test Visitor Operations & Stealth Watchlist 🚨

### A. Express Gate Check-In (Pre-Approved Visitor):
1. Go to **Visitor Management ➔ 🚀 Express Gate Entry & Tokens**.
2. Type Token Code **`VP-7041`** and click **`VERIFY CODE 🔍`**.
3. Review visitor details (*Sanjay Agarwal - Siemens India*), then click **`EXPRESS CHECK-IN VISITOR 🚀`**.

### B. Stealth Watchlist (Red-Flag Blacklist) Verification:
1. Switch to **Walk-In / New Check-In** sub-tab.
2. Enter Mobile Number **`9988776655`** (*Ramesh Rogue*).
3. **Expected Outcome**:
   - The visitor receives a discrete message: *"Notice: No visiting slots currently available for this plant site today. (Ref Code: ERR-SLOT-409)"*.
   - Security receives a **Red Alert Banner**: `🚨 RED-FLAG WATCHLIST BREACH DETECTED: Ramesh Rogue (9988776655) - Reason: EHS Violation - Refused PPE Helmet`.
   - Silent audit record logged in database table `watchlist_attempts`.

---

## Step 5: Test Pass Requests & Dual Notifications (WhatsApp + Email) ✉️📲

1. Switch role to **Security Guard (`SEC-101`)** or **System Admin (`ADM-001`)**.
2. Go to **Pass Authorizations ➔ Request Pass**.
3. Select **Gate Pass**, enter Person ID **`E1142`**, and click **`SUBMIT FOR APPROVAL`**.
4. **Expected Outcome**:
   - Toast notification appears: **`✉️ Email sent to Approver & 📲 Free WhatsApp Share Ready`**.
   - Opens a free WhatsApp `wa.me` deep link in a new tab with pre-filled message text.
   - Sends email alert payload to configured HOD email address (`/api/v1/notifications/email`).

---

## Step 6: Test Telephonic Call Fallback Override (`CALL OVERRIDE 📞`)

1. Switch role to **Vikram Shift In-Charge (`SEC-201`)**.
2. Go to **Pass Authorizations ➔ Approval Inbox**.
3. Find the pending request and click **`CALL OVERRIDE 📞`**.
4. Type Approver Name (*e.g., "Amit Varma HOD Manager"*), select reason (*e.g., "Primary Approver Unreachable / Phone Call Confirmed"*), and click **`CONFIRM TELEPHONIC OVERRIDE`**.
5. **Expected Outcome**:
   - Pass activates immediately (`Active`).
   - Immutable badge added: `📞 Call Override - Primary Unreachable (Call Confirmed)`.

---

## Step 7: Test Worker Kiosk & Green Pass Clearance 🟢

1. Go to **Worker Kiosk**.
2. Type Person ID **`E1027`**.
3. **Expected Outcome**:
   - The system displays the green clearance banner: **`🟢 ACTIVE GREEN PASS VERIFIED (GP1001)`**.
   - Shows authorized sites (*Site 1, Site 2*) and validity date (*31-Dec-26*).

---

## Step 8: Test 15-Day POC License Engine & Remote Kill-Switch 🔑

1. Check the header status pill: **`POC Trial Active (15d left)`**.
2. Check license status endpoint in browser:  
   👉 `http://localhost:8000/api/v1/license/status`
3. **Test Remote Kill-Switch (Revoking Access)**:
   Run the following cURL command in a separate terminal:
   ```bash
   curl -X POST http://localhost:8000/api/v1/license/update -H "Content-Type: application/json" -d "{\"tenantId\": \"BFCL\", \"licenseStatus\": \"REVOKED\"}"
   ```
4. Refresh `http://localhost:8000/`.  
   **Expected Outcome**: The web dashboard displays the **"POC Evaluation Period Completed" Lockout Modal**, blocking access.
5. Re-activate the license anytime:
   ```bash
   curl -X POST http://localhost:8000/api/v1/license/update -H "Content-Type: application/json" -d "{\"tenantId\": \"BFCL\", \"licenseStatus\": \"ACTIVE\"}"
   ```

---

## Step 9: Test White-Label Subscriber Customizer 🎨

1. Switch role to **System Admin (`ADM-001`)** and open **User & RBAC Admin**.
2. Locate the **SolveGate™ White-Label Subscriber Branding Customizer**:
   - Change **Subscriber Company Name** to any client.
   - Enter **Approver Notification Email** (`security@bfcl.com`).
   - Pick custom **Primary Corporate Color** and **Accent Color**.
3. Click **`SAVE & APPLY SUBSCRIBER BRANDING 🎨`**.
4. **Expected Outcome**: Entire web portal, sidebar, header titles, and email dispatch targets update dynamically.

---

## 📌 Verification Checklist

| Test Scenario | Action Performed | Expected Result | Status |
|---|---|---|---|
| **Server Startup** | `python server.py` | Runs on `http://localhost:8000/` with SQLite seed | Pass 🟢 |
| **Demo Tour** | Click `Record Demo Tour 🎥` | Automatic 8-scene walkthrough executes | Pass 🟢 |
| **RBAC Roles** | Switch roles (`SEC-101`, `MGR-301`) | Nav buttons & subtabs adjust dynamically | Pass 🟢 |
| **Stealth Blacklist** | Check-in `9988776655` | Discrete `ERR-SLOT-409` code + Silent Guard Alert | Pass 🟢 |
| **Dual Notifications**| Submit Pass Request | Dispatches Email payload + Opens WhatsApp link | Pass 🟢 |
| **Call Override** | Click `CALL OVERRIDE 📞` | Instant activation with phone audit badge | Pass 🟢 |
| **Green Pass** | Scan Worker `E1027` | Green clearance banner lights up for multi-site | Pass 🟢 |
| **License Kill-Switch**| Set status to `REVOKED` | Lockout modal blocks system immediately | Pass 🟢 |
| **White-Labeling** | Apply custom colors & title | Entire theme & email targets update live | Pass 🟢 |
