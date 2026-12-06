# BFCL Digital Gate & Workforce Management System (DGWMS)
## Production Prerequisites Document

---

## 1. Introduction
This document defines the comprehensive technical, hardware, software, network, and operational prerequisites required to deploy the **BFCL Digital Gate & Workforce Management System (DGWMS)** in an actual production steel plant environment across **Site 1**, **Site 2**, and **Site 3**.

---

## 2. Hardware Infrastructure Prerequisites

### 2.1 Central On-Premise Application & Database Servers
To ensure 24/7 high availability, zero downtime, and fault tolerance across factory shifts, the central backend must be deployed on a redundant server pair:

| Component | Minimum Specification (Production) | Recommended Specification |
|---|---|---|
| **Server Count** | 2 Servers (Primary + Hot Standby) | 2 Servers + 1 Disaster Recovery (DR) Node |
| **Processor (CPU)** | 8 Cores (Intel Xeon / AMD EPYC @ 2.5GHz+) | 16 Cores |
| **System Memory (RAM)** | 32 GB ECC DDR4 | 64 GB ECC DDR4 |
| **Storage (SSD/NVMe)** | 500 GB Enterprise NVMe (RAID 10) | 1 TB Enterprise NVMe (RAID 10) |
| **Network Interface** | Dual 1 Gbps NIC (Bonded for Failover) | Dual 10 Gbps NIC |
| **Power Supply** | Redundant Hot-Swappable Power Supply (1+1) | Redundant Power + Dedicated UPS |

---

### 2.2 Gate Kiosk Terminals (Fixed Gate Scanners)
Industrial-grade Android tablets deployed at Gate 1 and Gate 2 for worker movement scanning:

- **Form Factor**: 10.1-inch Rugged Industrial Android Tablet with VESA wall/desk mount enclosure.
- **Operating System**: Android 11.0 or higher.
- **Protection Rating**: IP65 ingress protection (water, heavy steel plant dust, and vibration resistant).
- **Connectivity**:
  - Primary: Gigabit Ethernet (PoE - Power over Ethernet preferred).
  - Secondary / Backup: Dual-band Wi-Fi (802.11ac) + 4G LTE SIM failover.
- **Peripherals**:
  - Integrated 2D Barcode/QR Code Scanner.
  - USB / NFC RFID Card Reader (13.56 MHz / 125 kHz dual-frequency).
  - Front Camera (5MP+) for face recognition fallback.

---

### 2.3 Security Guard Handheld Mobile Scanners
Portable handheld devices for mobile gate guards conducting visitor check-ins, contractor verification, and emergency muster roll calls:

- **Form Factor**: Rugged Handheld Mobile Terminal.
- **Operating System**: Android 10.0 or higher.
- **Protection Rating**: IP67 rating with 1.5m drop resistance.
- **Features**: Integrated RFID reader, high-speed 2D barcode scanner, 5000mAh+ hot-swappable battery.

---

### 2.4 Biometric Gate Hardware (Timewatch Integration)
- **Timewatch Facial Recognition / Palm / RFID Terminals** installed at all pedestrian turnstiles.
- **Network Interface**: Static IP assigned on factory LAN.
- **Push API Support**: Firmware configured to push real-time HTTP JSON payloads to `https://dgwms-api.bfcl.com/api/v1/ingestion/punch`.

---

### 2.5 Gate Electrical & Network Backup Infrastructure
- **Uninterruptible Power Supply (UPS)**: Dedicated 2 KVA online UPS at every gate providing a minimum of **2 hours backup time** for Kiosks, Timewatch devices, network switches, and turnstiles.
- **Industrial Network Switches**: Managed PoE+ switches with optical fiber uplinks between Site 1, Site 2, and the Central Server Room.

---

## 3. Software & Runtime Prerequisites

### 3.1 Server Operating System & Environment
- **Supported OS**:
  - Linux: Ubuntu Server 22.04 LTS / Red Hat Enterprise Linux (RHEL) 9.2 / Rocky Linux 9.
  - Windows: Windows Server 2022.
- **Python Runtime**: Python 3.10 or higher.
- **Web Server & Reverse Proxy**: NGINX 1.24+ (handling SSL termination, HTTP/2, and rate limiting).
- **WSGI Application Server**: Gunicorn 21.0+ (running multiple worker processes).

---

### 3.2 Database Management System
- **Database Engine**: PostgreSQL 15.0 or higher.
- **High Availability**: Streaming Replication (Primary-Standby pair) with PgBouncer connection pooling.
- **Storage Strategy**: Automated daily encrypted WAL backups retained for 90 days; monthly historical archives retained for 3 years.

---

### 3.3 SSL Certificate & Domain Prerequisites
- **Internal Domain Name**: `dgwms.bfcl.com` (Control Tower Web Dashboard) & `dgwms-api.bfcl.com` (Mobile REST APIs).
- **SSL/TLS Certificate**: Enterprise CA-signed TLS 1.3 X.509 Certificate installed on NGINX proxy.

---

## 4. Network & Security Firewall Prerequisites

The following port permissions must be configured in factory firewalls and network routers:

| Source | Destination | Port | Protocol | Purpose |
|---|---|---|---|---|
| Kiosk Tablets / Mobile Handhelds | Central Server (`dgwms-api.bfcl.com`) | `443` | HTTPS | Mobile App REST API & Sync |
| Desktop Browsers | Central Server (`dgwms.bfcl.com`) | `443` | HTTPS | Control Tower Web Application |
| Timewatch Biometric Terminals | Central Server | `8000` / `443` | HTTP/HTTPS | Real-Time Biometric Punch Push |
| NGINX Reverse Proxy | Python WSGI Server | `8000` | HTTP (Local) | Internal Application Gateway |
| Primary Database Server | Standby Database Server | `5432` | TCP | PostgreSQL Streaming Replication |
| Central Server | Enterprise Active Directory / LDAP | `636` | LDAPS | User Authentication & RBAC |

---

## 5. Master Data Prerequisites

Prior to system launch, the following master datasets must be prepared and loaded into PostgreSQL:

1. **Employee Master**: Employee ID, Full Name, Department, Designation, Contact Mobile, Home Site (Site 1/2/3), Shift Roster, Emergency Contact.
2. **Contractor Company Master**: Company Registration ID, Contractor Name, Work Order Numbers, Work Order Validity, Internal BFCL Sponsor Manager.
3. **Site & Gate Location Master**: Site IDs (`Site 1`, `Site 2`, `Site 3`), Gate IDs (`Gate 1 Main`, `Gate 2 Material`, `Gate 3 Emergency`), GPS Geofence boundaries.
4. **PPE Catalogue Master**: Item codes and safety return rules for Helmets, Safety Shoes, Reflective Vests, Safety Glasses, and Harnesses.
