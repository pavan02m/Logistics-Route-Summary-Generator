from db import get_connection


def get_route_risk_data():
    conn   = get_connection()
    cursor = conn.cursor()

    # All hub delay stats from route_logs
    cursor.execute("""
        SELECT location,
               COUNT(*) as total_visits,
               SUM(CASE WHEN delay_hours > 0 THEN 1 ELSE 0 END) as delay_count,
               AVG(CASE WHEN delay_hours > 0 THEN delay_hours END) as avg_delay_hrs
        FROM route_logs
        WHERE location != ''
        GROUP BY location
    """)
    hub_stats = {row["location"]: dict(row) for row in cursor.fetchall()}

    # Carrier delay stats
    cursor.execute("""
        SELECT carrier_name,
               COUNT(*) as total,
               SUM(CASE WHEN is_delayed=1 THEN 1 ELSE 0 END) as delayed,
               AVG(CASE WHEN is_delayed=1 THEN total_delay_hours END) as avg_hrs
        FROM shipments
        GROUP BY carrier_name
    """)
    carrier_stats = {row["carrier_name"]: dict(row) for row in cursor.fetchall()}

    # All known routes (origin → destination pairs)
    cursor.execute("""
        SELECT DISTINCT origin, destination FROM shipments
    """)
    known_routes = [dict(r) for r in cursor.fetchall()]

    # All unique hub sequences from route_logs joined with shipments
    cursor.execute("""
        SELECT s.shipment_id, s.origin, s.destination, s.carrier_name,
               s.is_delayed, s.total_delay_hours,
               GROUP_CONCAT(r.location, '|') as hub_sequence
        FROM shipments s
        JOIN route_logs r ON s.shipment_id = r.shipment_id
        GROUP BY s.shipment_id
        ORDER BY r.timestamp
    """)
    route_sequences = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return hub_stats, carrier_stats, known_routes, route_sequences


def score_hub(hub, hub_stats):
    if hub not in hub_stats:
        return 0.0
    h = hub_stats[hub]
    visits       = h["total_visits"] or 1
    delay_count  = h["delay_count"]  or 0
    avg_hrs      = h["avg_delay_hrs"] or 0
    delay_rate   = delay_count / visits
    # Score: higher = riskier
    return round((delay_rate * 50) + (avg_hrs * 0.5), 2)


def score_carrier(carrier, carrier_stats):
    if carrier not in carrier_stats:
        return 0.0
    c = carrier_stats[carrier]
    total   = c["total"]   or 1
    delayed = c["delayed"] or 0
    avg_hrs = c["avg_hrs"] or 0
    delay_rate = delayed / total
    return round((delay_rate * 30) + (avg_hrs * 0.3), 2)


def predict_best_route(shipment, logs):
    hub_stats, carrier_stats, known_routes, route_sequences = get_route_risk_data()

    origin      = shipment["origin"]
    destination = shipment["destination"]
    carrier     = shipment["carrier_name"]

    # ── Current route from logs ──
    current_hubs = [log["location"] for log in logs]
    current_hubs_dedup = list(dict.fromkeys(current_hubs))

    # Score current route
    current_hub_scores = {hub: score_hub(hub, hub_stats) for hub in current_hubs_dedup}
    current_total      = sum(current_hub_scores.values())
    carrier_score      = score_carrier(carrier, carrier_stats)
    current_score      = round(current_total + carrier_score, 2)

    # ── Find alternative routes from historical data ──
    alternatives = []
    seen_sequences = set()

    for seq in route_sequences:
        if not seq["hub_sequence"]:
            continue
        hubs = list(dict.fromkeys(seq["hub_sequence"].split("|")))
        key  = "->".join(hubs)

        if key in seen_sequences:
            continue
        if key == "->".join(current_hubs_dedup):
            continue

        seen_sequences.add(key)

        # Only consider routes with same origin/destination city (fuzzy match)
        origin_city = origin.split(",")[0].strip()
        dest_city   = destination.split(",")[0].strip()

        if hubs and (origin_city in hubs[0] or hubs[0] in origin_city):
            if hubs and (dest_city in hubs[-1] or hubs[-1] in dest_city):
                hub_scores  = {h: score_hub(h, hub_stats) for h in hubs}
                total_score = sum(hub_scores.values())
                c_score     = score_carrier(seq["carrier_name"], carrier_stats)
                alt_score   = round(total_score + c_score, 2)

                alternatives.append({
                    "hubs"         : hubs,
                    "carrier"      : seq["carrier_name"],
                    "score"        : alt_score,
                    "hub_scores"   : hub_scores,
                    "carrier_score": c_score,
                    "historical_delay": seq["is_delayed"],
                })

    # Sort alternatives by score ascending (lower = better)
    alternatives.sort(key=lambda x: x["score"])

    # Risk label
    def risk_label(score):
        if score <= 10:  return "Low Risk",    "#16a34a"
        if score <= 25:  return "Medium Risk", "#d97706"
        return "High Risk", "#dc2626"

    current_risk, current_color = risk_label(current_score)

    return {
        "current_route": {
            "hubs"          : current_hubs_dedup,
            "carrier"       : carrier,
            "score"         : current_score,
            "hub_scores"    : current_hub_scores,
            "carrier_score" : carrier_score,
            "risk_label"    : current_risk,
            "risk_color"    : current_color,
        },
        "alternatives"  : alternatives[:3],  # top 3
        "hub_stats"     : hub_stats,
        "carrier_stats" : carrier_stats,
        "risk_label_fn" : risk_label,
    }
