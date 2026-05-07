import sqlite3

DB_NAME = "logistics.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shipments (
        shipment_id TEXT PRIMARY KEY,
        tracking_number TEXT UNIQUE,
        origin TEXT,
        destination TEXT,
        carrier_name TEXT,
        carrier_type TEXT,
        service_level TEXT,
        shipped_at TEXT,
        original_expected_delivery TEXT,
        current_expected_delivery TEXT,
        is_delayed INTEGER,
        total_delay_hours INTEGER,
        delay_reason TEXT,
        delay_location TEXT,
        current_location TEXT,
        current_status TEXT,
        current_timestamp TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS route_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shipment_id TEXT,
        location TEXT,
        status TEXT,
        timestamp TEXT,
        carrier TEXT,
        delay_hours INTEGER,
        delay_reason TEXT,
        FOREIGN KEY (shipment_id) REFERENCES shipments(shipment_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_number TEXT,
        rating INTEGER,
        comments TEXT,
        previous_summary TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_number TEXT,
        role TEXT,
        message TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    )
    """)

    conn.commit()
    conn.close()
    print("Tables created successfully!")

def get_shipment_by_tracking(tracking_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM shipments WHERE tracking_number = ?",
        (tracking_number,)
    )
    shipment = cursor.fetchone()
    conn.close()
    return shipment

def get_route_logs(shipment_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM route_logs WHERE shipment_id = ? ORDER BY timestamp",
        (shipment_id,)
    )
    logs = cursor.fetchall()
    conn.close()
    return logs

def save_feedback(tracking_number, rating, comments, previous_summary):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO feedback (tracking_number, rating, comments, previous_summary)
    VALUES (?, ?, ?, ?)
    """, (tracking_number, rating, comments, previous_summary))
    conn.commit()
    conn.close()

def get_previous_feedback(tracking_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT rating, comments FROM feedback
    WHERE tracking_number = ?
    ORDER BY created_at DESC
    LIMIT 3
    """, (tracking_number,))
    feedback = cursor.fetchall()
    conn.close()
    return feedback

def save_chat_message(tracking_number, role, message):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO chat_history (tracking_number, role, message)
    VALUES (?, ?, ?)
    """, (tracking_number, role, message))
    conn.commit()
    conn.close()

def get_chat_history(tracking_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT role, message FROM chat_history
    WHERE tracking_number = ?
    ORDER BY created_at ASC
    """, (tracking_number,))
    history = cursor.fetchall()
    conn.close()
    return history

def get_active_shipments():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM shipments
        WHERE current_status IN ('In Transit', 'On Hold', 'Delayed', 'Out for Delivery', 'Rerouted')
        ORDER BY current_timestamp DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_delay_patterns(origin, destination, carrier_name, delay_location):
    conn   = get_connection()
    cursor = conn.cursor()

    # Pattern 1 — same route delays
    cursor.execute("""
        SELECT COUNT(*) as count, AVG(total_delay_hours) as avg_hours
        FROM shipments
        WHERE origin = ? AND destination = ? AND is_delayed = 1
    """, (origin, destination))
    route_pattern = dict(cursor.fetchone())

    # Pattern 2 — same location bottleneck across all shipments
    cursor.execute("""
        SELECT location, COUNT(*) as count, AVG(delay_hours) as avg_hours
        FROM route_logs
        WHERE delay_hours > 0 AND location != ''
        GROUP BY location
        ORDER BY count DESC
        LIMIT 5
    """)
    location_patterns = [dict(r) for r in cursor.fetchall()]

    # Pattern 3 — same carrier delay history
    cursor.execute("""
        SELECT COUNT(*) as count, AVG(total_delay_hours) as avg_hours
        FROM shipments
        WHERE carrier_name = ? AND is_delayed = 1
    """, (carrier_name,))
    carrier_pattern = dict(cursor.fetchone())

    # Pattern 4 — most common delay reasons
    cursor.execute("""
        SELECT delay_reason, COUNT(*) as count
        FROM route_logs
        WHERE delay_reason != '' AND delay_reason IS NOT NULL
        GROUP BY delay_reason
        ORDER BY count DESC
        LIMIT 5
    """)
    reason_patterns = [dict(r) for r in cursor.fetchall()]

    # Pattern 5 — total system wide stats
    cursor.execute("""
        SELECT COUNT(*) as total,
               SUM(CASE WHEN is_delayed=1 THEN 1 ELSE 0 END) as delayed_count,
               AVG(CASE WHEN is_delayed=1 THEN total_delay_hours END) as avg_delay
        FROM shipments
    """)
    overall = dict(cursor.fetchone())

    conn.close()
    return {
        "route_pattern"    : route_pattern,
        "location_patterns": location_patterns,
        "carrier_pattern"  : carrier_pattern,
        "reason_patterns"  : reason_patterns,
        "overall"          : overall,
    }

def insert_shipment_from_csv(row):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT OR REPLACE INTO shipments (
            shipment_id, tracking_number, origin, destination,
            carrier_name, carrier_type, service_level,
            shipped_at, original_expected_delivery, current_expected_delivery,
            is_delayed, total_delay_hours, delay_reason, delay_location,
            current_location, current_status, current_timestamp
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            row["shipment_id"],
            row["tracking_number"],
            row["origin"],
            row["destination"],
            row["carrier_name"],
            row["carrier_type"],
            row["service_level"],
            row["shipped_at"],
            row["original_expected_delivery"],
            row["current_expected_delivery"],
            int(row["is_delayed"]),
            row["total_delay_hours"],
            row["delay_reason"],
            row["delay_location"],
            row["current_location"],
            row["current_status"],
            row["current_timestamp"]
        ))

        cursor.execute("""
        INSERT INTO route_logs (
            shipment_id, location, status, timestamp,
            carrier, delay_hours, delay_reason
        ) VALUES (?,?,?,?,?,?,?)
        """, (
            row["shipment_id"],
            row["log_location"],
            row["log_status"],
            row["log_timestamp"],
            row["carrier_name"],
            row.get("log_delay_hours", 0),
            row.get("log_delay_reason", "")
        ))

        conn.commit()
    except Exception as e:
        print(f"Error inserting row: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    create_tables()