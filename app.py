import streamlit as st
import pandas as pd
from db import (
    get_shipment_by_tracking, get_route_logs,
    save_feedback, get_previous_feedback,
    save_chat_message, get_chat_history,
    get_active_shipments, get_delay_patterns
)
from prompt_builder import (
    build_summary_prompt, build_csv_summary_prompt,
    build_delay_analysis_prompt, build_route_recommendation_prompt,
    build_graph_route_prompt
)
from ai_service import (
    generate_summary, generate_exception_alert, generate_chat_response
)
from pdf_utils import generate_shipment_pdf
from route_predictor import predict_best_route
from graph_route_finder import find_best_routes, get_graph_summary
from graph_builder import build_hub_graph

# ─────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────
st.set_page_config(page_title="Logistics Route Summary Generator", page_icon="🚚", layout="wide")

# ─────────────────────────────────────────
# CSS
# ─────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 4rem 2.5rem !important; max-width: 1200px !important; }
section[data-testid="stSidebar"] { display: none !important; }
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 0 !important; background: transparent !important;
    border-bottom: 2px solid #e5e7eb !important; padding: 0 !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important; border: none !important;
    border-bottom: 2px solid transparent !important; margin-bottom: -2px !important;
    color: #6b7280 !important; font-size: 14px !important; font-weight: 500 !important;
    padding: 10px 24px !important; border-radius: 0 !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #2563eb !important; border-bottom: 2px solid #2563eb !important;
}
[data-testid="stTextInput"] input {
    border: 1.5px solid #e5e7eb !important; border-radius: 8px !important;
    font-size: 14px !important; padding: 10px 14px !important;
    background: #fff !important; color: #111 !important;
}
[data-testid="stTextInput"] input:focus { border-color: #2563eb !important; box-shadow: 0 0 0 3px #2563eb15 !important; }
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label { font-size: 13px !important; font-weight: 500 !important; color: #374151 !important; }
[data-testid="stTextArea"] textarea {
    border: 1.5px solid #e5e7eb !important; border-radius: 8px !important;
    font-size: 13px !important; background: #fff !important; color: #111 !important;
}
[data-testid="stTextArea"] textarea:focus { border-color: #2563eb !important; box-shadow: 0 0 0 3px #2563eb15 !important; }
[data-testid="stButton"] button {
    border-radius: 8px !important; font-size: 13px !important; font-weight: 500 !important;
    border: 1.5px solid #e5e7eb !important; background: #fff !important;
    color: #374151 !important; transition: all 0.15s !important; padding: 8px 18px !important;
}
[data-testid="stButton"] button:hover { border-color: #2563eb !important; color: #2563eb !important; background: #eff6ff !important; }
[data-testid="stButton"] button[kind="primary"] { background: #2563eb !important; color: white !important; border-color: #2563eb !important; }
[data-testid="stButton"] button[kind="primary"]:hover { background: #1d4ed8 !important; color: white !important; }
[data-testid="stDownloadButton"] button { border-radius: 8px !important; font-size: 13px !important; border: 1.5px solid #e5e7eb !important; background: #fff !important; color: #374151 !important; }
[data-testid="stFileUploader"] { border: 2px dashed #d1d5db !important; border-radius: 10px !important; background: #f9fafb !important; }
[data-testid="stDataFrame"] { border: 1px solid #e5e7eb !important; border-radius: 10px !important; overflow: hidden !important; }
[data-testid="stChatMessage"] { background: #f9fafb !important; border: 1px solid #e5e7eb !important; border-radius: 10px !important; }
hr { border-color: #e5e7eb !important; margin: 1.5rem 0 !important; }

.page-title    { font-size: 24px; font-weight: 700; color: #111827; margin-bottom: 4px; }
.page-sub      { font-size: 14px; color: #6b7280; }
.sec-lbl       { font-size: 11px; font-weight: 600; color: #9ca3af; letter-spacing: 0.07em; text-transform: uppercase; margin-bottom: 10px; margin-top: 4px; }

.ov-table      { width: 100%; border-collapse: collapse; font-size: 13px; }
.ov-table th   { text-align: left; padding: 10px 16px; background: #f9fafb; color: #6b7280; font-weight: 600; font-size: 11px; letter-spacing: 0.05em; text-transform: uppercase; border-bottom: 1px solid #e5e7eb; }
.ov-table td   { padding: 12px 16px; border-bottom: 1px solid #f3f4f6; color: #374151; vertical-align: middle; }
.ov-table tr:last-child td { border-bottom: none; }
.ov-table tr:hover td { background: #f9fafb; }

.badge  { display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.bg     { background: #dcfce7; color: #16a34a; }
.by     { background: #fef3c7; color: #d97706; }
.br     { background: #fee2e2; color: #dc2626; }
.bb     { background: #dbeafe; color: #2563eb; }

.info-row  { display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap; }
.info-card { flex: 1; min-width: 130px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px 14px; }
.ic-lbl    { font-size: 10px; font-weight: 600; color: #9ca3af; letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 4px; }
.ic-val    { font-size: 13px; font-weight: 600; color: #111827; }

.ai-box    { border: 1px solid #bfdbfe; border-radius: 10px; background: #eff6ff; padding: 16px 20px; margin: 8px 0; }
.ai-lbl    { font-size: 10px; font-weight: 700; color: #2563eb; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 8px; }
.ai-txt    { font-size: 14px; line-height: 1.8; color: #1e3a5f; }

.alrt      { border: 1px solid #fde68a; border-radius: 10px; background: #fffbeb; padding: 14px 18px; margin: 8px 0; display: flex; gap: 12px; }
.alrt-ttl  { font-size: 11px; font-weight: 700; color: #92400e; letter-spacing: 0.07em; text-transform: uppercase; margin-bottom: 4px; }
.alrt-txt  { font-size: 13px; color: #78350f; line-height: 1.6; }

.ok-msg    { background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 12px 16px; color: #15803d; font-size: 13px; margin-top: 8px; }
.hint-box  { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px 16px; font-size: 12px; color: #6b7280; margin-bottom: 16px; }

.chat-loaded-card { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 10px; padding: 14px 18px; margin-bottom: 16px; display: flex; gap: 16px; flex-wrap: wrap; }
.chat-loaded-item { flex: 1; min-width: 100px; }
.chat-loaded-lbl  { font-size: 10px; font-weight: 600; color: #3b82f6; letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 3px; }
.chat-loaded-val  { font-size: 13px; font-weight: 600; color: #1e3a5f; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────
for k, v in [("chat_messages",[]),("chat_shipment",None),("chat_logs",[]),("chat_active_id",None)]:
    if k not in st.session_state:
        st.session_state[k] = v

# ─────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────
st.markdown('<div class="page-title">🚚 Logistics Route Summary Generator</div>', unsafe_allow_html=True)
st.markdown('<div class="page-sub">AI-powered shipment tracking · Exception alerts · Smart chatbot assistant</div>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────
# TABS
# ─────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["🔍  Track Shipment", "📂  Upload CSV Logs", "🤖  AI Chatbot"])


# ═══════════════════════════════════════════════
# TAB 1 — TRACK SHIPMENT
# ═══════════════════════════════════════════════
with tab1:
    st.markdown("<br>", unsafe_allow_html=True)

    # Search bar
    ci, cb = st.columns([5, 1])
    with ci:
        tracking_input = st.text_input("trk", placeholder="Enter tracking number e.g. TRK123456789", label_visibility="collapsed")
    with cb:
        track_btn = st.button("Track →", type="primary", use_container_width=True)

    # Overview table — from DB, only In Transit / On Hold
    st.markdown('<p class="sec-lbl">Active Shipments (In Transit &amp; On Hold)</p>', unsafe_allow_html=True)

    active_shipments = get_active_shipments()
    active_shipments = active_shipments[:5]  # latest 5 only

    if not active_shipments:
        st.info("No active shipments found.")
    else:
        status_badge_map = {
            "In Transit":       ("bb", "🔵"),
            "On Hold":          ("br", "🔴"),
            "Delayed":          ("by", "🟡"),
            "Out for Delivery": ("bg", "🟢"),
            "Rerouted":         ("by", "🟡"),
        }
        rows = ""
        for s in active_shipments:
            s = dict(s)
            sb, icon = status_badge_map.get(s["current_status"], ("bb", "🔵"))
            db        = "by" if s["is_delayed"] else "bg"
            dl        = f"⚠️ +{s['total_delay_hours']}h" if s["is_delayed"] else "✅ No"
            rows += f"""<tr>
                <td><code style="font-size:12px;background:#f3f4f6;padding:3px 8px;border-radius:4px;color:#374151;">{s['tracking_number']}</code></td>
                <td>{s['origin'].split(',')[0]}</td>
                <td>{s['destination'].split(',')[0]}</td>
                <td>{s['carrier_name']}</td>
                <td>{s['service_level']}</td>
                <td><span class="badge {sb}">{icon} {s['current_status']}</span></td>
                <td>{s['current_location']}</td>
                <td>{s['current_expected_delivery']}</td>
                <td><span class="badge {db}">{dl}</span></td>
            </tr>"""

        st.markdown(f"""
        <div style="border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;margin-bottom:24px;">
        <table class="ov-table"><thead><tr>
            <th>Tracking ID</th><th>From</th><th>To</th><th>Carrier</th>
            <th>Service</th><th>Status</th><th>Current Location</th><th>ETA</th><th>Delayed</th>
        </tr></thead><tbody>{rows}</tbody></table></div>
        """, unsafe_allow_html=True)

    # Result
    if track_btn and tracking_input:
        with st.spinner("Fetching shipment..."):
            shipment = get_shipment_by_tracking(tracking_input.strip())

        if not shipment:
            st.error(f"No shipment found for **{tracking_input}**.")
        else:
            shipment = dict(shipment)
            logs     = [dict(l) for l in get_route_logs(shipment["shipment_id"])]
            feedback = get_previous_feedback(tracking_input.strip())
            st.divider()

            # Info cards
            delayed_str = f"⚠️ Yes (+{shipment['total_delay_hours']}h)" if shipment["is_delayed"] else "✅ On Time"
            st.markdown(f"""
            <div class="info-row">
                <div class="info-card"><div class="ic-lbl">Tracking ID</div><div class="ic-val" style="font-size:11px;font-family:monospace;">{shipment['tracking_number']}</div></div>
                <div class="info-card"><div class="ic-lbl">Route</div><div class="ic-val" style="font-size:12px;">{shipment['origin'].split(',')[0]} → {shipment['destination'].split(',')[0]}</div></div>
                <div class="info-card"><div class="ic-lbl">Carrier</div><div class="ic-val">{shipment['carrier_name']} · {shipment['service_level']}</div></div>
                <div class="info-card"><div class="ic-lbl">Status</div><div class="ic-val">{shipment['current_status']}</div></div>
                <div class="info-card"><div class="ic-lbl">Location</div><div class="ic-val">{shipment['current_location']}</div></div>
                <div class="info-card"><div class="ic-lbl">ETA</div><div class="ic-val">{shipment['current_expected_delivery']}</div></div>
                <div class="info-card"><div class="ic-lbl">Delayed</div><div class="ic-val">{delayed_str}</div></div>
            </div>
            """, unsafe_allow_html=True)

            left, right = st.columns([3, 2])

            with left:
                # Alert
                if shipment["is_delayed"] or shipment["current_status"] == "On Hold":
                    with st.spinner("Generating alert..."):
                        alert = generate_exception_alert(shipment)
                    st.markdown(f"""
                    <div class="alrt">
                        <span style="font-size:20px;flex-shrink:0;">⚠️</span>
                        <div><div class="alrt-ttl">Exception Alert</div><div class="alrt-txt">{alert}</div></div>
                    </div>""", unsafe_allow_html=True)

                # AI Summary
                st.markdown('<p class="sec-lbl">AI Generated Summary</p>', unsafe_allow_html=True)
                with st.spinner("Generating summary..."):
                    prompt  = build_summary_prompt(shipment, logs, feedback)
                    summary = generate_summary(prompt)

                st.markdown(f"""
                <div class="ai-box">
                    <div class="ai-lbl">✦ AI Summary</div>
                    <div class="ai-txt">{summary}</div>
                </div>""", unsafe_allow_html=True)

                st.session_state["last_summary"]         = summary
                st.session_state["last_tracking_number"] = tracking_input.strip()

                export_text = f"SHIPMENT SUMMARY\n{'='*40}\nTracking : {shipment['tracking_number']}\nFrom     : {shipment['origin']}\nTo       : {shipment['destination']}\nCarrier  : {shipment['carrier_name']}\nStatus   : {shipment['current_status']}\nLocation : {shipment['current_location']}\nETA      : {shipment['current_expected_delivery']}\nDelayed  : {'Yes +'+str(shipment['total_delay_hours'])+'h' if shipment['is_delayed'] else 'No'}\n\nAI Summary:\n{'-'*40}\n{summary}\n\nRoute Timeline:\n{'-'*40}\n"
                for i, log in enumerate(logs, 1):
                    export_text += f"{i}. {log['location']} | {log['status']} | {log['timestamp']}"
                    if log['delay_hours'] and int(log['delay_hours']) > 0:
                        export_text += f" | +{log['delay_hours']}h — {log['delay_reason']}"
                    export_text += "\n"

                st.markdown("<br>", unsafe_allow_html=True)
                dl1, dl2 = st.columns(2)
                with dl1:
                    st.download_button(
                        "⬇️ Download as TXT",
                        data      = export_text,
                        file_name = f"{tracking_input.strip()}_summary.txt",
                        mime      = "text/plain",
                        use_container_width = True
                    )
                with dl2:
                    pdf_bytes = generate_shipment_pdf(shipment, logs, summary)
                    st.download_button(
                        "📄 Download as PDF",
                        data      = pdf_bytes,
                        file_name = f"{tracking_input.strip()}_summary.pdf",
                        mime      = "application/pdf",
                        use_container_width = True
                    )

            with right:
                st.markdown('<p class="sec-lbl">Shipment Details</p>', unsafe_allow_html=True)
                detail_data = {
                    "Shipment ID":         shipment["shipment_id"],
                    "Carrier":             shipment["carrier_name"],
                    "Type":                shipment["carrier_type"],
                    "Service":             shipment["service_level"],
                    "Shipped At":          shipment["shipped_at"],
                    "Original ETA":        shipment["original_expected_delivery"],
                    "Current ETA":         shipment["current_expected_delivery"],
                    "Delay Reason":        shipment["delay_reason"] or "None",
                }
                for label, val in detail_data.items():
                    r1, r2 = st.columns([2, 3])
                    r1.caption(label)
                    r2.markdown(f"**{val}**")

            # ── Route Timeline — pure Streamlit, no HTML ──
            st.divider()
            st.markdown('<p class="sec-lbl">Route Timeline</p>', unsafe_allow_html=True)

            for i, log in enumerate(logs):
                is_last = i == len(logs) - 1
                has_del = log['delay_hours'] and int(log['delay_hours']) > 0
                ts      = log['timestamp'].replace('T', ' ').replace('Z', '') if log['timestamp'] else ""
                icon    = "🔴" if has_del else ("🟢" if is_last else "🔵")

                c1, c2, c3 = st.columns([1, 5, 3])
                with c1:
                    st.markdown(f"<p style='font-size:20px;margin:0;padding:0;line-height:1;'>{icon}</p>", unsafe_allow_html=True)
                with c2:
                    st.markdown(f"<p style='margin:0;padding:0;font-size:14px;font-weight:600;color:#111827;line-height:1.4;'>{log['location']}</p>", unsafe_allow_html=True)
                    st.markdown(f"<p style='margin:0;padding:0;font-size:12px;color:#6b7280;line-height:1.4;'>{log['status']}</p>", unsafe_allow_html=True)
                    if has_del:
                        st.markdown(f"<p style='margin:0;padding:0;font-size:11px;color:#d97706;line-height:1.4;'>⏱ +{log['delay_hours']}h — {log['delay_reason']}</p>", unsafe_allow_html=True)
                with c3:
                    st.markdown(f"<p style='margin:0;padding:0;font-size:11px;color:#9ca3af;font-family:monospace;text-align:right;line-height:1.4;'>{ts}</p>", unsafe_allow_html=True)

                if i < len(logs) - 1:
                    st.markdown("<hr style='margin:8px 0;border:none;border-top:1px solid #f3f4f6;'>", unsafe_allow_html=True)

            # Feedback
            st.divider()
            st.markdown('<p class="sec-lbl">Rate this Summary</p>', unsafe_allow_html=True)
            f1, f2 = st.columns([1, 2])
            with f1:
                rating = st.slider("Rating", 1, 5, 3, format="%d ⭐", key="t1r")
            with f2:
                comments = st.text_area("Comments (optional)", placeholder="What can be improved?", height=80, key="t1c")
            if st.button("Submit Feedback ✓", key="t1fb"):
                save_feedback(tracking_input.strip(), rating, comments, summary)
                st.markdown('<div class="ok-msg">✓ Feedback saved! It will improve future summaries.</div>', unsafe_allow_html=True)

            # ── Delay Pattern Analysis ──
            if shipment["is_delayed"] or shipment["total_delay_hours"] > 0:
                st.divider()
                st.markdown('<p class="sec-lbl">📊 Delay Pattern Analysis & Suggestions</p>', unsafe_allow_html=True)

                with st.spinner("Analysing delay patterns..."):
                    patterns        = get_delay_patterns(
                        origin         = shipment["origin"],
                        destination    = shipment["destination"],
                        carrier_name   = shipment["carrier_name"],
                        delay_location = shipment["delay_location"] or ""
                    )
                    analysis_prompt = build_delay_analysis_prompt(shipment, patterns)
                    analysis_result = generate_summary(analysis_prompt)

                # ── Extract pattern data ──
                rp        = patterns["route_pattern"]
                cp        = patterns["carrier_pattern"]
                ov        = patterns["overall"]
                total     = int(ov["total"] or 0)
                delayed   = int(ov["delayed_count"] or 0)
                delay_pct = round((delayed / total * 100) if total > 0 else 0, 1)

                # Color logic for cards
                route_count   = int(rp['count'] or 0)
                avg_hrs      = round(rp['avg_hours'] or 0, 1)
                carrier_count= int(cp['count'] or 0)

                # Route delay count color
                rc_color = "#16a34a" if route_count == 0 else "#d97706" if route_count <= 2 else "#dc2626"
                rc_bg    = "#f0fdf4" if route_count == 0 else "#fffbeb" if route_count <= 2 else "#fef2f2"
                rc_border= "#bbf7d0" if route_count == 0 else "#fde68a" if route_count <= 2 else "#fecaca"

                # Avg hours color
                ah_color = "#16a34a" if avg_hrs <= 12 else "#d97706" if avg_hrs <= 24 else "#dc2626"
                ah_bg    = "#f0fdf4" if avg_hrs <= 12 else "#fffbeb" if avg_hrs <= 24 else "#fef2f2"
                ah_border= "#bbf7d0" if avg_hrs <= 12 else "#fde68a" if avg_hrs <= 24 else "#fecaca"

                # Carrier delay color
                cc_color = "#16a34a" if carrier_count <= 1 else "#d97706" if carrier_count <= 3 else "#dc2626"
                cc_bg    = "#f0fdf4" if carrier_count <= 1 else "#fffbeb" if carrier_count <= 3 else "#fef2f2"
                cc_border= "#bbf7d0" if carrier_count <= 1 else "#fde68a" if carrier_count <= 3 else "#fecaca"

                # System delay rate color
                dp_color = "#16a34a" if delay_pct <= 30 else "#d97706" if delay_pct <= 60 else "#dc2626"
                dp_bg    = "#f0fdf4" if delay_pct <= 30 else "#fffbeb" if delay_pct <= 60 else "#fef2f2"
                dp_border= "#bbf7d0" if delay_pct <= 30 else "#fde68a" if delay_pct <= 60 else "#fecaca"

                st.markdown(f"""
                <div class="info-row">
                    <div style="flex:1;min-width:130px;background:{rc_bg};border:1px solid {rc_border};border-radius:10px;padding:12px 14px;">
                        <div class="ic-lbl">Route Delay Count</div>
                        <div style="font-size:20px;font-weight:700;color:{rc_color};margin:4px 0;">{route_count}x</div>
                        <div style="font-size:11px;color:#9ca3af;">{shipment['origin'].split(',')[0]} → {shipment['destination'].split(',')[0]}</div>
                    </div>
                    <div style="flex:1;min-width:130px;background:{ah_bg};border:1px solid {ah_border};border-radius:10px;padding:12px 14px;">
                        <div class="ic-lbl">Avg Route Delay</div>
                        <div style="font-size:20px;font-weight:700;color:{ah_color};margin:4px 0;">{avg_hrs}h</div>
                        <div style="font-size:11px;color:#9ca3af;">average on this route</div>
                    </div>
                    <div style="flex:1;min-width:130px;background:{cc_bg};border:1px solid {cc_border};border-radius:10px;padding:12px 14px;">
                        <div class="ic-lbl">{shipment['carrier_name']} Delays</div>
                        <div style="font-size:20px;font-weight:700;color:{cc_color};margin:4px 0;">{carrier_count}x</div>
                        <div style="font-size:11px;color:#9ca3af;">avg {round(cp['avg_hours'] or 0,1)}h per delay</div>
                    </div>
                    <div style="flex:1;min-width:130px;background:{dp_bg};border:1px solid {dp_border};border-radius:10px;padding:12px 14px;">
                        <div class="ic-lbl">System Delay Rate</div>
                        <div style="font-size:20px;font-weight:700;color:{dp_color};margin:4px 0;">{delay_pct}%</div>
                        <div style="font-size:11px;color:#9ca3af;">{delayed} of {total} shipments</div>
                    </div>
                </div>
                <div style="display:flex;gap:16px;margin-bottom:16px;font-size:11px;color:#9ca3af;">
                    <span style="display:flex;align-items:center;gap:4px;"><span style="width:8px;height:8px;border-radius:50%;background:#16a34a;display:inline-block;"></span> Good</span>
                    <span style="display:flex;align-items:center;gap:4px;"><span style="width:8px;height:8px;border-radius:50%;background:#d97706;display:inline-block;"></span> Warning</span>
                    <span style="display:flex;align-items:center;gap:4px;"><span style="width:8px;height:8px;border-radius:50%;background:#dc2626;display:inline-block;"></span> Critical</span>
                </div>
                """, unsafe_allow_html=True)

                # Location + Reason tables side by side
                pa, pb = st.columns(2)

                with pa:
                    st.markdown('<p class="sec-lbl">Top Delay Locations</p>', unsafe_allow_html=True)
                    if patterns["location_patterns"]:
                        rows = ""
                        for loc in patterns["location_patterns"]:
                            rows += f"""<tr>
                                <td>📍 {loc['location']}</td>
                                <td style="text-align:center;">{int(loc['count'])}</td>
                                <td style="text-align:right;">{round(loc['avg_hours'] or 0,1)}h avg</td>
                            </tr>"""
                        st.markdown(f"""
                        <div style="border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;">
                        <table class="ov-table">
                            <thead><tr><th>Location</th><th style="text-align:center;">Delays</th><th style="text-align:right;">Avg Hours</th></tr></thead>
                            <tbody>{rows}</tbody>
                        </table></div>
                        """, unsafe_allow_html=True)
                    else:
                        st.caption("No location data available.")

                with pb:
                    st.markdown('<p class="sec-lbl">Top Delay Reasons</p>', unsafe_allow_html=True)
                    if patterns["reason_patterns"]:
                        rows = ""
                        for r in patterns["reason_patterns"]:
                            rows += f"""<tr>
                                <td>⚠️ {r['delay_reason']}</td>
                                <td style="text-align:right;">{int(r['count'])}x</td>
                            </tr>"""
                        st.markdown(f"""
                        <div style="border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;">
                        <table class="ov-table">
                            <thead><tr><th>Reason</th><th style="text-align:right;">Count</th></tr></thead>
                            <tbody>{rows}</tbody>
                        </table></div>
                        """, unsafe_allow_html=True)
                    else:
                        st.caption("No reason data available.")

                # AI Analysis box — same style as AI summary
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(f"""
                <div class="ai-box">
                    <div class="ai-lbl">✦ AI Pattern Analysis &amp; Suggestions</div>
                    <div class="ai-txt">{analysis_result}</div>
                </div>""", unsafe_allow_html=True)

            # ── Route Recommendation ──
            st.divider()
            st.markdown('<p class="sec-lbl">🔮 Route Prediction & Recommendation</p>', unsafe_allow_html=True)

            with st.spinner("Running route prediction model..."):
                prediction    = predict_best_route(shipment, logs)
                rec_prompt    = build_route_recommendation_prompt(shipment, prediction)
                rec_result    = generate_summary(rec_prompt)

            current = prediction["current_route"]
            risk_fn = prediction["risk_label_fn"]

            # Current route score card
            cur_risk, cur_color = current["risk_label"], current["risk_color"]
            st.markdown(f"""
            <div class="info-row">
                <div style="flex:2;min-width:200px;background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;padding:14px 18px;">
                    <div class="ic-lbl">Current Route</div>
                    <div style="font-size:14px;font-weight:600;color:#111827;margin:6px 0;">
                        {" → ".join(current["hubs"])}
                    </div>
                    <div style="font-size:12px;color:#6b7280;">via {current["carrier"]}</div>
                </div>
                <div style="flex:1;min-width:120px;background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;padding:14px 18px;">
                    <div class="ic-lbl">Risk Score</div>
                    <div style="font-size:22px;font-weight:700;color:{cur_color};margin:4px 0;">{current["score"]}</div>
                    <div style="font-size:11px;color:{cur_color};font-weight:600;">{cur_risk}</div>
                </div>
                <div style="flex:1;min-width:120px;background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;padding:14px 18px;">
                    <div class="ic-lbl">Carrier Risk</div>
                    <div style="font-size:22px;font-weight:700;color:#111827;margin:4px 0;">{current["carrier_score"]}</div>
                    <div style="font-size:11px;color:#9ca3af;">{current["carrier"]}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Hub risk breakdown
            st.markdown('<p class="sec-lbl">Hub Risk Breakdown</p>', unsafe_allow_html=True)
            hub_cols = st.columns(len(current["hub_scores"]) or 1)
            for idx, (hub, score) in enumerate(current["hub_scores"].items()):
                risk_lbl, risk_col = risk_fn(score)
                with hub_cols[idx % len(hub_cols)]:
                    st.markdown(f"""
                    <div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;
                    padding:10px 14px;text-align:center;">
                        <div style="font-size:12px;font-weight:600;color:#111827;">📍 {hub}</div>
                        <div style="font-size:18px;font-weight:700;color:{risk_col};margin:4px 0;">{score}</div>
                        <div style="font-size:10px;color:{risk_col};font-weight:600;">{risk_lbl}</div>
                    </div>
                    """, unsafe_allow_html=True)

            # Alternative routes
            if prediction["alternatives"]:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown('<p class="sec-lbl">Alternative Routes</p>', unsafe_allow_html=True)

                alt_rows = ""
                for i, alt in enumerate(prediction["alternatives"], 1):
                    path          = " → ".join(alt["hubs"])
                    alt_risk, alt_col = risk_fn(alt["score"])
                    better = current["score"] - alt["score"]
                    better_str = f"<span style='color:#16a34a;font-weight:600;'>▼ {round(better,1)} better</span>" if better > 0 else f"<span style='color:#dc2626;font-weight:600;'>▲ {round(abs(better),1)} worse</span>"
                    alt_rows += f"""<tr>
                        <td style="font-weight:600;">Option {i}</td>
                        <td>{path}</td>
                        <td>{alt['carrier']}</td>
                        <td><span style="color:{alt_col};font-weight:600;">{alt['score']} ({alt_risk})</span></td>
                        <td>{better_str}</td>
                    </tr>"""

                st.markdown(f"""
                <div style="border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;margin-bottom:16px;">
                <table class="ov-table">
                    <thead><tr>
                        <th>#</th><th>Route</th><th>Carrier</th>
                        <th>Risk Score</th><th>vs Current</th>
                    </tr></thead>
                    <tbody>{alt_rows}</tbody>
                </table></div>
                """, unsafe_allow_html=True)
            else:
                st.info("No alternative routes found in historical data. More shipment data will improve predictions.")

            # AI Recommendation
            st.markdown(f"""
            <div class="ai-box">
                <div class="ai-lbl">✦ AI Route Recommendation</div>
                <div class="ai-txt">{rec_result}</div>
            </div>""", unsafe_allow_html=True)

            # ── Graph-Based Route Prediction (Dijkstra) ──
            st.divider()
            st.markdown('<p class="sec-lbl">🗺️ Graph-Based Route Prediction (Dijkstra Algorithm)</p>', unsafe_allow_html=True)

            try:
                with st.spinner("Building hub risk graph and running Dijkstra..."):
                    graph_routes, G = find_best_routes(shipment["origin"], shipment["destination"])
                    G2, _           = build_hub_graph()
                    graph_summ      = get_graph_summary(G2)

                # Graph stats
                st.markdown(f"""
                <div class="info-row">
                    <div class="info-card">
                        <div class="ic-lbl">Hubs Analysed</div>
                        <div class="ic-val">{graph_summ.get('total_hubs', 0)}</div>
                        <div style="font-size:11px;color:#9ca3af;">nodes in graph</div>
                    </div>
                    <div class="info-card">
                        <div class="ic-lbl">Route Segments</div>
                        <div class="ic-val">{graph_summ.get('total_edges', 0)}</div>
                        <div style="font-size:11px;color:#9ca3af;">edges in graph</div>
                    </div>
                    <div class="info-card">
                        <div class="ic-lbl">Avg Network Risk</div>
                        <div class="ic-val">{graph_summ.get('avg_risk_score', 0)}</div>
                        <div style="font-size:11px;color:#9ca3af;">across all segments</div>
                    </div>
                    <div class="info-card">
                        <div class="ic-lbl">High Risk Segments</div>
                        <div class="ic-val" style="color:#dc2626;">{len(graph_summ.get('risky_segments', []))}</div>
                        <div style="font-size:11px;color:#9ca3af;">score above 25</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # High risk warning
                if graph_summ.get("risky_segments"):
                    risky_list = ", ".join([f"{u}→{v} ({w})" for u, v, w in graph_summ["risky_segments"]])
                    st.markdown(f"""
                    <div class="alrt">
                        <span style="font-size:18px;flex-shrink:0;">⚠️</span>
                        <div>
                            <div class="alrt-ttl">High Risk Segments in Network</div>
                            <div class="alrt-txt">{risky_list}</div>
                        </div>
                    </div>""", unsafe_allow_html=True)

                if not graph_routes:
                    st.markdown("""
                    <div class="hint-box">
                        📊 <strong>No direct graph path found</strong> between these cities in current data.
                        Run <code>insert_data.py</code> with 100 shipments to build a richer graph.
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown('<p class="sec-lbl">Discovered Routes (Lowest Risk First)</p>', unsafe_allow_html=True)

                    for i, route in enumerate(graph_routes):
                        is_best = (i == 0)
                        with st.container():
                            # Header row
                            h1, h2 = st.columns([4, 1])
                            with h1:
                                badge = "★ RECOMMENDED  " if is_best else ""
                                st.markdown(f"**{badge}Route {i+1}: {route['path_str']}**")
                            with h2:
                                st.markdown(f"<div style='text-align:right;font-size:18px;font-weight:700;color:{route['risk_color']};'>{route['total_score']}</div>", unsafe_allow_html=True)
                                st.markdown(f"<div style='text-align:right;font-size:11px;color:{route['risk_color']};font-weight:600;margin-top:-12px;'>{route['risk_label']}</div>", unsafe_allow_html=True)

                            # Segment pills
                            seg_cols = st.columns(len(route["segments"]) or 1)
                            for j, seg in enumerate(route["segments"]):
                                seg_col = "#16a34a" if seg["weight"] <= 10 else "#d97706" if seg["weight"] <= 25 else "#dc2626"
                                with seg_cols[j]:
                                    st.markdown(
                                        f"<div style='background:#f9fafb;border:1px solid #e5e7eb;border-radius:6px;"
                                        f"padding:6px 10px;text-align:center;font-size:12px;'>"
                                        f"<span style='font-weight:600;color:#111827;'>{seg['from']} → {seg['to']}</span><br>"
                                        f"<span style='color:{seg_col};font-size:11px;font-weight:600;'>● Risk: {seg['weight']}</span>"
                                        f"</div>",
                                        unsafe_allow_html=True
                                    )

                            # Stats row
                            st.caption(f"Hops: {route['hops']}  ·  Avg delay: {route['total_avg_delay']}h  ·  Total risk score: {route['total_score']}")
                            if i < len(graph_routes) - 1:
                                st.markdown("<hr style='margin:8px 0;border:none;border-top:1px solid #f3f4f6;'>", unsafe_allow_html=True)

                    # AI graph recommendation
                    with st.spinner("Generating Dijkstra AI recommendation..."):
                        graph_prompt = build_graph_route_prompt(shipment, graph_routes, graph_summ)
                        graph_result = generate_summary(graph_prompt)

                    st.markdown(f"""
                    <div class="ai-box">
                        <div class="ai-lbl">✦ Dijkstra AI Route Recommendation</div>
                        <div class="ai-txt">{graph_result}</div>
                    </div>""", unsafe_allow_html=True)

            except Exception as e:
                st.markdown(f"""
                <div class="hint-box">
                    ⚠️ Graph prediction unavailable: {str(e)[:100]}
                </div>
                """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# TAB 2 — UPLOAD CSV
# ═══════════════════════════════════════════════
with tab2:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""<div class="hint-box">
        📋 <strong>Required columns:</strong> &nbsp;
        tracking_number &nbsp;·&nbsp; location &nbsp;·&nbsp; status &nbsp;·&nbsp;
        timestamp &nbsp;·&nbsp; carrier_name &nbsp;·&nbsp; delay_hours &nbsp;·&nbsp; delay_reason
    </div>""", unsafe_allow_html=True)

    u1, u2 = st.columns([1, 2])
    with u1:
        csv_trk  = st.text_input("Tracking Number", placeholder="e.g. TRK123456789", key="csvtrk")
        uploaded = st.file_uploader("Upload CSV file", type=["csv"])
        if uploaded and csv_trk:
            if st.button("Generate Summary →", type="primary", use_container_width=True):
                with st.spinner("Processing..."):
                    df      = pd.read_csv(uploaded)
                    fb      = get_previous_feedback(csv_trk.strip())
                    prompt  = build_csv_summary_prompt(csv_trk.strip(), df, fb)
                    summary = generate_summary(prompt)
                st.session_state["csv_df"]      = df
                st.session_state["csv_summary"] = summary
                st.session_state["csv_id"]      = csv_trk.strip()

    with u2:
        if "csv_df" in st.session_state:
            st.markdown('<p class="sec-lbl">Uploaded Logs</p>', unsafe_allow_html=True)
            st.dataframe(st.session_state["csv_df"], use_container_width=True, height=220)
            st.markdown(f"""<div class="ai-box">
                <div class="ai-lbl">✦ AI Summary</div>
                <div class="ai-txt">{st.session_state['csv_summary']}</div>
            </div>""", unsafe_allow_html=True)
            exp = f"SHIPMENT SUMMARY\nTracking: {st.session_state['csv_id']}\n\n{st.session_state['csv_summary']}"
            st.download_button("⬇️ Download Summary", data=exp,
                file_name=f"{st.session_state['csv_id']}_summary.txt", mime="text/plain")

    if "csv_summary" in st.session_state:
        st.divider()
        st.markdown('<p class="sec-lbl">Rate this Summary</p>', unsafe_allow_html=True)
        c1, c2 = st.columns([1, 2])
        with c1:
            r2 = st.slider("Rating", 1, 5, 3, format="%d ⭐", key="csvr")
        with c2:
            c2t = st.text_area("Comments (optional)", placeholder="What can be improved?", height=80, key="csvc")
        if st.button("Submit Feedback ✓", key="csvfb"):
            save_feedback(st.session_state["csv_id"], r2, c2t, st.session_state["csv_summary"])
            st.markdown('<div class="ok-msg">✓ Feedback saved!</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# TAB 3 — AI CHATBOT
# ═══════════════════════════════════════════════
with tab3:

    # ── Init keys safely ──
    if "preload_tid"   not in st.session_state: st.session_state.preload_tid   = ""
    if "do_load_ship"  not in st.session_state: st.session_state.do_load_ship  = False

    # ── Helper: load shipment into session ──
    def load_shipment(tid):
        tid = tid.strip()
        if not tid:
            return False
        ship = get_shipment_by_tracking(tid)
        if not ship:
            return False
        st.session_state.chat_shipment  = dict(ship)
        st.session_state.chat_logs      = [dict(l) for l in get_route_logs(ship["shipment_id"])]
        st.session_state.chat_active_id = tid
        hist = get_chat_history(tid)
        if hist:
            st.session_state.chat_messages = [dict(h) for h in hist]
        else:
            s = st.session_state.chat_shipment
            st.session_state.chat_messages = [{
                "role": "assistant",
                "message": (
                    f"Hello! I've loaded shipment **{tid}**.\n\n"
                    f"It's currently **{s['current_status']}** at **{s['current_location']}**. "
                    f"Expected delivery: **{s['current_expected_delivery']}**.\n\n"
                    f"How can I help you today?"
                )
            }]
        return True

    # ── Auto-load if triggered by sample ID click ──
    if st.session_state.do_load_ship and st.session_state.preload_tid:
        ok = load_shipment(st.session_state.preload_tid)
        st.session_state.do_load_ship = False
        st.session_state.preload_tid  = ""
        if ok:
            st.rerun()
        else:
            st.error("Shipment not found.")

    # ── If no shipment loaded: landing screen ──
    if not st.session_state.chat_shipment:

        st.markdown("<br><br>", unsafe_allow_html=True)
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            st.markdown("""
            <div style="text-align:center;margin-bottom:28px;">
                <div style="font-size:40px;margin-bottom:12px;">✳️</div>
                <div style="font-size:26px;font-weight:700;color:#111827;">Good day, Logistics Team</div>
                <div style="font-size:14px;color:#9ca3af;margin-top:6px;">Load a shipment to start tracking with AI</div>
            </div>
            """, unsafe_allow_html=True)

            # Text input — pre-filled if sample was clicked
            chat_tid_input = st.text_input(
                "tid",
                value=st.session_state.preload_tid,
                placeholder="Enter tracking number e.g. TRK123456789",
                label_visibility="collapsed",
                key="chat_tid_main"
            )

            load_btn = st.button(
                "🚀  Load Shipment & Start Chat",
                type="primary",
                use_container_width=True,
                key="load_ship_btn"
            )

            st.markdown("""
            <div style="text-align:center;margin-top:20px;margin-bottom:10px;">
                <span style="font-size:11px;color:#9ca3af;font-weight:600;letter-spacing:0.07em;">SAMPLE TRACKING IDs</span>
            </div>
            """, unsafe_allow_html=True)

            # Sample ID buttons — directly load on click
            sid1, sid2, sid3 = st.columns(3)
            for col, sid in zip([sid1, sid2, sid3], ["TRK123456789", "TRK987654321", "TRK556677889"]):
                if col.button(sid, key=f"sid_btn_{sid}", use_container_width=True):
                    st.session_state.preload_tid  = sid
                    st.session_state.do_load_ship = True
                    st.rerun()

        # Load button handler
        if load_btn:
            val = chat_tid_input.strip() if chat_tid_input else ""
            if not val:
                st.warning("Please enter a tracking number.")
            else:
                with st.spinner("Loading shipment..."):
                    ok = load_shipment(val)
                if ok:
                    st.rerun()
                else:
                    st.error(f"Shipment **{val}** not found. Please check the tracking number.")

    # ── Shipment loaded: full ChatGPT-style chat ──
    else:
        s = st.session_state.chat_shipment

        # Top info bar + New Chat button
        top1, top2 = st.columns([5, 1])
        with top1:
            delayed_lbl = f"⚠️ +{s['total_delay_hours']}h delay" if s["is_delayed"] else "✅ On Time"
            st.markdown(f"""
            <div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;
            padding:10px 18px;display:flex;gap:24px;flex-wrap:wrap;align-items:center;">
                <div><div style="font-size:10px;color:#9ca3af;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">Tracking</div>
                    <div style="font-size:12px;font-weight:600;font-family:monospace;color:#111827;">{s['tracking_number']}</div></div>
                <div><div style="font-size:10px;color:#9ca3af;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">Route</div>
                    <div style="font-size:13px;font-weight:600;color:#111827;">{s['origin'].split(',')[0]} → {s['destination'].split(',')[0]}</div></div>
                <div><div style="font-size:10px;color:#9ca3af;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">Status</div>
                    <div style="font-size:13px;font-weight:600;color:#111827;">{s['current_status']} @ {s['current_location']}</div></div>
                <div><div style="font-size:10px;color:#9ca3af;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">ETA</div>
                    <div style="font-size:13px;font-weight:600;color:#111827;">{s['current_expected_delivery']}</div></div>
                <div><div style="font-size:10px;color:#9ca3af;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">Delay</div>
                    <div style="font-size:13px;font-weight:600;color:#111827;">{delayed_lbl}</div></div>
            </div>
            """, unsafe_allow_html=True)
        with top2:
            if st.button("↩ New Chat", use_container_width=True, key="clear_chat"):
                st.session_state.chat_messages  = []
                st.session_state.chat_shipment  = None
                st.session_state.chat_logs      = []
                st.session_state.chat_active_id = None
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)

        # Quick suggestion pills — only show if conversation just started
        if len(st.session_state.chat_messages) <= 1:
            sugg_cols = st.columns(5)
            suggestions = ["Where is it now?", "Why delayed?", "When arrives?", "Last checkpoint?", "Full summary"]
            for i, s_text in enumerate(suggestions):
                if sugg_cols[i].button(s_text, key=f"sugg_{i}", use_container_width=True):
                    history  = list(st.session_state.chat_messages)
                    with st.spinner("Thinking..."):
                        response = generate_chat_response(
                            st.session_state.chat_shipment,
                            st.session_state.chat_logs,
                            history,
                            s_text
                        )
                    st.session_state.chat_messages.append({"role": "user",      "message": s_text})
                    st.session_state.chat_messages.append({"role": "assistant", "message": response})
                    save_chat_message(st.session_state.chat_active_id, "user",      s_text)
                    save_chat_message(st.session_state.chat_active_id, "assistant", response)
                    st.rerun()
            st.markdown("<br>", unsafe_allow_html=True)

        # Chat messages
        for msg in st.session_state.chat_messages:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.write(msg["message"])
            else:
                with st.chat_message("assistant", avatar="🚚"):
                    st.write(msg["message"])

        # ChatGPT-style input — sticks to bottom automatically
        user_input = st.chat_input("Ask anything about your shipment...")
        if user_input:
            history  = list(st.session_state.chat_messages)
            with st.spinner("Thinking..."):
                response = generate_chat_response(
                    st.session_state.chat_shipment,
                    st.session_state.chat_logs,
                    history,
                    user_input.strip()
                )
            st.session_state.chat_messages.append({"role": "user",      "message": user_input.strip()})
            st.session_state.chat_messages.append({"role": "assistant", "message": response})
            save_chat_message(st.session_state.chat_active_id, "user",      user_input.strip())
            save_chat_message(st.session_state.chat_active_id, "assistant", response)
            st.rerun()