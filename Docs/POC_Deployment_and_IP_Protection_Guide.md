# BFCL SolveGate™ 15-Day POC Deployment & IP Protection Master Manual
**Author:** SolveUnsolved LLP  
**Product:** Digital Gate & Workforce Management System (DGWMS / SolveGate™)  
**Target Client:** Bihar Foundry & Castings Limited (BFCL) & Industrial Enterprise Prospects  

---

## 📋 Executive Summary & Code Readiness Analysis

### 1. Code Readiness Status: **100% READY FOR POC** 🟢
The SolveGate™ system is fully engineered, functional, and ready for a 10 to 15-day live Proof of Concept (POC) evaluation:
- **Web Control Tower Portal**: Real-time headcount card metrics, live movement log with 1-click return actions, visitor check-in/checkout with PPE tracking, stealth red-flag watchlist (`ERR-SLOT-409`), pre-approval QR code generator, green pass multi-site authorization, telephonic call fallback modal, material gate passes (RGP/NRGP), alcohol safety audits, and multi-tenant white-labelling engine.
- **Android Kiosk Application**: Native Kotlin app featuring Room SQLite offline database persistence, tap deduplication (10s threshold), auto-reconciliation, and dynamic API base URL switching.
- **Backend & SQLite Master Engine**: Built-in seed engine pre-loaded with realistic BFCL master data (sites, employees, visitors, passes, material records).

---

## 🔒 4-Pillar Strategy to Protect Intellectual Property (IP)

To ensure BFCL or competitors **cannot copy, decompile, or steal your source code**, implement the following 4-pillar protection model:

| Protection Pillar | Implementation Method | Result / Security Level |
|---|---|---|
| **1. Cloud SaaS Hosting** | Host `server.py` on your private AWS/Render/Railway cloud server. Share **only the HTTPS Web URL**. | **100% Private Code**. No backend Python or DB code is ever transferred to BFCL hardware. |
| **2. APK ProGuard Obfuscation** | Compile Android app with R8/ProGuard (`isMinifyEnabled = true`). | **Decompilation Immune**. Bytecode becomes unreadable scrambled symbols (`a.b.c()`). |
| **3. Remote License Kill-Switch** | Built-in `/api/v1/license/status` & `/api/v1/license/update` endpoints. | **Total Access Control**. Revoke or lock access instantly after 15 days from your terminal. |
| **4. POC Legal NDA Contract** | Execute 15-Day Evaluation Agreement prior to issuing credentials. | **Legal Protection**. Standard non-disclosure & anti-reverse-engineering terms. |

---

## 🚀 Step 1: Deploying Backend & Web Portal on Private Cloud (SaaS)

### Option A: Hosting on Render.com / Railway.app (Recommended for 15-Day Persistence)
1. Push your repository to a **Private GitHub / GitLab repository**.
2. Connect your private repo to Render or Railway.
3. Set Environment / Start Command:
   ```bash
   python web/server.py
   ```
4. Access your live private web portal URL (e.g., `https://bfcl-solvegate.onrender.com`).

### Option B: Hosting on Vercel
- Link private repository to Vercel.
- Vercel automatically deploys the serverless backend using `web/api/index.py`.
- *Note*: Source code remains 100% private and invisible to visitors.

---

## 📱 Step 2: Compiling Obfuscated Release APK for Android Tablets

Before handing over Android tablets or APK files to BFCL, build a signed release APK with ProGuard obfuscation enabled:

1. Open Terminal in project root:
   ```cmd
   cd D:\SolveUnsolved\BFCL\DGWMS
   ```
2. Build Release APK:
   ```cmd
   .\gradlew assembleRelease
   ```
3. The obfuscated APK will be generated at:
   `app/build/outputs/apk/release/app-release-unsigned.apk` (or signed release APK).
4. Install on client evaluation tablets via USB:
   ```cmd
   adb install -r app/build/outputs/apk/release/app-release.apk
   ```

---

## 🔑 Step 3: Managing the 15-Day License Kill-Switch

Your backend includes a remote licensing engine (`license_config` table).

### 1. Check Current License Status:
```bash
curl https://your-cloud-domain.com/api/v1/license/status
```
**Response**:
```json
{
  "active": true,
  "status": "ACTIVE",
  "tenantId": "BFCL",
  "daysRemaining": 15,
  "expiryDate": "2026-04-15",
  "message": "15-Day POC Evaluation Active (15 days remaining)"
}
```

### 2. Extend License (e.g. Add 7 More Days):
```bash
curl -X POST https://your-cloud-domain.com/api/v1/license/update \
     -H "Content-Type: application/json" \
     -d '{"tenantId": "BFCL", "licenseStatus": "ACTIVE", "daysAdd": 7}'
```

### 3. Deactivate / Lock License Immediately (Remote Kill-Switch):
```bash
curl -X POST https://your-cloud-domain.com/api/v1/license/update \
     -H "Content-Type: application/json" \
     -d '{"tenantId": "BFCL", "licenseStatus": "REVOKED"}'
```
*Effect*: Upon revocation or trial expiration, the Web Portal immediately displays the **"POC Evaluation Period Completed" Lockout Screen**, preventing further access until activated.

---

## 📜 Step 4: Commercial 15-Day POC Evaluation Agreement Template

*(Provide this agreement to BFCL for signature before handing over access credentials)*

```text
================================================================================
                      SOFTWARE EVALUATION & POC AGREEMENT
================================================================================

This Evaluation Agreement ("Agreement") is entered into as of [Date], by and
between:

DEVELOPER: SolveUnsolved LLP, India ("Provider")
CLIENT:    Bihar Foundry & Castings Limited ("Client")

1. PURPOSE & TRIAL PERIOD:
   Provider grants Client a non-exclusive, non-transferable, revocable trial
   license to evaluate the SolveGate™ Enterprise Digital Gate & Workforce Management
   System solely for internal evaluation for a period of fifteen (15) days starting
   from [Start Date] to [End Date].

2. PROPRIETARY RIGHTS & NO SOURCE CODE TRANSFER:
   Client acknowledges that all title, ownership, source code, designs, APIs,
   algorithms, trademarks, and intellectual property rights in SolveGate™ remain
   exclusively with SolveUnsolved LLP. No source code or rights are transferred under
   this Agreement.

3. RESTRICTIONS:
   Client agrees NOT to:
   a) Copy, modify, decompile, reverse engineer, or disassemble the application or APK.
   b) Share URL credentials, API access, or system screenshots/workflows with any
      third party, competitor, or contractor.
   c) Attempt to bypass or modify the 15-day evaluation license lock.

4. DATA & TERMINATION:
   Upon expiration of the 15-day evaluation period, Provider reserves the right to
   deactivate remote access. Client evaluation data can be exported upon request.

IN WITNESS WHEREOF, the parties have executed this Agreement:

For Bihar Foundry & Castings Ltd:            For SolveUnsolved LLP:

Signature: ______________________            Signature: ______________________
Name:      ______________________            Name:      ______________________
Title:     ______________________            Title:     Partner / Authorized Signatory
Date:      ______________________            Date:      ______________________
================================================================================
```

---

## 🏁 Summary Checklist Before Handing Over to Client

- [x] Backend hosted on private cloud (Render / AWS / Railway / Vercel).
- [x] ProGuard obfuscation configured in `app/build.gradle.kts` & `proguard-rules.pro`.
- [x] Dynamic `setBaseUrl()` & license check enabled in `ApiService.kt`.
- [x] Remote Kill-Switch endpoint `/api/v1/license/status` & `/api/v1/license/update` active.
- [x] Web Control Tower lockout screen configured for trial expiry.
- [x] Signed 15-Day POC Evaluation Agreement.
