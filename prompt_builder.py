def build_summary_prompt(shipment, logs, feedback=None):

    # ─────────────────────────────────────────
    # BUILD ROUTE TIMELINE
    # ─────────────────────────────────────────
    timeline = ""
    for i, log in enumerate(logs, 1):
        line = f"{i}. {log['location']} | {log['status']} | {log['timestamp']}"
        if log['delay_hours'] and int(log['delay_hours']) > 0:
            line += f" | Delayed {log['delay_hours']}hrs"
        if log['delay_reason']:
            line += f" | Reason: {log['delay_reason']}"
        timeline += line + "\n"

    # ─────────────────────────────────────────
    # BUILD FEEDBACK CONTEXT (if any)
    # ─────────────────────────────────────────
    feedback_context = ""
    if feedback:
        feedback_context = "\nPrevious user feedback on summaries for this shipment:\n"
        for fb in feedback:
            feedback_context += f"- Rating: {fb['rating']}/5 | Comment: {fb['comments']}\n"
        feedback_context += "\nPlease improve the summary based on above feedback.\n"

    # ─────────────────────────────────────────
    # DELAY CONTEXT
    # ─────────────────────────────────────────
    delay_context = ""
    if shipment['is_delayed']:
        delay_context = f"""
Delay Information:
- Is Delayed        : Yes
- Total Delay       : {shipment['total_delay_hours']} hours
- Delay Reason      : {shipment['delay_reason']}
- Delay Location    : {shipment['delay_location']}
- Original ETA      : {shipment['original_expected_delivery']}
- Revised ETA       : {shipment['current_expected_delivery']}
"""
    else:
        delay_context = """
Delay Information:
- Is Delayed        : No
- On Time           : Yes
"""

    # ─────────────────────────────────────────
    # FINAL PROMPT
    # ─────────────────────────────────────────
    prompt = f"""
You are an intelligent logistics assistant for a shipment tracking system.
Your job is to generate a clear, concise, and friendly shipment status summary 
for the customer based on the structured tracking data provided below.

Guidelines:
- Write in simple, easy-to-understand English
- Be empathetic if there are delays
- Be positive and reassuring
- Mention current status clearly
- Mention delay reason if applicable
- Always mention expected delivery date
- Keep summary between 4-6 lines
- End with a helpful note

{feedback_context}

Shipment Details:
-----------------
Tracking Number     : {shipment['tracking_number']}
Shipment ID         : {shipment['shipment_id']}
Origin              : {shipment['origin']}
Destination         : {shipment['destination']}
Carrier             : {shipment['carrier_name']} ({shipment['carrier_type']} - {shipment['service_level']})
Current Location    : {shipment['current_location']}
Current Status      : {shipment['current_status']}
Last Updated        : {shipment['current_timestamp']}
{delay_context}
Route Timeline:
---------------
{timeline}

Now generate a customer-friendly shipment summary:
"""
    return prompt


def build_chatbot_prompt(shipment, logs, chat_history, user_message):

    # ─────────────────────────────────────────
    # BUILD ROUTE TIMELINE
    # ─────────────────────────────────────────
    timeline = ""
    for i, log in enumerate(logs, 1):
        line = f"{i}. {log['location']} | {log['status']} | {log['timestamp']}"
        if log['delay_hours'] and int(log['delay_hours']) > 0:
            line += f" | Delayed {log['delay_hours']}hrs"
        if log['delay_reason']:
            line += f" | Reason: {log['delay_reason']}"
        timeline += line + "\n"

    # ─────────────────────────────────────────
    # BUILD CONVERSATION HISTORY
    # ─────────────────────────────────────────
    conversation = ""
    for chat in chat_history:
        role = "Customer" if chat['role'] == "user" else "Assistant"
        conversation += f"{role}: {chat['message']}\n"

    # ─────────────────────────────────────────
    # SYSTEM CONTEXT
    # ─────────────────────────────────────────
    system_context = f"""
You are an intelligent logistics assistant chatbot.
You help customers understand their shipment status.
Answer only questions related to the shipment data provided.
Be friendly, clear, and concise in your responses.
If asked something outside shipment context, politely redirect.

Shipment Data:
--------------
Tracking Number  : {shipment['tracking_number']}
Origin           : {shipment['origin']}
Destination      : {shipment['destination']}
Carrier          : {shipment['carrier_name']}
Current Location : {shipment['current_location']}
Current Status   : {shipment['current_status']}
Is Delayed       : {'Yes' if shipment['is_delayed'] else 'No'}
Delay Reason     : {shipment['delay_reason'] or 'None'}
Expected Delivery: {shipment['current_expected_delivery']}

Route Timeline:
---------------
{timeline}
"""

    # ─────────────────────────────────────────
    # FINAL CHATBOT PROMPT
    # ─────────────────────────────────────────
    prompt = f"""
{system_context}

Conversation so far:
{conversation}
Customer: {user_message}
Assistant:"""

    return prompt


def build_csv_summary_prompt(tracking_number, logs_df, feedback=None):

    # ─────────────────────────────────────────
    # BUILD TIMELINE FROM CSV DATAFRAME
    # ─────────────────────────────────────────
    timeline = ""
    for i, row in logs_df.iterrows():
        line = f"{i+1}. {row['location']} | {row['status']} | {row['timestamp']}"
        if 'delay_hours' in row and row['delay_hours'] > 0:
            line += f" | Delayed {int(row['delay_hours'])}hrs"
        if 'delay_reason' in row and str(row['delay_reason']) not in ['', 'nan']:
            line += f" | Reason: {row['delay_reason']}"
        timeline += line + "\n"

    # ─────────────────────────────────────────
    # FEEDBACK CONTEXT
    # ─────────────────────────────────────────
    feedback_context = ""
    if feedback:
        feedback_context = "\nPrevious user feedback:\n"
        for fb in feedback:
            feedback_context += f"- Rating: {fb['rating']}/5 | Comment: {fb['comments']}\n"
        feedback_context += "\nPlease improve the summary based on above feedback.\n"

    # ─────────────────────────────────────────
    # EXTRACT KEY INFO FROM CSV
    # ─────────────────────────────────────────
    origin      = logs_df.iloc[0]['location'] if 'location' in logs_df.columns else "Unknown"
    destination = logs_df.iloc[-1]['location'] if 'location' in logs_df.columns else "Unknown"
    current     = logs_df.iloc[-1]['status'] if 'status' in logs_df.columns else "Unknown"
    carrier     = logs_df.iloc[0]['carrier_name'] if 'carrier_name' in logs_df.columns else "Unknown"

    prompt = f"""
You are an intelligent logistics assistant.
Generate a clear, friendly shipment summary from the tracking logs below.

Guidelines:
- Write in simple English
- Be empathetic if delays exist
- Mention current status clearly
- Mention delay reasons if any
- Keep summary between 4-6 lines
- End with a helpful note

{feedback_context}

Tracking Number : {tracking_number}
Carrier         : {carrier}
Origin          : {origin}
Destination     : {destination}
Current Status  : {current}

Route Timeline:
---------------
{timeline}

Now generate a customer-friendly shipment summary:
"""
    return prompt

def build_delay_analysis_prompt(shipment, patterns):

    # ── Route pattern ──
    rp = patterns["route_pattern"]
    route_line = (
        f"This route ({shipment['origin'].split(',')[0]} → {shipment['destination'].split(',')[0]}) "
        f"has had {int(rp['count'] or 0)} delayed shipment(s) "
        f"with an average delay of {round(rp['avg_hours'] or 0, 1)} hours."
    )

    # ── Carrier pattern ──
    cp = patterns["carrier_pattern"]
    carrier_line = (
        f"Carrier {shipment['carrier_name']} has caused delays in "
        f"{int(cp['count'] or 0)} shipment(s) "
        f"with an average of {round(cp['avg_hours'] or 0, 1)} hours delay."
    )

    # ── Location bottlenecks ──
    loc_lines = ""
    for loc in patterns["location_patterns"]:
        loc_lines += f"  - {loc['location']}: {int(loc['count'])} delay(s), avg {round(loc['avg_hours'] or 0, 1)}hrs\n"

    # ── Reason patterns ──
    reason_lines = ""
    for r in patterns["reason_patterns"]:
        reason_lines += f"  - {r['delay_reason']}: occurred {int(r['count'])} time(s)\n"

    # ── Overall stats ──
    ov = patterns["overall"]
    total       = int(ov["total"] or 0)
    delayed     = int(ov["delayed_count"] or 0)
    avg_delay   = round(ov["avg_delay"] or 0, 1)
    delay_pct   = round((delayed / total * 100) if total > 0 else 0, 1)

    prompt = f"""
You are a logistics operations analyst AI.
Analyze the delay patterns below for shipment {shipment['tracking_number']} and provide:

1. A clear summary of the delay patterns found (2-3 lines)
2. The most likely root causes based on the data
3. Exactly 4 specific, actionable alternative suggestions to reduce delays
   - Each suggestion should be practical and directly address the patterns
   - Format each as: "💡 Suggestion: [title] — [explanation]"
4. One predicted risk if no action is taken

Be specific, data-driven, and practical. Avoid generic advice.

Current Shipment:
- Route       : {shipment['origin'].split(',')[0]} → {shipment['destination'].split(',')[0]}
- Carrier     : {shipment['carrier_name']} ({shipment['service_level']})
- Delay       : {shipment['total_delay_hours']}hrs — {shipment['delay_reason']}
- Delay At    : {shipment['delay_location']}

Pattern Data:
-------------
Route History  : {route_line}
Carrier History: {carrier_line}

Top Delay Locations (system-wide):
{loc_lines}
Top Delay Reasons (system-wide):
{reason_lines}
Overall System Stats:
- Total shipments : {total}
- Delayed          : {delayed} ({delay_pct}%)
- Avg delay        : {avg_delay} hours

Now provide your analysis and suggestions:
"""
    return prompt


def build_route_recommendation_prompt(shipment, prediction):
    current = prediction["current_route"]
    alts    = prediction["alternatives"]

    current_path = " -> ".join(current["hubs"])

    alt_lines = ""
    for i, alt in enumerate(alts, 1):
        path = " -> ".join(alt["hubs"])
        alt_lines += f"  Option {i}: {path} via {alt['carrier']} | Risk Score: {alt['score']} ({alt['carrier']})\n"

    if not alt_lines:
        alt_lines = "  No alternative routes found in historical data.\n"

    hub_risk_lines = ""
    for hub, score in current["hub_scores"].items():
        label = "Low" if score <= 10 else "Medium" if score <= 25 else "High"
        hub_risk_lines += f"  - {hub}: risk score {score} ({label})\n"

    prompt = f"""
You are a logistics route optimization expert AI.
Based on historical shipment data and risk scores, recommend the best route.

Risk Score Formula:
- Hub delay frequency (50%) + avg delay hours (30%) + carrier delay rate (20%)
- Lower score = better route

Current Shipment:
- Tracking    : {shipment['tracking_number']}
- Route       : {shipment['origin'].split(',')[0]} to {shipment['destination'].split(',')[0]}
- Carrier     : {shipment['carrier_name']} ({shipment['service_level']})
- Is Delayed  : {'Yes +' + str(shipment['total_delay_hours']) + 'h' if shipment['is_delayed'] else 'No'}

Current Route Analysis:
- Path        : {current_path}
- Total Score : {current['score']} ({current['risk_label']})
- Carrier Risk: {current['carrier_score']}

Hub Risk Breakdown:
{hub_risk_lines}

Alternative Routes from Historical Data:
{alt_lines}

Please provide:
1. One clear recommendation (current route or best alternative) — explain WHY in 2 lines
2. The riskiest hub on the current route and what to avoid
3. One specific carrier suggestion if applicable
4. Predicted delay reduction if the recommended route is taken (estimate in hours)

Be specific, data-driven, and concise. Format clearly.
"""
    return prompt


def build_graph_route_prompt(shipment, routes, graph_summary):
    origin    = shipment["origin"].split(",")[0].strip()
    dest      = shipment["destination"].split(",")[0].strip()

    route_lines = ""
    for i, r in enumerate(routes, 1):
        seg_details = ""
        for seg in r["segments"]:
            seg_details += (
                f"      {seg['from']} → {seg['to']}: "
                f"risk={seg['weight']}, delay_rate={seg['delay_rate']}%, "
                f"avg_delay={seg['avg_delay_hrs']}h, carrier={seg['carrier']}\n"
            )
        route_lines += f"""
  Route {i} [{r['label']}]:
    Path        : {r['path_str']}
    Total Score : {r['total_score']} ({r['risk_label']})
    Hops        : {r['hops']}
    Avg Delay   : {r['total_avg_delay']}h
    Segments:
{seg_details}"""

    risky = ""
    for u, v, w in graph_summary.get("risky_segments", []):
        risky += f"  - {u} → {v} (score: {w})\n"
    if not risky:
        risky = "  None detected\n"

    prompt = f"""
You are a logistics route optimization AI using graph-based analysis.

Dijkstra's algorithm was run on a hub risk graph where:
- Nodes = city hubs
- Edge weights = risk scores (delay_rate * 50 + avg_delay_hrs * 0.5)
- Lower weight = safer segment

Shipment: {shipment['tracking_number']}
From    : {origin}
To      : {dest}
Carrier : {shipment['carrier_name']}
Delayed : {'Yes +' + str(shipment['total_delay_hours']) + 'h' if shipment['is_delayed'] else 'No'}

Graph Stats:
- Total hubs analysed : {graph_summary.get('total_hubs', 0)}
- Total segments      : {graph_summary.get('total_edges', 0)}
- Avg network risk    : {graph_summary.get('avg_risk_score', 0)}

High Risk Segments in Network:
{risky}

Discovered Routes:
{route_lines}

Based on this graph analysis, provide:
1. Best recommended route with clear reason (2 lines)
2. Which specific hub or segment to avoid and why
3. Estimated delay reduction vs current route (in hours)
4. One operational insight for the logistics team

Be specific, data-driven, and concise.
"""
    return prompt
