import sqlite3
import random
from datetime import datetime, timedelta
from db import get_connection, create_tables

# ─────────────────────────────────────────
# MASTER DATA
# ─────────────────────────────────────────
CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow",
    "Nagpur", "Indore", "Bhopal", "Patna", "Raipur",
    "Surat", "Vadodara", "Nashik", "Coimbatore", "Visakhapatnam",
    "Chandigarh", "Noida", "Guwahati", "Ranchi", "Mysore"
]

HUB_CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Nagpur", "Lucknow"
]

CARRIERS = [
    "Delhivery", "BlueDart", "DTDC", "Ecom Express",
    "XpressBees", "Amazon Logistics", "FedEx India",
    "DHL Express", "India Post", "Shadowfax"
]

CARRIER_TYPES = ["Ground", "Air"]

SERVICE_LEVELS = ["Standard", "Express"]

DELAY_REASONS = [
    "Operational backlog",
    "Bad weather conditions",
    "Vehicle breakdown",
    "Sorting facility overload",
    "Hub capacity exceeded",
    "Flight delay",
    "Strike or labor shortage",
    "Customs clearance delay",
    "Technical system issue",
    "Incorrect address details",
    "Package damage handling delay",
    "Last-mile delivery issue",
    "Route diversion due to road closure",
    "Heavy rainfall disrupting transport",
    "Security inspection",
    "Documentation verification delay",
    "Recipient unavailable",
    "Air traffic congestion",
    "Severe weather conditions",
    "Unexpected rerouting",
    "Traffic congestion",
]

STATUSES_NORMAL = [
    "Picked Up",
    "Arrived at Origin Hub",
    "Departed Origin Hub",
    "In Transit",
    "Arrived at Intermediate Hub",
    "Departed Intermediate Hub",
    "Out for Delivery",
    "Delivered"
]

FINAL_STATUSES_ACTIVE = ["In Transit", "Out for Delivery"]
FINAL_STATUSES_DONE   = ["Delivered"]


# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────
def random_tracking_number():
    return "TRK" + str(random.randint(100000000, 999999999))


def random_date(start_days_ago=10, end_days_ago=1):
    base = datetime(2026, 4, 20)
    offset = random.randint(end_days_ago, start_days_ago)
    return base + timedelta(days=offset)


def add_hours(dt, hours):
    return dt + timedelta(hours=hours)


def fmt(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt_date(dt):
    return dt.strftime("%Y-%m-%d")


def get_intermediate_hubs(origin, destination, num_hubs=None):
    """Pick 1-3 intermediate hub cities between origin and destination."""
    available = [c for c in HUB_CITIES if c != origin and c != destination]
    if not available:
        return []
    num = num_hubs if num_hubs else random.randint(1, 3)
    num = min(num, len(available))
    return random.sample(available, num)


# ─────────────────────────────────────────
# GENERATE ONE SHIPMENT
# ─────────────────────────────────────────
def generate_shipment(index):
    shipment_id      = f"SHIP{str(index).zfill(4)}"
    tracking_number  = random_tracking_number()
    origin           = random.choice(CITIES)
    destination      = random.choice([c for c in CITIES if c != origin])
    carrier_name     = random.choice(CARRIERS)
    carrier_type     = random.choice(CARRIER_TYPES)
    service_level    = random.choice(SERVICE_LEVELS)

    shipped_dt       = random_date(start_days_ago=10, end_days_ago=2)
    transit_days     = random.randint(2, 6)
    original_eta_dt  = shipped_dt + timedelta(days=transit_days)

    # 45% chance of delay
    is_delayed       = random.random() < 0.45
    total_delay_hrs  = 0
    delay_reason     = ""
    delay_location   = ""
    current_eta_dt   = original_eta_dt

    if is_delayed:
        total_delay_hrs = random.randint(6, 72)
        delay_reason    = random.choice(DELAY_REASONS)
        delay_location  = random.choice(HUB_CITIES)
        current_eta_dt  = original_eta_dt + timedelta(hours=total_delay_hrs)

    # 60% delivered, 40% still in transit
    is_delivered = random.random() < 0.60
    if is_delivered:
        current_status   = "Delivered"
        current_location = destination
        current_ts       = fmt(current_eta_dt - timedelta(hours=random.randint(0, 5)))
    else:
        current_status   = random.choice(FINAL_STATUSES_ACTIVE)
        current_location = random.choice(HUB_CITIES)
        current_ts       = fmt(datetime(2026, 4, 30) + timedelta(hours=random.randint(0, 23)))

    shipment = {
        "shipment_id"                : shipment_id,
        "tracking_number"            : tracking_number,
        "origin"                     : origin,
        "destination"                : destination,
        "carrier_name"               : carrier_name,
        "carrier_type"               : carrier_type,
        "service_level"              : service_level,
        "shipped_at"                 : fmt(shipped_dt),
        "original_expected_delivery" : fmt_date(original_eta_dt),
        "current_expected_delivery"  : fmt_date(current_eta_dt),
        "is_delayed"                 : 1 if is_delayed else 0,
        "total_delay_hours"          : total_delay_hrs,
        "delay_reason"               : delay_reason,
        "delay_location"             : delay_location,
        "current_location"           : current_location,
        "current_status"             : current_status,
        "current_timestamp"          : current_ts,
    }

    return shipment


# ─────────────────────────────────────────
# GENERATE ROUTE LOGS FOR ONE SHIPMENT
# ─────────────────────────────────────────
def generate_route_logs(shipment):
    logs        = []
    sid         = shipment["shipment_id"]
    carrier     = shipment["carrier_name"]
    origin      = shipment["origin"]
    destination = shipment["destination"]
    is_delayed  = shipment["is_delayed"]
    delay_loc   = shipment["delay_location"]
    delay_hrs   = shipment["total_delay_hours"]
    delay_reason= shipment["delay_reason"]
    is_delivered= shipment["current_status"] == "Delivered"

    # Build route: origin → 1-3 hubs → destination
    num_hubs = random.randint(1, 3)
    hubs     = get_intermediate_hubs(origin, destination, num_hubs)
    route    = [origin] + hubs + [destination]

    # Start time = shipped_at
    current_time = datetime.strptime(
        shipment["shipped_at"], "%Y-%m-%dT%H:%M:%SZ"
    )

    delay_applied = False

    for i, location in enumerate(route):
        is_last = (i == len(route) - 1)

        # Pick status based on position
        if i == 0:
            status = "Picked Up"
        elif is_last and is_delivered:
            status = "Delivered"
        elif is_last:
            status = "Out for Delivery"
        elif i == 1:
            status = random.choice(["Arrived at Origin Hub", "In Transit"])
        else:
            status = random.choice([
                "Arrived at Intermediate Hub",
                "In Transit",
                "Departed Intermediate Hub"
            ])

        # Apply delay at delay location
        log_delay_hrs    = 0
        log_delay_reason = ""

        if (is_delayed and not delay_applied and
                (location == delay_loc or (delay_loc == "" and i == 1))):
            log_delay_hrs    = delay_hrs
            log_delay_reason = delay_reason
            status           = "Delayed"
            delay_applied    = True

        logs.append((
            sid,
            location,
            status,
            fmt(current_time),
            carrier,
            log_delay_hrs,
            log_delay_reason
        ))

        # Advance time
        advance_hrs   = random.randint(4, 18)
        if log_delay_hrs > 0:
            advance_hrs += log_delay_hrs
        current_time  = add_hours(current_time, advance_hrs)

    return logs


# ─────────────────────────────────────────
# MAIN INSERT FUNCTION
# ─────────────────────────────────────────
def generate_and_insert(num_shipments=100):
    conn   = get_connection()
    cursor = conn.cursor()

    shipments  = []
    all_logs   = []

    print(f"Generating {num_shipments} shipments...")

    for i in range(1, num_shipments + 1):
        shipment = generate_shipment(i)
        logs     = generate_route_logs(shipment)
        shipments.append(shipment)
        all_logs.extend(logs)

    # ── Insert shipments ──
    cursor.executemany("""
    INSERT OR REPLACE INTO shipments (
        shipment_id, tracking_number, origin, destination,
        carrier_name, carrier_type, service_level,
        shipped_at, original_expected_delivery, current_expected_delivery,
        is_delayed, total_delay_hours, delay_reason, delay_location,
        current_location, current_status, current_timestamp
    ) VALUES (
        :shipment_id, :tracking_number, :origin, :destination,
        :carrier_name, :carrier_type, :service_level,
        :shipped_at, :original_expected_delivery, :current_expected_delivery,
        :is_delayed, :total_delay_hours, :delay_reason, :delay_location,
        :current_location, :current_status, :current_timestamp
    )
    """, shipments)

    # ── Insert route logs ──
    cursor.executemany("""
    INSERT INTO route_logs (
        shipment_id, location, status, timestamp,
        carrier, delay_hours, delay_reason
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, all_logs)

    conn.commit()
    conn.close()

    # ── Summary ──
    delayed   = sum(1 for s in shipments if s["is_delayed"])
    delivered = sum(1 for s in shipments if s["current_status"] == "Delivered")

    print(f"\n✅ Data generated successfully!")
    print(f"   Total shipments : {len(shipments)}")
    print(f"   Total route logs: {len(all_logs)}")
    print(f"   Delayed         : {delayed} ({round(delayed/len(shipments)*100)}%)")
    print(f"   Delivered       : {delivered} ({round(delivered/len(shipments)*100)}%)")
    print(f"   In Transit      : {len(shipments)-delivered}")
    print(f"\n   Carriers used   : {len(set(s['carrier_name'] for s in shipments))}")
    print(f"   Cities covered  : {len(set(s['origin'] for s in shipments) | set(s['destination'] for s in shipments))}")
    print(f"\n   Sample tracking IDs:")
    for s in shipments[:5]:
        print(f"   → {s['tracking_number']} | {s['origin']} → {s['destination']} | {s['current_status']}")


# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────
if __name__ == "__main__":
    create_tables()
    generate_and_insert(100)