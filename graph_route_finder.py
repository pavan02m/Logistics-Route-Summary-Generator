import networkx as nx
from graph_builder import build_hub_graph, get_edge_info


def find_best_routes(origin_city, destination_city, top_n=3):
    """
    Uses Dijkstra's algorithm to find the lowest-risk routes
    between origin and destination cities.
    """
    G, edge_stats = build_hub_graph()

    if len(G.nodes()) == 0:
        return [], G

    # Normalize city names for matching
    origin_city = origin_city.split(",")[0].strip()
    dest_city   = destination_city.split(",")[0].strip()

    # Find matching nodes (fuzzy)
    origin_nodes = [n for n in G.nodes() if origin_city.lower() in n.lower() or n.lower() in origin_city.lower()]
    dest_nodes   = [n for n in G.nodes() if dest_city.lower()   in n.lower() or n.lower() in dest_city.lower()]

    if not origin_nodes or not dest_nodes:
        return [], G

    origin_node = origin_nodes[0]
    dest_node   = dest_nodes[0]

    routes = []
    seen_paths = set()

    # ── Method 1: Dijkstra shortest path ──
    try:
        path   = nx.dijkstra_path(G, origin_node, dest_node, weight="weight")
        length = nx.dijkstra_path_length(G, origin_node, dest_node, weight="weight")
        key    = "->".join(path)
        seen_paths.add(key)
        routes.append(_build_route_info(G, path, length, "Dijkstra (Lowest Risk)"))
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        pass

    # ── Method 2: Alternative routes via intermediate hubs ──
    # Safe approach — try removing one edge at a time from best path
    if routes and len(routes) < top_n:
        best_path = routes[0]["path"]
        for i in range(len(best_path) - 1):
            if len(routes) >= top_n:
                break
            try:
                # Temporarily increase weight of one edge to find alternate
                frm = best_path[i]
                to  = best_path[i+1]
                original_weight = G[frm][to]["weight"]
                G[frm][to]["weight"] = 9999  # block this edge

                alt_path = nx.dijkstra_path(G, origin_node, dest_node, weight="weight")
                alt_len  = nx.dijkstra_path_length(G, origin_node, dest_node, weight="weight")
                key      = "->".join(alt_path)

                if key not in seen_paths and alt_len < 9999:
                    seen_paths.add(key)
                    routes.append(_build_route_info(
                        G, alt_path, alt_len,
                        f"Alternative {len(routes)}"
                    ))

                G[frm][to]["weight"] = original_weight  # restore
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                G[frm][to]["weight"] = original_weight
                continue

    # Sort by total risk score
    routes.sort(key=lambda r: r["total_score"])
    return routes, G


def _build_route_info(G, path, total_score, label):
    """Build detailed route info for a given path."""
    segments = []
    total_avg_delay = 0

    for i in range(len(path) - 1):
        frm  = path[i]
        to   = path[i+1]
        edge = get_edge_info(G, frm, to)

        if edge:
            seg = {
                "from"          : frm,
                "to"            : to,
                "weight"        : edge["weight"],
                "traversals"    : edge["traversals"],
                "delays"        : edge["delays"],
                "avg_delay_hrs" : edge["avg_delay_hrs"],
                "delay_rate"    : edge["delay_rate"],
                "carrier"       : edge["carrier"],
            }
            total_avg_delay += edge["avg_delay_hrs"]
            segments.append(seg)

    risk_label, risk_color = _risk_label(total_score)

    return {
        "label"           : label,
        "path"            : path,
        "path_str"        : " → ".join(path),
        "segments"        : segments,
        "total_score"     : round(total_score, 2),
        "total_avg_delay" : round(total_avg_delay, 1),
        "hops"            : len(path) - 1,
        "risk_label"      : risk_label,
        "risk_color"      : risk_color,
    }


def _risk_label(score):
    if score <= 10:  return "Low Risk",    "#16a34a"
    if score <= 25:  return "Medium Risk", "#d97706"
    return "High Risk", "#dc2626"


def get_graph_summary(G):
    """Returns summary stats about the hub graph."""
    if len(G.nodes()) == 0:
        return {}

    edges      = list(G.edges(data=True))
    all_weights = [d["weight"] for _, _, d in edges]
    risky_edges = [(u, v, d) for u, v, d in edges if d["weight"] > 25]

    return {
        "total_hubs"    : G.number_of_nodes(),
        "total_edges"   : G.number_of_edges(),
        "avg_risk_score": round(sum(all_weights) / len(all_weights), 2) if all_weights else 0,
        "risky_segments": [(u, v, round(d["weight"], 1)) for u, v, d in risky_edges],
        "all_hubs"      : sorted(G.nodes()),
    }
