import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable
)

# ─────────────────────────────────────────
# A4 usable width = 210mm - 20mm*2 = 170mm
# ─────────────────────────────────────────
PAGE_W     = 170 * mm

# Colors
BLUE       = colors.HexColor("#2563eb")
LIGHT_BLUE = colors.HexColor("#eff6ff")
BLUE_BORDER= colors.HexColor("#bfdbfe")
BORDER     = colors.HexColor("#e5e7eb")
BORDER_DARK= colors.HexColor("#d1d5db")
TEXT       = colors.HexColor("#111827")
MUTED      = colors.HexColor("#6b7280")
GREEN      = colors.HexColor("#16a34a")
YELLOW     = colors.HexColor("#d97706")
RED        = colors.HexColor("#dc2626")
WHITE      = colors.white
LIGHT_GRAY = colors.HexColor("#f9fafb")
WARN_BG    = colors.HexColor("#fffbeb")
WARN_BORDER= colors.HexColor("#fde68a")
WARN_TITLE = colors.HexColor("#92400e")


def _style(name, **kwargs):
    return ParagraphStyle(name, **kwargs)


def generate_shipment_pdf(shipment, logs, summary):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize     = A4,
        leftMargin   = 20 * mm,
        rightMargin  = 20 * mm,
        topMargin    = 20 * mm,
        bottomMargin = 20 * mm,
    )

    # ── Styles ──
    title_s   = _style("t",  fontSize=18, fontName="Helvetica-Bold", textColor=TEXT, spaceAfter=2)
    sub_s     = _style("sb", fontSize=9,  fontName="Helvetica",      textColor=MUTED, spaceAfter=10)
    sec_s     = _style("sl", fontSize=8,  fontName="Helvetica-Bold", textColor=MUTED,
                       spaceBefore=12, spaceAfter=5)
    cell_key  = _style("ck", fontSize=9,  fontName="Helvetica-Bold", textColor=MUTED)
    cell_val  = _style("cv", fontSize=9,  fontName="Helvetica",      textColor=TEXT)
    cell_red  = _style("cr", fontSize=9,  fontName="Helvetica-Bold", textColor=RED)
    cell_grn  = _style("cg", fontSize=9,  fontName="Helvetica-Bold", textColor=GREEN)
    summ_s    = _style("sm", fontSize=10, fontName="Helvetica",
                       textColor=colors.HexColor("#1e3a5f"), leading=17)
    loc_s     = _style("lo", fontSize=10, fontName="Helvetica-Bold", textColor=TEXT)
    stat_s    = _style("st", fontSize=9,  fontName="Helvetica",      textColor=MUTED)
    del_s     = _style("dl", fontSize=9,  fontName="Helvetica",      textColor=YELLOW)
    time_s    = _style("ti", fontSize=9,  fontName="Helvetica",      textColor=MUTED, alignment=TA_RIGHT)
    dot_s     = _style("do", fontSize=13, fontName="Helvetica",      alignment=TA_CENTER)
    footer_s  = _style("fo", fontSize=8,  fontName="Helvetica",      textColor=MUTED, alignment=TA_CENTER)
    head_s    = _style("hd", fontSize=8,  fontName="Helvetica-Bold", textColor=MUTED)

    story = []

    # ════════════════════════════
    # HEADER
    # ════════════════════════════
    story.append(Paragraph("Shipment Summary Report", title_s))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
        sub_s
    ))
    story.append(HRFlowable(width=PAGE_W, thickness=1, color=BORDER, spaceAfter=10))

    # ════════════════════════════
    # SHIPMENT DETAILS TABLE
    # Col widths: label=42, value=43, label=42, value=43 → total=170mm
    # ════════════════════════════
    story.append(Paragraph("SHIPMENT DETAILS", sec_s))

    delayed_val = f"Yes (+{shipment['total_delay_hours']}h)" if shipment["is_delayed"] else "No"
    delayed_p   = Paragraph(delayed_val, cell_red if shipment["is_delayed"] else cell_grn)

    W = [42*mm, 43*mm, 42*mm, 43*mm]

    def kp(t): return Paragraph(t, cell_key)
    def vp(t): return Paragraph(str(t), cell_val)

    detail_rows = [
        [kp("Tracking Number"), vp(shipment["tracking_number"]),
         kp("Shipment ID"),     vp(shipment["shipment_id"])],
        [kp("Origin"),          vp(shipment["origin"]),
         kp("Destination"),     vp(shipment["destination"])],
        [kp("Carrier"),         vp(f"{shipment['carrier_name']} ({shipment['carrier_type']})"),
         kp("Service Level"),   vp(shipment["service_level"])],
        [kp("Current Status"),  vp(shipment["current_status"]),
         kp("Current Location"),vp(shipment["current_location"])],
        [kp("Expected Delivery"),vp(shipment["current_expected_delivery"]),
         kp("Delayed"),         delayed_p],
    ]

    dt = Table(detail_rows, colWidths=W, repeatRows=0)
    dt.setStyle(TableStyle([
        ("GRID",     (0, 0), (-1, -1), 0.5, BORDER),
        ("PADDING",  (0, 0), (-1, -1), 7),
        ("VALIGN",   (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LIGHT_GRAY]),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_GRAY),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT_GRAY),
    ]))
    story.append(dt)
    story.append(Spacer(1, 12))

    # ════════════════════════════
    # EXCEPTION ALERT (if delayed)
    # Col widths: label=50, value=120 → total=170mm
    # ════════════════════════════
    if shipment["is_delayed"]:
        story.append(Paragraph("EXCEPTION ALERT", sec_s))

        WA = [50*mm, 120*mm]

        def ap(t, bold=False):
            s = _style("ap", fontSize=9, fontName="Helvetica-Bold" if bold else "Helvetica",
                       textColor=TEXT if bold else MUTED)
            return Paragraph(t, s)

        alert_rows = [
            [Paragraph("Delay Reason",   cell_key), Paragraph(shipment["delay_reason"]  or "N/A", cell_val)],
            [Paragraph("Delay Location", cell_key), Paragraph(shipment["delay_location"] or "N/A", cell_val)],
            [Paragraph("Original ETA",   cell_key), Paragraph(shipment["original_expected_delivery"], cell_val)],
            [Paragraph("Revised ETA",    cell_key), Paragraph(shipment["current_expected_delivery"],  cell_val)],
        ]

        at = Table(alert_rows, colWidths=WA)
        at.setStyle(TableStyle([
            ("GRID",       (0, 0), (-1, -1), 0.5, WARN_BORDER),
            ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#fef9ec")),
            ("PADDING",    (0, 0), (-1, -1), 7),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(at)
        story.append(Spacer(1, 12))

    # ════════════════════════════
    # AI SUMMARY BOX
    # Full width = 170mm
    # ════════════════════════════
    story.append(Paragraph("AI GENERATED SUMMARY", sec_s))

    # Truncate long summaries + handle error messages
    max_chars   = 600
    summary_txt = summary[:max_chars] + ("..." if len(summary) > max_chars else "")
    if summary_txt.strip().startswith("Error"):
        summary_txt = "Summary could not be generated. Please try again."

    summary_clean = summary_txt.replace("\n", "<br/>")
    summ_table = Table(
        [[Paragraph(summary_clean, summ_s)]],
        colWidths=[PAGE_W]
    )
    summ_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
        ("BOX",        (0, 0), (-1, -1), 1.5, BLUE),
        ("PADDING",    (0, 0), (-1, -1), 12),
    ]))
    story.append(summ_table)
    story.append(Spacer(1, 12))

    # ════════════════════════════
    # ROUTE TIMELINE
    # Col widths: dot=8, content=118, time=44 → total=170mm
    # ════════════════════════════
    story.append(Paragraph("ROUTE TIMELINE", sec_s))

    WT = [8*mm, 118*mm, 44*mm]

    # Header row
    tl_rows = [[
        Paragraph("", head_s),
        Paragraph("Location & Status", head_s),
        Paragraph("Timestamp", _style("th", fontSize=8, fontName="Helvetica-Bold",
                                      textColor=MUTED, alignment=TA_RIGHT)),
    ]]

    for i, log in enumerate(logs):
        is_last       = (i == len(logs) - 1)
        has_del       = bool(log["delay_hours"] and int(log["delay_hours"]) > 0)
        ts            = (log["timestamp"] or "").replace("T", " ").replace("Z", "")
        dot_color_hex = "#ef4444" if has_del else ("#16a34a" if is_last else "#2563eb")

        content = [Paragraph(log["location"], loc_s), Paragraph(log["status"], stat_s)]
        if has_del:
            content.append(Paragraph(
                f"+{log['delay_hours']}h delay  |  {log['delay_reason']}",
                del_s
            ))

        tl_rows.append([
            Paragraph(f'<font color="{dot_color_hex}">&#9679;</font>', dot_s),
            content,
            Paragraph(ts, time_s),
        ])

    tl_table = Table(tl_rows, colWidths=WT)
    tl_table.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0), LIGHT_GRAY),
        ("GRID",           (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_GRAY]),
        ("PADDING",        (0, 0), (-1, -1), 7),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",          (0, 0), (0, -1), "CENTER"),
        ("ALIGN",          (2, 0), (2, -1), "RIGHT"),
    ]))
    story.append(tl_table)

    # ════════════════════════════
    # FOOTER
    # ════════════════════════════
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width=PAGE_W, thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(Paragraph(
        "Generated by Logistics Route Summary Generator  |  AI Friday Season 2",
        footer_s
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()