import networkx as nx
from db import get_connection


def build_hub_graph():
    """
    Builds a directed weighted graph from historical shipment data.
    Nodes  = hub cities
    Edges  = routes between consecutive hubs
    Weight = risk score based on delay history on that segment
    """
    conn   = get_connection()
    cursor = conn.cursor()

    # Get all shipments with their ordered route logs
    cursor.execute("""
        SELECT
            r.shipment_id,
            r.location,
            r.delay_hours,
            r.delay_reason,
            r.timestamp,
            s.carrier_name,
            s.origin,
            s.destination
        FROM route_logs r
        JOIN shipments s ON r.shipment_id = s.shipment_id
        ORDER BY r.shipment_id, r.timestamp
    """)
    rows = cursor.fetchall()
    conn.close()

    # Group logs by shipment_id → ordered list of hubs
    shipment_logs = {}
    for row in rows:
        sid = row["shipment_id"]
        if sid not in shipment_logs:
            shipment_logs[sid] = []
        shipment_logs[sid].append(dict(row))

    # ── Build edge stats ──
    # edge_stats[from_hub][to_hub] = {traversals, delays, total_delay_hrs}
    edge_stats = {}

    for sid, logs in shipment_logs.items():
        for i in range(len(logs) - 1):
            from_hub = logs[i]["location"].strip()
            to_hub   = logs[i+1]["location"].strip()

            if from_hub == to_hub:
                continue

            if from_hub not in edge_stats:
                edge_stats[from_hub] = {}
            if to_hub not in edge_stats[from_hub]:
                edge_stats[from_hub][to_hub] = {
                    "traversals"      : 0,
                    "delays"          : 0,
                    "total_delay_hrs" : 0,
                    "carriers"        : []
                }

            e = edge_stats[from_hub][to_hub]
            e["traversals"]       += 1
            e["carriers"].append(logs[i]["carrier_name"])

            delay_hrs = logs[i+1]["delay_hours"] or 0
            if delay_hrs > 0:
                e["delays"]          += 1
                e["total_delay_hrs"] += delay_hrs

    # ── Build NetworkX graph ──
    G = nx.DiGraph()

    for from_hub, targets in edge_stats.items():
        for to_hub, stats in targets.items():
            traversals = stats["traversals"] or 1
            delay_rate = stats["delays"] / traversals
            avg_delay  = (stats["total_delay_hrs"] / stats["delays"]) if stats["delays"] > 0 else 0

            # Risk weight — lower = safer
            weight = round((delay_rate * 50) + (avg_delay * 0.5), 2)
            weight = max(weight, 1.0)  # minimum weight 1 so path always exists

            # Most common carrier on this segment
            carriers      = stats["carriers"]
            top_carrier   = max(set(carriers), key=carriers.count) if carriers else "Unknown"

            G.add_edge(
                from_hub, to_hub,
                weight        = weight,
                traversals    = traversals,
                delays        = stats["delays"],
                avg_delay_hrs = round(avg_delay, 1),
                delay_rate    = round(delay_rate * 100, 1),
                carrier       = top_carrier
            )

    return G, edge_stats


def get_all_hubs(G):
    return list(G.nodes())


def get_edge_info(G, from_hub, to_hub):
    if G.has_edge(from_hub, to_hub):
        return G[from_hub][to_hub]
    return None
