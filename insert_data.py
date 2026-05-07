import sqlite3
from db import get_connection, create_tables

def insert_all_data():
    conn = get_connection()
    cursor = conn.cursor()

    # ─────────────────────────────────────────
    # SHIPMENTS DATA
    # ─────────────────────────────────────────
    shipments = [
        {
            "shipment_id": "SHIP0001",
            "tracking_number": "TRK123456789",
            "origin": "Mumbai, India",
            "destination": "Jaipur, India",
            "carrier_name": "Delhivery",
            "carrier_type": "Ground",
            "service_level": "Express",
            "shipped_at": "2026-04-25T08:00:00Z",
            "original_expected_delivery": "2026-05-02",
            "current_expected_delivery": "2026-05-03",
            "is_delayed": 1,
            "total_delay_hours": 24,
            "delay_reason": "Operational backlog at Delhi hub",
            "delay_location": "Delhi",
            "current_location": "Jaipur Hub",
            "current_status": "In Transit",
            "current_timestamp": "2026-04-29T10:30:00Z"
        },
        {
            "shipment_id": "SHIP0002",
            "tracking_number": "TRK987654321",
            "origin": "Bangalore, India",
            "destination": "Kolkata, India",
            "carrier_name": "BlueDart",
            "carrier_type": "Air",
            "service_level": "Standard",
            "shipped_at": "2026-04-26T07:00:00Z",
            "original_expected_delivery": "2026-05-01",
            "current_expected_delivery": "2026-05-04",
            "is_delayed": 1,
            "total_delay_hours": 36,
            "delay_reason": "Bad weather conditions at Hyderabad hub",
            "delay_location": "Hyderabad",
            "current_location": "Bhubaneswar Hub",
            "current_status": "In Transit",
            "current_timestamp": "2026-04-30T11:00:00Z"
        },
        {
            "shipment_id": "SHIP0003",
            "tracking_number": "TRK112233445",
            "origin": "Chennai, India",
            "destination": "Pune, India",
            "carrier_name": "DTDC",
            "carrier_type": "Ground",
            "service_level": "Standard",
            "shipped_at": "2026-04-26T09:00:00Z",
            "original_expected_delivery": "2026-04-29",
            "current_expected_delivery": "2026-04-29",
            "is_delayed": 0,
            "total_delay_hours": 0,
            "delay_reason": "",
            "delay_location": "",
            "current_location": "Pune",
            "current_status": "Delivered",
            "current_timestamp": "2026-04-29T14:00:00Z"
        },
        {
            "shipment_id": "SHIP0004",
            "tracking_number": "TRK556677889",
            "origin": "Delhi, India",
            "destination": "Mumbai, India",
            "carrier_name": "Ecom Express",
            "carrier_type": "Ground",
            "service_level": "Express",
            "shipped_at": "2026-04-28T10:00:00Z",
            "original_expected_delivery": "2026-05-01",
            "current_expected_delivery": "2026-05-05",
            "is_delayed": 1,
            "total_delay_hours": 96,
            "delay_reason": "Package held for customs verification",
            "delay_location": "Delhi Customs",
            "current_location": "Delhi Customs",
            "current_status": "On Hold",
            "current_timestamp": "2026-04-29T15:00:00Z"
        },
        {
            "shipment_id": "SHIP0005",
            "tracking_number": "TRK998877665",
            "origin": "Ahmedabad, India",
            "destination": "Chennai, India",
            "carrier_name": "Delhivery",
            "carrier_type": "Ground",
            "service_level": "Standard",
            "shipped_at": "2026-04-24T07:00:00Z",
            "original_expected_delivery": "2026-05-01",
            "current_expected_delivery": "2026-05-06",
            "is_delayed": 1,
            "total_delay_hours": 30,
            "delay_reason": "Multiple delays due to operational issues",
            "delay_location": "Mumbai",
            "current_location": "Hyderabad Hub",
            "current_status": "In Transit",
            "current_timestamp": "2026-04-30T08:00:00Z"
        }
    ]

    # ─────────────────────────────────────────
    # ROUTE LOGS DATA
    # ─────────────────────────────────────────
    route_logs = [
        # SHIP0001 - 4 logs
        ("SHIP0001", "Mumbai",  "Dispatched",       "2026-04-25T08:00:00Z", "Delhivery", 0,  ""),
        ("SHIP0001", "Delhi",   "Arrived",           "2026-04-27T09:00:00Z", "Delhivery", 0,  ""),
        ("SHIP0001", "Delhi",   "Delayed",           "2026-04-28T09:00:00Z", "Delhivery", 24, "Sorting backlog"),
        ("SHIP0001", "Jaipur",  "In Transit",        "2026-04-29T10:30:00Z", "Delhivery", 0,  ""),

        # SHIP0002 - 5 logs
        ("SHIP0002", "Bangalore",    "Picked Up",    "2026-04-26T07:00:00Z", "BlueDart", 0,  ""),
        ("SHIP0002", "Hyderabad",    "Arrived",      "2026-04-27T10:00:00Z", "BlueDart", 0,  ""),
        ("SHIP0002", "Hyderabad",    "Delayed",      "2026-04-28T10:00:00Z", "BlueDart", 36, "Bad weather conditions"),
        ("SHIP0002", "Hyderabad",    "Departed",     "2026-04-29T08:00:00Z", "BlueDart", 0,  ""),
        ("SHIP0002", "Bhubaneswar",  "In Transit",   "2026-04-30T11:00:00Z", "BlueDart", 0,  ""),

        # SHIP0003 - 4 logs
        ("SHIP0003", "Chennai",    "Picked Up",      "2026-04-26T09:00:00Z", "DTDC", 0, ""),
        ("SHIP0003", "Bangalore",  "In Transit",     "2026-04-27T08:00:00Z", "DTDC", 0, ""),
        ("SHIP0003", "Mumbai",     "In Transit",     "2026-04-28T10:00:00Z", "DTDC", 0, ""),
        ("SHIP0003", "Pune",       "Delivered",      "2026-04-29T14:00:00Z", "DTDC", 0, ""),

        # SHIP0004 - 2 logs
        ("SHIP0004", "Delhi",          "Picked Up", "2026-04-28T10:00:00Z", "Ecom Express", 0,  ""),
        ("SHIP0004", "Delhi Customs",  "On Hold",   "2026-04-29T15:00:00Z", "Ecom Express", 96, "Customs verification"),

        # SHIP0005 - 6 logs
        ("SHIP0005", "Ahmedabad",  "Picked Up",    "2026-04-24T07:00:00Z", "Delhivery", 0,  ""),
        ("SHIP0005", "Mumbai",     "In Transit",   "2026-04-25T06:00:00Z", "Delhivery", 0,  ""),
        ("SHIP0005", "Mumbai",     "Delayed",      "2026-04-25T20:00:00Z", "Delhivery", 18, "Sorting facility overload"),
        ("SHIP0005", "Pune",       "In Transit",   "2026-04-27T09:00:00Z", "Delhivery", 0,  ""),
        ("SHIP0005", "Pune",       "Delayed",      "2026-04-28T09:00:00Z", "Delhivery", 12, "Vehicle breakdown"),
        ("SHIP0005", "Hyderabad",  "In Transit",   "2026-04-30T08:00:00Z", "Delhivery", 0,  ""),
    ]

    # ─────────────────────────────────────────
    # INSERT SHIPMENTS
    # ─────────────────────────────────────────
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

    # ─────────────────────────────────────────
    # INSERT ROUTE LOGS
    # ─────────────────────────────────────────
    cursor.executemany("""
    INSERT INTO route_logs (
        shipment_id, location, status, timestamp,
        carrier, delay_hours, delay_reason
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, route_logs)

    conn.commit()
    conn.close()
    print("All shipments and route logs inserted successfully!")
    print(f"Total shipments : {len(shipments)}")
    print(f"Total route logs: {len(route_logs)}")

if __name__ == "__main__":
    create_tables()
    insert_all_data()