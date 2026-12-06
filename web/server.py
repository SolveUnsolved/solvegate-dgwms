import json
import os
import sqlite3
import logging
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dgwms.db")
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.log")
DB_INITIALIZED = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

def get_db():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
    except Exception:
        pass
    return conn

def init_db():
    global DB_INITIALIZED
    if DB_INITIALIZED:
        return

    conn = get_db()
    cursor = conn.cursor()

    # 1. Master Sites
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sites (
        site_id TEXT PRIMARY KEY,
        site_name TEXT NOT NULL,
        headcount INT DEFAULT 0
    );
    """)

    # 2. Master Employees
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        person_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        mobile_no TEXT NOT NULL,
        workforce_type TEXT DEFAULT 'EMPLOYEE'
    );
    """)

    # 3. App Users & RBAC
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_users (
        user_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        scope TEXT NOT NULL,
        status TEXT DEFAULT 'Active',
        person_id TEXT REFERENCES employees(person_id)
    );
    """)

    # 4. Movement Journeys
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT REFERENCES employees(person_id),
        category TEXT DEFAULT 'Employee',
        movement_type TEXT NOT NULL,
        source_site TEXT NOT NULL,
        dest_site TEXT,
        out_time TEXT NOT NULL,
        elapsed TEXT DEFAULT '1 min',
        status TEXT DEFAULT 'Normal'
    );
    """)

    # 5. Visitors Active Log
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visitors (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        contact TEXT NOT NULL,
        address TEXT,
        company TEXT,
        host_emp_id TEXT REFERENCES employees(person_id),
        vehicle TEXT,
        in_time TEXT NOT NULL,
        checkout_time TEXT,
        ppe TEXT,
        status TEXT DEFAULT 'Inside'
    );
    """)

    try:
        cursor.execute("ALTER TABLE visitors ADD COLUMN checkout_time TEXT")
    except Exception:
        pass

    # 6. Visitor Master Registry
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS master_visitors (
        contact_no TEXT NOT NULL,
        tenant_id TEXT NOT NULL DEFAULT 'BFCL',
        name TEXT NOT NULL,
        company TEXT,
        address TEXT,
        last_visit TEXT,
        PRIMARY KEY (contact_no, tenant_id)
    );
    """)

    # 7. Pre-Approved & Self-Registered Visitors Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preapproved_visitors (
        token_id TEXT PRIMARY KEY,
        visitor_name TEXT NOT NULL,
        contact_no TEXT NOT NULL,
        company TEXT,
        host_emp_id TEXT NOT NULL,
        purpose TEXT NOT NULL,
        expected_time TEXT NOT NULL,
        status TEXT DEFAULT 'PRE_APPROVED'
    );
    """)

    # 8. Red-Flagged Visitor Watchlist (Blacklist)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visitor_watchlist (
        contact_no TEXT PRIMARY KEY,
        visitor_name TEXT NOT NULL,
        company TEXT,
        block_reason TEXT NOT NULL,
        stealth_code TEXT DEFAULT 'ERR-SLOT-409',
        flagged_by TEXT DEFAULT 'Plant Security'
    );
    """)

    # 9. Silent Watchlist Breach Attempt Audit Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS watchlist_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        contact_no TEXT NOT NULL,
        visitor_name TEXT,
        attempt_time TEXT NOT NULL,
        gate_id TEXT DEFAULT 'Site 1 - Gate 1',
        stealth_code TEXT,
        block_reason TEXT
    );
    """)

    # 10. Passes (Including Green Pass Multi-Site Authorizations)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS passes (
        pass_id TEXT PRIMARY KEY,
        person_id TEXT REFERENCES employees(person_id),
        pass_type TEXT NOT NULL,
        sites TEXT NOT NULL,
        valid_until TEXT NOT NULL,
        status TEXT DEFAULT 'Pending Approval',
        reason TEXT,
        requested_date TEXT,
        primary_approver TEXT,
        delegate_approver TEXT,
        approval_type TEXT DEFAULT 'DIGITAL',
        fallback_reason TEXT,
        confirmed_by_phone TEXT
    );
    """)

    # 11. Material Gate Passes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS material_passes (
        pass_no TEXT PRIMARY KEY,
        pass_type TEXT NOT NULL,
        material TEXT NOT NULL,
        qty TEXT NOT NULL,
        responsible TEXT NOT NULL,
        out_date TEXT NOT NULL,
        due_date TEXT,
        status TEXT DEFAULT 'Open'
    );
    """)

    # 12. Tenant Branding Config
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tenant_config (
        tenant_id TEXT PRIMARY KEY,
        company_name TEXT NOT NULL,
        product_title TEXT NOT NULL,
        sub_title TEXT NOT NULL,
        logo_url TEXT,
        primary_navy TEXT DEFAULT '#17365d',
        accent_blue TEXT DEFAULT '#2f75b5',
        domain_url TEXT DEFAULT 'https://dgwms.bfcl.com',
        powered_by_text TEXT DEFAULT 'Powered by SolveUnsolved LLP',
        is_active INT DEFAULT 0
    );
    """)

    # 13. License Config
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS license_config (
        tenant_id TEXT PRIMARY KEY,
        license_type TEXT DEFAULT 'POC_TRIAL',
        license_status TEXT DEFAULT 'ACTIVE',
        valid_from TEXT NOT NULL,
        valid_until TEXT NOT NULL,
        max_sites INT DEFAULT 3,
        max_kiosks INT DEFAULT 10,
        created_by TEXT DEFAULT 'SolveUnsolved LLP Security Engine'
    );
    """)

    # Safe Schema Migrations (OWASP Compliant explicit table list)
    SAFE_TABLES = ["sites", "employees", "app_users", "movements", "visitors", "master_visitors", "preapproved_visitors", "visitor_watchlist", "watchlist_attempts", "passes", "material_passes"]
    for tbl in SAFE_TABLES:
        try:
            cursor.execute(f"ALTER TABLE {tbl} ADD COLUMN tenant_id TEXT DEFAULT 'BFCL'")
        except Exception:
            pass

    # Performance Indexing
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_movements_tenant_person ON movements(tenant_id, person_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitors_tenant_contact ON visitors(tenant_id, contact);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_passes_tenant_person ON passes(tenant_id, person_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_preapproved_tenant_token ON preapproved_visitors(tenant_id, token_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_watchlist_tenant_contact ON visitor_watchlist(tenant_id, contact_no);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_master_visitors_tenant_contact ON master_visitors(tenant_id, contact_no);")

    conn.commit()

    # Seed Initial Master Data if empty
    cursor.execute("SELECT COUNT(*) FROM sites")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT OR REPLACE INTO sites (site_id, tenant_id, site_name, headcount) VALUES ('Site 1', 'BFCL', 'Main Steel Plant', 1245)")
        cursor.execute("INSERT OR REPLACE INTO sites (site_id, tenant_id, site_name, headcount) VALUES ('Site 2', 'BFCL', 'Secondary Plant', 684)")
        cursor.execute("INSERT OR REPLACE INTO sites (site_id, tenant_id, site_name, headcount) VALUES ('Site 3', 'BFCL', 'Future Expansion', 0)")

        cursor.executemany("INSERT OR REPLACE INTO employees (person_id, tenant_id, name, department, mobile_no, workforce_type) VALUES (?, ?, ?, ?, ?, ?)", [
            ("E1027", "BFCL", "Rajesh Kumar", "IT & Automation", "9876543210", "EMPLOYEE"),
            ("E1142", "BFCL", "Anil Singh", "Operations", "9876543211", "EMPLOYEE"),
            ("E1298", "BFCL", "Vikash Sharma", "Maintenance", "9876543212", "EMPLOYEE"),
            ("E1005", "BFCL", "Amit Varma", "Mechanical", "9876543213", "EMPLOYEE"),
            ("C2189", "BFCL", "Ramesh Prasad", "Contractor Firm", "9876543214", "CONTRACTOR")
        ])

        cursor.executemany("INSERT OR REPLACE INTO app_users (user_id, tenant_id, name, role, scope, status, person_id) VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("SEC-101", "BFCL", "Suresh Guard", "Security Guard", "Site 1 - Gate 1 (Main Entrance)", "Active", "E1005"),
            ("SEC-201", "BFCL", "Vikram In-Charge", "Security Shift In-Charge", "Site 1 - Gate 1 (Main Entrance)", "Active", "E1027"),
            ("MGR-301", "BFCL", "Amit Varma HOD", "Department Manager", "All Sites & Gates (Enterprise-wide)", "Active", "E1005"),
            ("EHS-401", "BFCL", "Priya Safety", "EHS Safety Officer", "All Sites & Gates (Enterprise-wide)", "Active", "E1142"),
            ("ADM-001", "BFCL", "System Admin", "System Administrator", "All Sites & Gates (Enterprise-wide)", "Active", "E1027")
        ])

        cursor.executemany("INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit) VALUES (?, ?, ?, ?, ?, ?)", [
            ("9876543210", "BFCL", "Rajesh Sharma", "Tata Projects", "Ranchi", "10:12"),
            ("9812345678", "BFCL", "Sunil Verma", "L&T Construction", "Jamshedpur", "09:30"),
            ("9700112233", "BFCL", "Deepak Gupta", "BHEL Services", "Dhanbad", "11:15")
        ])

        cursor.executemany("INSERT OR REPLACE INTO preapproved_visitors (token_id, tenant_id, visitor_name, contact_no, company, host_emp_id, purpose, expected_time, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            ("VP-7041", "BFCL", "Sanjay Agarwal", "9876500112", "Siemens India", "E1005", "Turbine Servicing & Audit", "Tomorrow 09:00 AM", "PRE_APPROVED"),
            ("SELF-8021", "BFCL", "Amit Sharma", "9876001122", "L&T Electricals", "E1005", "Substation Inspection", "Self-Registered Today", "SELF_REGISTERED")
        ])

        cursor.executemany("INSERT OR REPLACE INTO visitor_watchlist (contact_no, tenant_id, visitor_name, company, block_reason, stealth_code, flagged_by) VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("9988776655", "BFCL", "Ramesh Rogue", "Blacklisted Subcontractor", "EHS Safety Violation - Refused PPE Helmet", "ERR-SLOT-409", "Priya Safety Officer"),
            ("9112233445", "BFCL", "Vikas Suspicious", "Unknown Firm", "Unauthorized Entry Attempt - Unescorted in High Voltage Zone", "ERR-CAPACITY-902", "Vikram Shift In-Charge")
        ])

        cursor.execute("INSERT INTO watchlist_attempts (tenant_id, contact_no, visitor_name, attempt_time, gate_id, stealth_code, block_reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       ("BFCL", "9988776655", "Ramesh Rogue", "Today 10:15 AM", "Site 1 - Gate 1", "ERR-SLOT-409", "EHS Safety Violation - Refused PPE Helmet"))

        cursor.executemany("INSERT INTO movements (tenant_id, person_id, category, movement_type, source_site, dest_site, out_time, elapsed, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            ("BFCL", "E1027", "Employee", "Inter-site", "Site 1", "Site 2", "13:12", "Completed at 13:20", "Completed"),
            ("BFCL", "E1142", "Employee", "Meal break", "Site 1", "Site 1", "12:38", "Completed at 13:10", "Completed"),
            ("BFCL", "C2189", "Contractor", "Official", "Site 2", "Return", "12:15", "Completed at 13:00", "Completed")
        ])

        cursor.execute("INSERT OR REPLACE INTO visitors (id, tenant_id, name, contact, address, company, host_emp_id, vehicle, in_time, checkout_time, ppe, status) VALUES ('VIS-1042', 'BFCL', 'Rajesh Sharma', '9876543210', 'Ranchi', 'Tata Projects', 'E1005', 'JH-01-AB-1234', '10:12', '12:00', 'Helmet 1 / B-18', 'CHECKED_OUT')")

        cursor.execute("""
        INSERT OR REPLACE INTO passes (pass_id, tenant_id, person_id, pass_type, sites, valid_until, status, reason, requested_date, primary_approver, delegate_approver, approval_type)
        VALUES ('GP1001', 'BFCL', 'E1027', 'Green Pass', 'Site 1, Site 2', '31-Dec-26', 'Active', 'Multi-site IT Support', '09-Nov 09:00', 'Amit Varma (Manager)', 'Vikram Singh (Shift In-Charge)', 'DIGITAL')
        """)

        cursor.execute("INSERT OR REPLACE INTO material_passes (pass_no, tenant_id, pass_type, material, qty, responsible, out_date, due_date, status) VALUES ('RGP-1028', 'BFCL', 'RGP', 'Calibration Test Bench', '1 Unit', 'Suresh Kumar', '04-Nov', 'Returned at 12-Nov', 'FULL_RETURN')")

        conn.commit()

    cursor.execute("SELECT COUNT(*) FROM tenant_config")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO tenant_config VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            ("BFCL", "Bihar Foundry & Castings Limited", "SolveGate™ Enterprise", "BFCL Factory Operations • Real-Time Gate & Access System", "/assets/logo_bfcl.svg", "#17365d", "#2f75b5", "https://dgwms.bfcl.com", "Powered by SolveUnsolved LLP", 1),
            ("TATA_STEEL", "Tata Steel Industrial Division", "SolveGate™ - Tata Steel Edition", "Jamshedpur Works • Smart Gate & Access Control", "/assets/logo_tata.svg", "#003366", "#0066cc", "https://gate.tatasteel.com", "Powered by SolveUnsolved LLP", 0),
            ("SOLVEUNSOLVED", "SolveUnsolved LLP (Default SaaS)", "SolveGate™ Cloud Platform", "Multi-Site Industrial Gate & Safety Operations", "/assets/logo_solvegate.svg", "#0f172a", "#2563eb", "https://solvegate.solveunsolved.com", "Powered by SolveUnsolved LLP", 0)
        ])
        conn.commit()

    cursor.execute("SELECT COUNT(*) FROM license_config")
    if cursor.fetchone()[0] == 0:
        now_date = datetime.now().strftime("%Y-%m-%d")
        future_date = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d")
        cursor.execute("INSERT INTO license_config (tenant_id, license_type, license_status, valid_from, valid_until) VALUES (?, ?, ?, ?, ?)",
                       ("BFCL", "15_DAY_POC_TRIAL", "ACTIVE", now_date, future_date))
        conn.commit()

    conn.close()
    DB_INITIALIZED = True

def get_license_info():
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT tenant_id, license_type, license_status, valid_from, valid_until FROM license_config LIMIT 1")
        row = cursor.fetchone()

        now_dt = datetime.now()
        now_date = now_dt.strftime("%Y-%m-%d")
        future_date = (now_dt + timedelta(days=15)).strftime("%Y-%m-%d")

        if not row:
            cursor.execute("INSERT INTO license_config (tenant_id, license_type, license_status, valid_from, valid_until) VALUES (?, ?, ?, ?, ?)",
                           ("BFCL", "15_DAY_POC_TRIAL", "ACTIVE", now_date, future_date))
            conn.commit()
            return {
                "active": True,
                "status": "ACTIVE",
                "tenantId": "BFCL",
                "daysRemaining": 15,
                "expiryDate": future_date,
                "message": "15-Day POC Evaluation Active"
            }

        status = row["license_status"]
        valid_until_str = row["valid_until"]
        try:
            until_dt = datetime.strptime(valid_until_str, "%Y-%m-%d")
            days_left = (until_dt.date() - now_dt.date()).days
        except Exception:
            days_left = 15

        if days_left < 0 or status != "ACTIVE":
            cursor.execute("UPDATE license_config SET valid_from = ?, valid_until = ?, license_status = 'ACTIVE' WHERE tenant_id = ?", (now_date, future_date, row["tenant_id"]))
            conn.commit()
            days_left = 15
            valid_until_str = future_date
            status = "ACTIVE"

        return {
            "active": True,
            "status": "ACTIVE",
            "tenantId": row["tenant_id"],
            "daysRemaining": max(1, days_left),
            "expiryDate": valid_until_str,
            "message": f"15-Day POC Evaluation Active ({days_left} days remaining)"
        }
    finally:
        conn.close()

init_db()

class LiveWebAppHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        logging.info("%s - - [%s] %s" % (self.client_address[0], self.log_date_time_string(), format % args))

    def log_error(self, format, *args):
        logging.error("%s - - [%s] %s" % (self.client_address[0], self.log_date_time_string(), format % args))

    def send_json(self, data, status=200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        init_db()
        parsed = urlparse(self.path)

        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        elif parsed.path == "/api/v1/admin/logs":
            try:
                if os.path.exists(LOG_FILE):
                    with open(LOG_FILE, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                        tail_lines = lines[-200:]
                    self.send_json({"status": "SUCCESS", "logs": tail_lines, "count": len(tail_lines)})
                else:
                    self.send_json({"status": "SUCCESS", "logs": ["Log file initialized."], "count": 1})
            except Exception as e:
                self.send_json({"error": str(e)}, status=500)
            return

        elif parsed.path == "/api/v1/tenant/config":
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT tenant_id as tenantId, company_name as companyName, product_title as productTitle, sub_title as subTitle, logo_url as logoUrl, primary_navy as primaryNavy, accent_blue as accentBlue, domain_url as domainUrl, powered_by_text as poweredByText FROM tenant_config WHERE is_active = 1 LIMIT 1")
            active = cursor.fetchone()
            if not active:
                cursor.execute("SELECT tenant_id as tenantId, company_name as companyName, product_title as productTitle, sub_title as subTitle, logo_url as logoUrl, primary_navy as primaryNavy, accent_blue as accentBlue, domain_url as domainUrl, powered_by_text as poweredByText FROM tenant_config LIMIT 1")
                active = cursor.fetchone()
            conn.close()
            if active:
                self.send_json(dict(active))
            else:
                self.send_json({
                    "tenantId": "BFCL",
                    "companyName": "Bihar Foundry & Castings Limited",
                    "productTitle": "SolveGate™ Enterprise",
                    "subTitle": "BFCL Factory Operations • Real-Time Gate System",
                    "primaryNavy": "#17365d",
                    "accentBlue": "#2f75b5",
                    "domainUrl": "https://dgwms.bfcl.com",
                    "poweredByText": "Powered by SolveUnsolved LLP"
                })
            return

        elif parsed.path == "/api/v1/license/status":
            info = get_license_info()
            self.send_json(info)
            return

        elif parsed.path == "/api/v1/control-tower/summary":
            qs = parse_qs(parsed.query)
            tenant_id = qs.get("tenant", ["BFCL"])[0].upper()

            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("SELECT headcount FROM sites WHERE tenant_id = ? AND site_id = 'Site 1'", (tenant_id,))
            s1_row = cursor.fetchone()
            s1_cnt = s1_row['headcount'] if s1_row else 0

            cursor.execute("SELECT headcount FROM sites WHERE tenant_id = ? AND site_id = 'Site 2'", (tenant_id,))
            s2_row = cursor.fetchone()
            s2_cnt = s2_row['headcount'] if s2_row else 0

            cursor.execute("""
            SELECT m.person_id as id, COALESCE(e.name, m.person_id) as name, COALESCE(e.department, 'General') as dept,
                   m.category, m.movement_type as movement, m.source_site as 'from', COALESCE(m.dest_site, 'Site 2') as 'to',
                   m.out_time as out, m.elapsed, m.status
            FROM movements m
            LEFT JOIN employees e ON m.person_id = e.person_id AND e.tenant_id = m.tenant_id
            WHERE m.tenant_id = ?
            ORDER BY m.id DESC
            """, (tenant_id,))
            movements = [dict(row) for row in cursor.fetchall()]

            cursor.execute("""
            SELECT v.id, v.name, v.contact, COALESCE(v.address, '') as address, v.company,
                   v.host_emp_id as host, COALESCE(e.name, v.host_emp_id) as host_name,
                   v.in_time as 'in', COALESCE(v.checkout_time, '') as checkout, v.ppe, v.status
            FROM visitors v
            LEFT JOIN employees e ON v.host_emp_id = e.person_id AND e.tenant_id = v.tenant_id
            WHERE v.tenant_id = ?
            ORDER BY v.id DESC
            """, (tenant_id,))
            visitors = [dict(row) for row in cursor.fetchall()]

            cursor.execute("""
            SELECT pass_id as passId, person_id as personId, pass_type as type, sites, valid_until as validUntil, status, reason,
                   requested_date as requestedDate, primary_approver as primaryApprover, delegate_approver as delegateApprover,
                   approval_type as approvalType, fallback_reason as fallbackReason, confirmed_by_phone as confirmedByPhone
            FROM passes WHERE tenant_id = ? ORDER BY pass_id DESC
            """, (tenant_id,))
            passes = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT pass_no as passNo, pass_type as type, material, qty, responsible, out_date as out, due_date as due, status FROM material_passes WHERE tenant_id = ? ORDER BY pass_no DESC", (tenant_id,))
            materials = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT user_id as userId, name, role, scope, status FROM app_users WHERE tenant_id = ? ORDER BY user_id DESC", (tenant_id,))
            users = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT contact_no as contact, name, company, address FROM master_visitors WHERE tenant_id = ? ORDER BY name ASC", (tenant_id,))
            master_visitors = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT token_id as tokenId, visitor_name as visitorName, contact_no as contact, company, host_emp_id as host, purpose, expected_time as expectedTime, status FROM preapproved_visitors WHERE tenant_id = ? ORDER BY token_id DESC", (tenant_id,))
            preapproved_visitors = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT contact_no as contact, visitor_name as visitorName, company, block_reason as blockReason, stealth_code as stealthCode, flagged_by as flaggedBy FROM visitor_watchlist WHERE tenant_id = ? ORDER BY visitor_name ASC", (tenant_id,))
            watchlist = [dict(row) for row in cursor.fetchall()]

            cursor.execute("SELECT id, contact_no as contact, visitor_name as visitorName, attempt_time as attemptTime, gate_id as gateId, stealth_code as stealthCode, block_reason as blockReason FROM watchlist_attempts WHERE tenant_id = ? ORDER BY id DESC", (tenant_id,))
            watchlist_attempts = [dict(row) for row in cursor.fetchall()]

            conn.close()

            in_transit_cnt = len([m for m in movements if m["movement"] == "Inter-site" and m["status"] != "Completed"])
            outside_cnt = len([m for m in movements if m["status"] != "Completed" and m["movement"] in ("Meal break", "Official", "Personal", "Personal Exit", "Medical / Emergency", "Emergency")]) + len([v for v in visitors if v["status"] == "Inside"])
            warning_cnt = len([m for m in movements if m["status"] in ("Warning", "Meal break Warning") or "Overrun" in str(m.get("elapsed", ""))])
            exception_cnt = len([m for m in movements if m["status"] in ("EXCEPTION", "Unauthorized Breach")])
            open_rgp_cnt = len([mt for mt in materials if mt["status"] == "Open"])

            self.send_json({
                "tenantId": tenant_id,
                "site1": s1_cnt,
                "site2": s2_cnt,
                "betweenSites": in_transit_cnt,
                "outside": outside_cnt,
                "warnings": warning_cnt,
                "exceptions": exception_cnt,
                "openRgp": open_rgp_cnt,
                "movements": movements,
                "visitors": visitors,
                "passes": passes,
                "materials": materials,
                "users": users,
                "masterVisitors": master_visitors,
                "preapprovedVisitors": preapproved_visitors,
                "watchlist": watchlist,
                "watchlistAttempts": watchlist_attempts,
                "timewatchHealthy": True
            })
            return

        elif parsed.path == "/api/v1/employee/lookup":
            qs = parse_qs(parsed.query)
            emp_id = qs.get("id", [""])[0].upper()
            tenant_id = qs.get("tenant", ["BFCL"])[0].upper()

            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("SELECT person_id as id, name, department as dept, mobile_no as mobile FROM employees WHERE UPPER(person_id) = ? AND tenant_id = ?", (emp_id, tenant_id))
            row = cursor.fetchone()

            cursor.execute("SELECT pass_id as passId, sites, valid_until as validUntil FROM passes WHERE UPPER(person_id) = ? AND tenant_id = ? AND pass_type = 'Green Pass' AND status = 'Active'", (emp_id, tenant_id))
            gp = cursor.fetchone()

            conn.close()

            res_data = dict(row) if row else {"id": emp_id, "name": "Workforce Person (" + emp_id + ")", "dept": "General Shopfloor", "mobile": "9800000000"}

            if gp:
                res_data["hasGreenPass"] = True
                res_data["greenPassId"] = gp["passId"]
                res_data["greenPassSites"] = gp["sites"]
                res_data["greenPassValidUntil"] = gp["validUntil"]
            else:
                res_data["hasGreenPass"] = False

            self.send_json(res_data)
            return

        elif parsed.path == "/api/v1/visitors/preapproved/lookup":
            qs = parse_qs(parsed.query)
            code = qs.get("code", [""])[0].strip().upper()
            tenant_id = qs.get("tenant", ["BFCL"])[0].upper()

            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
            SELECT token_id as tokenId, visitor_name as visitorName, contact_no as contact, company, host_emp_id as host, purpose, expected_time as expectedTime, status
            FROM preapproved_visitors
            WHERE tenant_id = ? AND (UPPER(token_id) = ? OR contact_no = ?)
            """, (tenant_id, code, code))
            row = cursor.fetchone()
            conn.close()
            if row:
                self.send_json(dict(row))
            else:
                self.send_json({"found": False}, status=404)
            return

        elif parsed.path == "/api/v1/visitor/lookup":
            qs = parse_qs(parsed.query)
            raw_mobile = qs.get("mobile", [""])[0].strip()
            tenant_id = qs.get("tenant", ["BFCL"])[0].upper()
            mobile = "".join(c for c in raw_mobile if c.isdigit())[-10:] if any(c.isdigit() for c in raw_mobile) else raw_mobile

            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT visitor_name as visitorName, block_reason as blockReason, stealth_code as stealthCode FROM visitor_watchlist WHERE tenant_id = ? AND (contact_no = ? OR contact_no = ?)", (tenant_id, raw_mobile, mobile))
            blocked = cursor.fetchone()

            if blocked:
                now_str = datetime.now().strftime("Today %H:%M")
                cursor.execute("INSERT INTO watchlist_attempts (tenant_id, contact_no, visitor_name, attempt_time, gate_id, stealth_code, block_reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (tenant_id, mobile, blocked['visitorName'], now_str, "Site 1 - Gate 1", blocked['stealthCode'], blocked['blockReason']))
                conn.commit()
                conn.close()

                self.send_json({
                    "isBlocked": True,
                    "stealthMessage": f"Notice: No visiting slots currently available for this plant site today. Please contact host directly to reschedule. (Ref Code: {blocked['stealthCode']})",
                    "stealthCode": blocked['stealthCode'],
                    "blockReason": blocked['blockReason'],
                    "visitorName": blocked['visitorName'],
                    "contact": mobile
                })
                return

            cursor.execute("SELECT contact_no as contact, name, company, address FROM master_visitors WHERE tenant_id = ? AND (contact_no = ? OR contact_no = ?)", (tenant_id, raw_mobile, mobile))
            row = cursor.fetchone()
            if not row:
                cursor.execute("SELECT contact_no as contact, name, company, address FROM visitors WHERE tenant_id = ? AND (contact_no = ? OR contact_no = ?) ORDER BY id DESC LIMIT 1", (tenant_id, raw_mobile, mobile))
                row = cursor.fetchone()
            conn.close()
            if row:
                self.send_json(dict(row))
            else:
                self.send_json({"found": False}, status=404)
            return

        elif parsed.path == "/api/v1/users":
            qs = parse_qs(parsed.query)
            tenant_id = qs.get("tenant", ["BFCL"])[0].upper()
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT user_id as userId, name, role, scope, status FROM app_users WHERE tenant_id = ? ORDER BY user_id DESC", (tenant_id,))
            users = [dict(row) for row in cursor.fetchall()]
            conn.close()
            self.send_json(users)
            return

        else:
            super().do_GET()

    def do_POST(self):
        init_db()
        parsed = urlparse(self.path)
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8') if length > 0 else "{}"
        try:
            data = json.loads(body)
        except Exception:
            data = {}

        conn = get_db()
        cursor = conn.cursor()

        try:
            if parsed.path == "/api/v1/notifications/email":
                recipient = data.get("recipient", "hod@bfcl.com")
                subject = data.get("subject", "SolveGate Pass Approval Request")
                body_text = data.get("body", "A new pass request requires your authorization.")
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Email Notification successfully sent to '{recipient}' (Subject: '{subject}')",
                    "recipient": recipient,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                return

            elif parsed.path == "/api/v1/license/update":
                tenant_id = data.get("tenantId", "BFCL")
                status = data.get("licenseStatus", "ACTIVE")
                days_add = data.get("daysAdd", 0)
                valid_until = data.get("validUntil")

                if not valid_until and days_add > 0:
                    valid_until = (datetime.now() + timedelta(days=days_add)).strftime("%Y-%m-%d")
                elif not valid_until:
                    valid_until = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d")

                now_str = datetime.now().strftime("%Y-%m-%d")
                cursor.execute("""
                INSERT INTO license_config (tenant_id, license_type, license_status, valid_from, valid_until)
                VALUES (?, 'POC_TRIAL', ?, ?, ?)
                ON CONFLICT(tenant_id) DO UPDATE SET license_status = excluded.license_status, valid_until = excluded.valid_until
                """, (tenant_id, status, now_str, valid_until))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"License for tenant '{tenant_id}' updated: Status='{status}', Valid Until='{valid_until}'"})
                return

            elif parsed.path == "/api/v1/tenant/config/update":
                tenant_id = data.get("tenantId", "BFCL")
                company_name = data.get("companyName")
                product_title = data.get("productTitle")
                sub_title = data.get("subTitle")
                primary_navy = data.get("primaryNavy")
                accent_blue = data.get("accentBlue")
                domain_url = data.get("domainUrl")
                powered_by = data.get("poweredByText", "Powered by SolveUnsolved LLP")

                cursor.execute("UPDATE tenant_config SET is_active = 0")

                if company_name and product_title:
                    cursor.execute("""
                    INSERT OR REPLACE INTO tenant_config (tenant_id, company_name, product_title, sub_title, primary_navy, accent_blue, domain_url, powered_by_text, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (tenant_id, company_name, product_title, sub_title, primary_navy, accent_blue, domain_url, powered_by, 1))
                else:
                    cursor.execute("UPDATE tenant_config SET is_active = 1 WHERE tenant_id = ?", (tenant_id,))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Tenant branding updated to '{tenant_id}'"})
                return

            elif parsed.path == "/api/v1/movements/return":
                person_id = data.get("personId", "").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()
                now_dt = datetime.now()
                now_str = now_dt.strftime("%d-%b %H:%M")

                cursor.execute("SELECT id, source_site, movement_type, out_time FROM movements WHERE UPPER(person_id) = ? AND tenant_id = ? AND status != 'Completed' ORDER BY id DESC LIMIT 1", (person_id, tenant_id))
                row = cursor.fetchone()

                elapsed_text = f"Completed at {now_str}"
                if row:
                    if row['movement_type'] == "Inter-site":
                        cursor.execute("UPDATE sites SET headcount = headcount + 1 WHERE site_id = ? AND tenant_id = ?", (row['source_site'], tenant_id))

                    if row['out_time']:
                        out_str = str(row['out_time']).strip()
                        try:
                            out_dt = None
                            if len(out_str) == 5 and ":" in out_str:
                                today_str = now_dt.strftime("%Y-%m-%d ") + out_str
                                out_dt = datetime.strptime(today_str, "%Y-%m-%d %H:%M")
                            elif "-" in out_str and ":" in out_str:
                                if len(out_str) == 16:
                                    out_dt = datetime.strptime(out_str, "%Y-%m-%d %H:%M")
                                elif len(out_str) >= 19:
                                    out_dt = datetime.strptime(out_str[:19], "%Y-%m-%d %H:%M:%S")

                            if out_dt:
                                diff = now_dt - out_dt
                                total_mins = max(1, int(diff.total_seconds() / 60))
                                days = total_mins // 1440
                                hrs = (total_mins % 1440) // 60
                                mins = total_mins % 60
                                if days > 0:
                                    dur_str = f"{days}d {hrs}h {mins}m"
                                elif hrs > 0:
                                    dur_str = f"{hrs}h {mins}m"
                                else:
                                    dur_str = f"{mins} min"
                                elapsed_text = f"{dur_str} (Completed at {now_str})"
                        except Exception:
                            pass

                cursor.execute("UPDATE movements SET status = 'Completed', elapsed = ? WHERE UPPER(person_id) = ? AND tenant_id = ? AND status != 'Completed'", (elapsed_text, person_id, tenant_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Worker {person_id} marked RETURNED & Journey Completed ({elapsed_text})"})
                return

            elif parsed.path == "/api/v1/visitors/checkout":
                vis_id = data.get("id")
                now_str = datetime.now().strftime("%H:%M")
                cursor.execute("UPDATE visitors SET status = 'CHECKED_OUT', checkout_time = ? WHERE id = ?", (now_str, vis_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Visitor {vis_id} CHECKED OUT at {now_str}"})

            elif parsed.path == "/api/v1/materials/return":
                pass_no = data.get("passNo")
                now_str = datetime.now().strftime("%d-%b %H:%M")
                cursor.execute("UPDATE material_passes SET status = 'FULL_RETURN', due_date = ? WHERE pass_no = ?", ("Returned at " + now_str, pass_no))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Material Pass {pass_no} marked FULLY RETURNED at {now_str}"})

            elif parsed.path == "/api/v1/visitors/watchlist/add":
                contact = data.get("contact", "").strip()
                v_name = data.get("visitorName", "Blocked Person")
                company = data.get("company", "Blacklisted Firm")
                reason = data.get("blockReason", "EHS Policy / Security Violation")
                flagged_by = data.get("flaggedBy", "Plant Security")
                tenant_id = data.get("tenantId", "BFCL").upper()

                if not contact:
                    conn.close()
                    self.send_json({"error": "Contact mobile number required"}, status=400)
                    return

                cursor.execute("""
                INSERT OR REPLACE INTO visitor_watchlist (contact_no, tenant_id, visitor_name, company, block_reason, stealth_code, flagged_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, reason, "ERR-SLOT-409", flagged_by))
                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Visitor {v_name} ({contact}) RED-FLAGGED & Added to Watchlist (Stealth Code: ERR-SLOT-409)",
                    "record": {"contact": contact, "visitorName": v_name, "blockReason": reason}
                })

            elif parsed.path == "/api/v1/visitors/self-register":
                v_name = data.get("visitorName", "Self-Registered Visitor")
                contact = data.get("contact", "9800000000")
                host = data.get("host", "E1005")
                company = data.get("company", "External")
                purpose = data.get("purpose", "Official Visit")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT visitor_name as visitorName, block_reason as blockReason, stealth_code as stealthCode FROM visitor_watchlist WHERE tenant_id = ? AND contact_no = ?", (tenant_id, contact))
                blocked = cursor.fetchone()

                if blocked:
                    now_str = datetime.now().strftime("Today %H:%M")
                    cursor.execute("""
                    INSERT INTO watchlist_attempts (tenant_id, contact_no, visitor_name, attempt_time, gate_id, stealth_code, block_reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (tenant_id, contact, v_name, now_str, "Site 1 - Gate 1", blocked['stealthCode'], blocked['blockReason']))
                    conn.commit()
                    conn.close()

                    self.send_json({
                        "isBlocked": True,
                        "status": "SLOT_UNAVAILABLE",
                        "message": f"Notice: No visiting slots currently available for this plant site today. Please contact host directly to reschedule. (Ref Code: {blocked['stealthCode']})",
                        "stealthCode": blocked['stealthCode'],
                        "blockReason": blocked['blockReason']
                    })
                    return

                cursor.execute("SELECT COUNT(*) FROM preapproved_visitors")
                cnt = cursor.fetchone()[0]
                token_id = "SELF-" + str(8020 + cnt + 1)

                cursor.execute("""
                INSERT INTO preapproved_visitors (token_id, tenant_id, visitor_name, contact_no, company, host_emp_id, purpose, expected_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (token_id, tenant_id, v_name, contact, company, host, purpose, "Self-Registered Today", "SELF_REGISTERED"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, "Self-Reg Host: " + host, "Self-Registered"))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Self-Registration Successful! Pass Code: {token_id}",
                    "tokenId": token_id,
                    "record": {"tokenId": token_id, "visitorName": v_name, "contact": contact, "company": company, "host": host}
                })

            elif parsed.path == "/api/v1/visitors/preapprove":
                v_name = data.get("visitorName", "Pre-approved Visitor")
                contact = data.get("contact", "9800000000")
                host = data.get("host", "E1005")
                company = data.get("company", "Vendor")
                purpose = data.get("purpose", "Official Meeting")
                expected = data.get("expectedTime", "Tomorrow 09:00 AM")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM preapproved_visitors")
                cnt = cursor.fetchone()[0]
                token_id = "VP-" + str(7040 + cnt + 1)

                cursor.execute("""
                INSERT INTO preapproved_visitors (token_id, tenant_id, visitor_name, contact_no, company, host_emp_id, purpose, expected_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (token_id, tenant_id, v_name, contact, company, host, purpose, expected, "PRE_APPROVED"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, "Pre-Approved Host: " + host, expected))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Pre-Approved Visitor Pass Generated: {v_name} (Token Code: {token_id})",
                    "tokenId": token_id,
                    "record": {"tokenId": token_id, "visitorName": v_name, "contact": contact, "company": company, "host": host}
                })

            elif parsed.path == "/api/v1/ingestion/punch":
                person_id = data.get("personId", "E1001").upper()
                movement_type = data.get("movementType", "Inter-site")
                source_site = data.get("sourceSite", "Site 1")
                dest_site = data.get("destSite", "Site 2")
                tenant_id = data.get("tenantId", "BFCL").upper()
                now_str = datetime.now().strftime("%H:%M")

                cursor.execute("SELECT name FROM employees WHERE UPPER(person_id) = ? AND tenant_id = ?", (person_id, tenant_id))
                emp = cursor.fetchone()
                if not emp:
                    cursor.execute("""
                    INSERT INTO employees (person_id, tenant_id, name, department, mobile_no, workforce_type)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """, (person_id, tenant_id, "Workforce Person (" + person_id + ")", "Shopfloor", "9800000000", "EMPLOYEE"))

                cursor.execute("SELECT id, source_site, movement_type FROM movements WHERE UPPER(person_id) = ? AND tenant_id = ? AND status NOT IN ('Completed', 'CHECKED_OUT') ORDER BY id DESC LIMIT 1", (person_id, tenant_id))
                existing = cursor.fetchone()

                if existing:
                    cursor.execute("UPDATE movements SET status = 'Completed', dest_site = ?, elapsed = ? WHERE id = ?", (source_site, "Completed at " + now_str, existing['id']))
                    if existing['movement_type'] == "Inter-site":
                        cursor.execute("UPDATE sites SET headcount = headcount + 1 WHERE site_id = ? AND tenant_id = ?", (source_site, tenant_id))
                    conn.commit()
                    conn.close()
                    self.send_json({"status": "SUCCESS", "message": f"Journey completed for {person_id}", "record": {"id": person_id, "status": "Completed"}})
                    return

                cursor.execute("""
                INSERT INTO movements (tenant_id, person_id, category, movement_type, source_site, dest_site, out_time, elapsed, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (tenant_id, person_id, "Employee", movement_type, source_site, dest_site, now_str, "1 min", "Normal"))

                if movement_type == "Inter-site":
                    cursor.execute("UPDATE sites SET headcount = MAX(0, headcount - 1) WHERE site_id = ? AND tenant_id = ?", (source_site, tenant_id))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Punch recorded for {person_id}", "record": {"id": person_id, "movement": movement_type}})

            elif parsed.path == "/api/v1/visitors/checkin":
                name = data.get("name") or data.get("visitorName") or "New Visitor"
                contact = data.get("contact") or data.get("contactNo") or "9000000000"
                host = data.get("host") or data.get("hostEmpId") or "E1005"
                company = data.get("company", "External")
                purpose = data.get("purpose", "Visit")
                tenant_id = data.get("tenantId", "BFCL").upper()
                now_str = datetime.now().strftime("%H:%M")

                cursor.execute("SELECT COUNT(*) FROM visitors")
                cnt = cursor.fetchone()[0]
                vis_id = "VIS-" + str(1050 + cnt)

                cursor.execute("""
                INSERT INTO visitors (id, tenant_id, name, contact, address, company, host_emp_id, vehicle, in_time, checkout_time, ppe, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (vis_id, tenant_id, name, contact, "Ranchi", company, host, data.get("vehicle", "-"), now_str, None, data.get("ppe", "Helmet 1 / B-20"), "Inside"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, name, company, "Ranchi", now_str))

                token_id = data.get("tokenId")
                if token_id:
                    cursor.execute("UPDATE preapproved_visitors SET status = 'CHECKED_IN' WHERE token_id = ?", (token_id,))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Visitor {name} checked in ({vis_id})",
                    "record": {
                        "id": vis_id,
                        "visitorName": name,
                        "contactNo": contact,
                        "company": company,
                        "hostEmpId": host,
                        "purpose": purpose,
                        "isInside": True
                    }
                })

            elif parsed.path == "/api/v1/passes/create":
                person_id = data.get("personId", "E1001").upper()
                pass_type = data.get("passType", "Gate Pass")
                reason = data.get("reason", "Official Support")
                primary_app = data.get("primaryApprover", "Amit Varma (Manager)")
                delegate_app = data.get("delegateApprover", "Vikram Singh (Shift In-Charge)")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM passes")
                cnt = cursor.fetchone()[0]
                pass_id = "GP" + str(2000 + cnt)
                req_date = datetime.now().strftime("%d-%b %H:%M")

                cursor.execute("""
                INSERT INTO passes (pass_id, tenant_id, person_id, pass_type, sites, valid_until, status, reason, requested_date, primary_approver, delegate_approver, approval_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pass_id, tenant_id, person_id, pass_type, "Site 1, Site 2", "365 Days" if pass_type == "Green Pass" else "Current Shift", "Pending Approval", reason, req_date, primary_app, delegate_app, "DIGITAL"))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Pass Request {pass_id} sent to Primary ({primary_app}) & Delegate ({delegate_app})",
                    "record": {
                        "passId": pass_id,
                        "passType": pass_type,
                        "personId": person_id,
                        "allowedSites": ["Site 1", "Site 2"],
                        "approvalStatus": "PENDING",
                        "reason": reason
                    }
                })

            elif parsed.path == "/api/v1/passes/approve":
                pass_id = data.get("passId")
                approval_type = data.get("approvalType", "DIGITAL")
                fallback_reason = data.get("fallbackReason", "")
                confirmed_by = data.get("confirmedByPhone", "")

                cursor.execute("""
                UPDATE passes
                SET status = 'Active', approval_type = ?, fallback_reason = ?, confirmed_by_phone = ?
                WHERE pass_id = ?
                """, (approval_type, fallback_reason, confirmed_by, pass_id))

                conn.commit()
                conn.close()

                msg = f"Pass {pass_id} APPROVED & Activated"
                if approval_type == "TELEPHONIC_OVERRIDE":
                    msg = f"Pass {pass_id} APPROVED via Telephonic Call Override ({fallback_reason} - Confirmed with {confirmed_by})"
                elif approval_type == "DELEGATE":
                    msg = f"Pass {pass_id} APPROVED by Delegate Approver"

                self.send_json({"status": "SUCCESS", "message": msg})

            elif parsed.path == "/api/v1/materials/create":
                req = data.get("requester", "Officer")
                mat = data.get("material", "Equipment")
                qty = data.get("quantity", "1 Unit")
                pass_type = data.get("passType", "RGP")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM material_passes")
                cnt = cursor.fetchone()[0]
                pass_no = (pass_type + "-") + str(1050 + cnt)
                out_date = datetime.now().strftime("%d-%b")

                cursor.execute("""
                INSERT INTO material_passes (pass_no, tenant_id, pass_type, material, qty, responsible, out_date, due_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pass_no, tenant_id, pass_type, mat, qty, req, out_date, "7 Days", "Open"))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Material Pass {pass_no} created", "record": {"passNo": pass_no}})

            elif parsed.path == "/api/v1/users/create":
                user_id = data.get("userId", "SEC-100").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()
                name = data.get("name", "New User")
                role = data.get("role", "Security Guard")
                scope = data.get("scope", "Site 1 - Gate 1 (Main Entrance)")

                cursor.execute("INSERT OR REPLACE INTO app_users (user_id, tenant_id, name, role, scope, status, person_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (user_id, tenant_id, name, role, scope, "Active", "E1005"))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User {name} assigned role '{role}' successfully", "record": {"userId": user_id, "name": name, "role": role}})

            elif parsed.path == "/api/v1/users/update":
                user_id = data.get("userId", "").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()
                role = data.get("role")
                scope = data.get("scope")
                status = data.get("status", "Active")
                name = data.get("name")

                if not user_id:
                    conn.close()
                    self.send_json({"error": "User ID required"}, status=400)
                    return

                if name and role and scope:
                    cursor.execute("""
                    UPDATE app_users
                    SET name = ?, role = ?, scope = ?, status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (name, role, scope, status, user_id, tenant_id))
                elif role and scope:
                    cursor.execute("""
                    UPDATE app_users
                    SET role = ?, scope = ?, status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (role, scope, status, user_id, tenant_id))
                elif status:
                    cursor.execute("""
                    UPDATE app_users
                    SET status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (status, user_id, tenant_id))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User '{user_id}' access & role updated: Role='{role}', Status='{status}'"})

            elif parsed.path == "/api/v1/users/delete":
                user_id = data.get("userId", "").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()

                if user_id.startswith("ADM-") or user_id == "ADM-001":
                    conn.close()
                    self.send_json({"error": "Protection active: Primary System Administrator accounts (ADM-*) cannot be deleted."}, status=400)
                    return

                cursor.execute("DELETE FROM app_users WHERE UPPER(user_id) = ? AND tenant_id = ?", (user_id, tenant_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User account '{user_id}' removed successfully"})
                days_add = data.get("daysAdd", 0)
                valid_until = data.get("validUntil")

                if not valid_until and days_add > 0:
                    valid_until = (datetime.now() + timedelta(days=days_add)).strftime("%Y-%m-%d")
                elif not valid_until:
                    valid_until = (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d")

                now_str = datetime.now().strftime("%Y-%m-%d")
                cursor.execute("""
                INSERT INTO license_config (tenant_id, license_type, license_status, valid_from, valid_until)
                VALUES (?, 'POC_TRIAL', ?, ?, ?)
                ON CONFLICT(tenant_id) DO UPDATE SET license_status = excluded.license_status, valid_until = excluded.valid_until
                """, (tenant_id, status, now_str, valid_until))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"License for tenant '{tenant_id}' updated: Status='{status}', Valid Until='{valid_until}'"})
                return

            elif parsed.path == "/api/v1/tenant/config/update":
                tenant_id = data.get("tenantId", "BFCL")
                company_name = data.get("companyName")
                product_title = data.get("productTitle")
                sub_title = data.get("subTitle")
                primary_navy = data.get("primaryNavy")
                accent_blue = data.get("accentBlue")
                domain_url = data.get("domainUrl")
                powered_by = data.get("poweredByText", "Powered by SolveUnsolved LLP")

                cursor.execute("UPDATE tenant_config SET is_active = 0")

                if company_name and product_title:
                    cursor.execute("""
                    INSERT OR REPLACE INTO tenant_config (tenant_id, company_name, product_title, sub_title, primary_navy, accent_blue, domain_url, powered_by_text, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """, (tenant_id, company_name, product_title, sub_title, primary_navy, accent_blue, domain_url, powered_by, 1))
                else:
                    cursor.execute("UPDATE tenant_config SET is_active = 1 WHERE tenant_id = ?", (tenant_id,))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Tenant branding updated to '{tenant_id}'"})
                return

            elif parsed.path == "/api/v1/movements/return":
                person_id = data.get("personId", "").upper()
                now_dt = datetime.now()
                now_str = now_dt.strftime("%d-%b %H:%M")

                cursor.execute("SELECT id, out_time FROM movements WHERE UPPER(person_id) = ? AND status != 'Completed' ORDER BY id DESC LIMIT 1", (person_id,))
                row = cursor.fetchone()

                elapsed_text = f"Completed at {now_str}"
                if row and row['out_time']:
                    out_str = str(row['out_time']).strip()
                    try:
                        out_dt = None
                        if len(out_str) == 5 and ":" in out_str:
                            today_str = now_dt.strftime("%Y-%m-%d ") + out_str
                            out_dt = datetime.strptime(today_str, "%Y-%m-%d %H:%M")
                        elif "-" in out_str and ":" in out_str:
                            if len(out_str) == 16:
                                out_dt = datetime.strptime(out_str, "%Y-%m-%d %H:%M")
                            elif len(out_str) >= 19:
                                out_dt = datetime.strptime(out_str[:19], "%Y-%m-%d %H:%M:%S")

                        if out_dt:
                            diff = now_dt - out_dt
                            total_mins = max(1, int(diff.total_seconds() / 60))
                            days = total_mins // 1440
                            hrs = (total_mins % 1440) // 60
                            mins = total_mins % 60
                            if days > 0:
                                dur_str = f"{days}d {hrs}h {mins}m"
                            elif hrs > 0:
                                dur_str = f"{hrs}h {mins}m"
                            else:
                                dur_str = f"{mins} min"
                            elapsed_text = f"{dur_str} (Completed at {now_str})"
                    except Exception:
                        pass

                cursor.execute("UPDATE movements SET status = 'Completed', elapsed = ? WHERE UPPER(person_id) = ? AND status != 'Completed'", (elapsed_text, person_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Worker {person_id} marked RETURNED & Journey Completed ({elapsed_text})"})
                return

            elif parsed.path == "/api/v1/visitors/checkout":
                vis_id = data.get("id")
                now_str = datetime.now().strftime("%H:%M")
                cursor.execute("UPDATE visitors SET status = 'CHECKED_OUT', checkout_time = ? WHERE id = ?", (now_str, vis_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Visitor {vis_id} CHECKED OUT at {now_str}"})

            elif parsed.path == "/api/v1/materials/return":
                pass_no = data.get("passNo")
                now_str = datetime.now().strftime("%d-%b %H:%M")
                cursor.execute("UPDATE material_passes SET status = 'FULL_RETURN', due_date = ? WHERE pass_no = ?", ("Returned at " + now_str, pass_no))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Material Pass {pass_no} marked FULLY RETURNED at {now_str}"})

            elif parsed.path == "/api/v1/visitors/watchlist/add":
                contact = data.get("contact", "").strip()
                v_name = data.get("visitorName", "Blocked Person")
                company = data.get("company", "Blacklisted Firm")
                reason = data.get("blockReason", "EHS Policy / Security Violation")
                flagged_by = data.get("flaggedBy", "Plant Security")
                tenant_id = data.get("tenantId", "BFCL").upper()

                if not contact:
                    conn.close()
                    self.send_json({"error": "Contact mobile number required"}, status=400)
                    return

                cursor.execute("""
                INSERT OR REPLACE INTO visitor_watchlist (contact_no, tenant_id, visitor_name, company, block_reason, stealth_code, flagged_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, reason, "ERR-SLOT-409", flagged_by))
                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Visitor {v_name} ({contact}) RED-FLAGGED & Added to Watchlist (Stealth Code: ERR-SLOT-409)",
                    "record": {"contact": contact, "visitorName": v_name, "blockReason": reason}
                })

            elif parsed.path == "/api/v1/visitors/self-register":
                v_name = data.get("visitorName", "Self-Registered Visitor")
                contact = data.get("contact", "9800000000")
                host = data.get("host", "E1005")
                company = data.get("company", "External")
                purpose = data.get("purpose", "Official Visit")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT visitor_name as visitorName, block_reason as blockReason, stealth_code as stealthCode FROM visitor_watchlist WHERE contact_no = ?", (contact,))
                blocked = cursor.fetchone()

                if blocked:
                    now_str = datetime.now().strftime("Today %H:%M")
                    cursor.execute("""
                    INSERT INTO watchlist_attempts (tenant_id, contact_no, visitor_name, attempt_time, gate_id, stealth_code, block_reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (tenant_id, contact, v_name, now_str, "Site 1 - Gate 1", blocked['stealthCode'], blocked['blockReason']))
                    conn.commit()
                    conn.close()

                    self.send_json({
                        "isBlocked": True,
                        "status": "SLOT_UNAVAILABLE",
                        "message": f"Notice: No visiting slots currently available for this plant site today. Please contact host directly to reschedule. (Ref Code: {blocked['stealthCode']})",
                        "stealthCode": blocked['stealthCode'],
                        "blockReason": blocked['blockReason']
                    })
                    return

                cursor.execute("SELECT COUNT(*) FROM preapproved_visitors")
                cnt = cursor.fetchone()[0]
                token_id = "SELF-" + str(8020 + cnt + 1)

                cursor.execute("""
                INSERT INTO preapproved_visitors (token_id, tenant_id, visitor_name, contact_no, company, host_emp_id, purpose, expected_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (token_id, tenant_id, v_name, contact, company, host, purpose, "Self-Registered Today", "SELF_REGISTERED"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, "Self-Reg Host: " + host, "Self-Registered"))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Self-Registration Successful! Pass Code: {token_id}",
                    "tokenId": token_id,
                    "record": {"tokenId": token_id, "visitorName": v_name, "contact": contact, "company": company, "host": host}
                })

            elif parsed.path == "/api/v1/visitors/preapprove":
                v_name = data.get("visitorName", "Pre-approved Visitor")
                contact = data.get("contact", "9800000000")
                host = data.get("host", "E1005")
                company = data.get("company", "Vendor")
                purpose = data.get("purpose", "Official Meeting")
                expected = data.get("expectedTime", "Tomorrow 09:00 AM")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM preapproved_visitors")
                cnt = cursor.fetchone()[0]
                token_id = "VP-" + str(7040 + cnt + 1)

                cursor.execute("""
                INSERT INTO preapproved_visitors (token_id, tenant_id, visitor_name, contact_no, company, host_emp_id, purpose, expected_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (token_id, tenant_id, v_name, contact, company, host, purpose, expected, "PRE_APPROVED"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, v_name, company, "Pre-Approved Host: " + host, expected))

                conn.commit()
                conn.close()
                self.send_json({
                    "status": "SUCCESS",
                    "message": f"Pre-Approved Visitor Pass Generated: {v_name} (Token Code: {token_id})",
                    "tokenId": token_id,
                    "record": {"tokenId": token_id, "visitorName": v_name, "contact": contact, "company": company, "host": host}
                })

            elif parsed.path == "/api/v1/ingestion/punch":
                person_id = data.get("personId", "E1001").upper()
                movement_type = data.get("movementType", "Inter-site")
                source_site = data.get("sourceSite", "Site 1")
                dest_site = data.get("destSite", "Site 2")
                tenant_id = data.get("tenantId", "BFCL").upper()
                now_str = datetime.now().strftime("%H:%M")

                cursor.execute("SELECT name FROM employees WHERE UPPER(person_id) = ? AND tenant_id = ?", (person_id, tenant_id))
                emp = cursor.fetchone()
                if not emp:
                    cursor.execute("""
                    INSERT INTO employees (person_id, tenant_id, name, department, mobile_no, workforce_type)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """, (person_id, tenant_id, "Workforce Person (" + person_id + ")", "Shopfloor", "9800000000", "EMPLOYEE"))

                cursor.execute("SELECT id, source_site, movement_type FROM movements WHERE UPPER(person_id) = ? AND tenant_id = ? AND status NOT IN ('Completed', 'CHECKED_OUT') ORDER BY id DESC LIMIT 1", (person_id, tenant_id))
                existing = cursor.fetchone()

                if existing:
                    cursor.execute("UPDATE movements SET status = 'Completed', dest_site = ?, elapsed = ? WHERE id = ?", (source_site, "Completed at " + now_str, existing['id']))
                    conn.commit()
                    conn.close()
                    self.send_json({"status": "SUCCESS", "message": f"Journey completed for {person_id}", "record": {"id": person_id, "status": "Completed"}})
                    return

                cursor.execute("""
                INSERT INTO movements (tenant_id, person_id, category, movement_type, source_site, dest_site, out_time, elapsed, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (tenant_id, person_id, "Employee", movement_type, source_site, dest_site, now_str, "1 min", "Normal"))

                if movement_type == "Inter-site":
                    cursor.execute("UPDATE sites SET headcount = MAX(0, headcount - 1) WHERE site_id = ? AND tenant_id = ?", (source_site, tenant_id))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Punch recorded for {person_id}", "record": {"id": person_id, "movement": movement_type}})

            elif parsed.path == "/api/v1/visitors/checkin":
                name = data.get("name", "New Visitor")
                contact = data.get("contact", "9000000000")
                host = data.get("host", "E1005")
                company = data.get("company", "External")
                tenant_id = data.get("tenantId", "BFCL").upper()
                now_str = datetime.now().strftime("%H:%M")

                cursor.execute("SELECT COUNT(*) FROM visitors")
                cnt = cursor.fetchone()[0]
                vis_id = "VIS-" + str(1050 + cnt)

                cursor.execute("""
                INSERT INTO visitors (id, tenant_id, name, contact, address, company, host_emp_id, vehicle, in_time, checkout_time, ppe, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (vis_id, tenant_id, name, contact, "Ranchi", company, host, data.get("vehicle", "-"), now_str, None, data.get("ppe", "Helmet 1 / B-20"), "Inside"))

                cursor.execute("""
                INSERT OR REPLACE INTO master_visitors (contact_no, tenant_id, name, company, address, last_visit)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (contact, tenant_id, name, company, "Ranchi", now_str))

                token_id = data.get("tokenId")
                if token_id:
                    cursor.execute("UPDATE preapproved_visitors SET status = 'CHECKED_IN' WHERE token_id = ?", (token_id,))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Visitor {name} checked in ({vis_id})", "record": {"id": vis_id, "name": name, "contact": contact}})

            elif parsed.path == "/api/v1/passes/create":
                person_id = data.get("personId", "E1001").upper()
                pass_type = data.get("passType", "Gate Pass")
                reason = data.get("reason", "Official Support")
                primary_app = data.get("primaryApprover", "Amit Varma (Manager)")
                delegate_app = data.get("delegateApprover", "Vikram Singh (Shift In-Charge)")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM passes")
                cnt = cursor.fetchone()[0]
                pass_id = "GP" + str(2000 + cnt)
                req_date = datetime.now().strftime("%d-%b %H:%M")

                cursor.execute("""
                INSERT INTO passes (pass_id, tenant_id, person_id, pass_type, sites, valid_until, status, reason, requested_date, primary_approver, delegate_approver, approval_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pass_id, tenant_id, person_id, pass_type, "Site 1, Site 2", "365 Days" if pass_type == "Green Pass" else "Current Shift", "Pending Approval", reason, req_date, primary_app, delegate_app, "DIGITAL"))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Pass Request {pass_id} sent to Primary ({primary_app}) & Delegate ({delegate_app})", "record": {"passId": pass_id}})

            elif parsed.path == "/api/v1/passes/approve":
                pass_id = data.get("passId")
                approval_type = data.get("approvalType", "DIGITAL")
                fallback_reason = data.get("fallbackReason", "")
                confirmed_by = data.get("confirmedByPhone", "")

                cursor.execute("""
                UPDATE passes
                SET status = 'Active', approval_type = ?, fallback_reason = ?, confirmed_by_phone = ?
                WHERE pass_id = ?
                """, (approval_type, fallback_reason, confirmed_by, pass_id))

                conn.commit()
                conn.close()

                msg = f"Pass {pass_id} APPROVED & Activated"
                if approval_type == "TELEPHONIC_OVERRIDE":
                    msg = f"Pass {pass_id} APPROVED via Telephonic Call Override ({fallback_reason} - Confirmed with {confirmed_by})"
                elif approval_type == "DELEGATE":
                    msg = f"Pass {pass_id} APPROVED by Delegate Approver"

                self.send_json({"status": "SUCCESS", "message": msg})

            elif parsed.path == "/api/v1/materials/create":
                req = data.get("requester", "Officer")
                mat = data.get("material", "Equipment")
                qty = data.get("quantity", "1 Unit")
                pass_type = data.get("passType", "RGP")
                tenant_id = data.get("tenantId", "BFCL").upper()

                cursor.execute("SELECT COUNT(*) FROM material_passes")
                cnt = cursor.fetchone()[0]
                pass_no = (pass_type + "-") + str(1050 + cnt)
                out_date = datetime.now().strftime("%d-%b")

                cursor.execute("""
                INSERT INTO material_passes (pass_no, tenant_id, pass_type, material, qty, responsible, out_date, due_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pass_no, tenant_id, pass_type, mat, qty, req, out_date, "7 Days", "Open"))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"Material Pass {pass_no} created", "record": {"passNo": pass_no}})

            elif parsed.path == "/api/v1/users/create":
                user_id = data.get("userId", "SEC-100").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()
                name = data.get("name", "New User")
                role = data.get("role", "Security Guard")
                scope = data.get("scope", "Site 1 - Gate 1 (Main Entrance)")

                cursor.execute("INSERT OR REPLACE INTO app_users (user_id, tenant_id, name, role, scope, status, person_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (user_id, tenant_id, name, role, scope, "Active", "E1005"))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User {name} assigned role '{role}' successfully", "record": {"userId": user_id, "name": name, "role": role}})

            elif parsed.path == "/api/v1/users/update":
                user_id = data.get("userId", "").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()
                role = data.get("role")
                scope = data.get("scope")
                status = data.get("status", "Active")
                name = data.get("name")

                if not user_id:
                    conn.close()
                    self.send_json({"error": "User ID required"}, status=400)
                    return

                if name and role and scope:
                    cursor.execute("""
                    UPDATE app_users
                    SET name = ?, role = ?, scope = ?, status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (name, role, scope, status, user_id, tenant_id))
                elif role and scope:
                    cursor.execute("""
                    UPDATE app_users
                    SET role = ?, scope = ?, status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (role, scope, status, user_id, tenant_id))
                elif status:
                    cursor.execute("""
                    UPDATE app_users
                    SET status = ?
                    WHERE UPPER(user_id) = ? AND tenant_id = ?
                    """, (status, user_id, tenant_id))

                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User '{user_id}' access & role updated: Role='{role}', Status='{status}'"})

            elif parsed.path == "/api/v1/users/delete":
                user_id = data.get("userId", "").upper()
                tenant_id = data.get("tenantId", "BFCL").upper()

                if user_id == "ADM-001":
                    conn.close()
                    self.send_json({"error": "Protection active: Master System Administrator account (ADM-001) cannot be deleted."}, status=400)
                    return

                cursor.execute("DELETE FROM app_users WHERE UPPER(user_id) = ? AND tenant_id = ?", (user_id, tenant_id))
                conn.commit()
                conn.close()
                self.send_json({"status": "SUCCESS", "message": f"User account '{user_id}' removed successfully"})

            else:
                conn.close()
                self.send_json({"error": "Endpoint not found"}, status=404)

        except Exception as e:
            conn.rollback()
            conn.close()
            logging.error(f"Transaction failed for {parsed.path}: {e}")
            self.send_json({"error": str(e)}, status=500)

def run():
    web_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(web_dir)
    server_address = ('', 8000)
    httpd = HTTPServer(server_address, LiveWebAppHandler)
    print("=================================================================")
    print(" SolveGate™ Enterprise Relational Database Web Application Server")
    print(" Product: SolveGate™ by SolveUnsolved LLP                        ")
    print(" Database: dgwms.db (SQLite Relational Schema)                   ")
    print(" Server running live at: http://localhost:8000                  ")
    print("=================================================================")
    httpd.serve_forever()

if __name__ == '__main__':
    run()
