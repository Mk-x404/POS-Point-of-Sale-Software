"""
Unix.Co — Mechanical Parts POS
PDF Receipt Service — 80mm Thermal Roll
Author: Muhib Khan
"""

import io
from datetime import datetime, timezone, timedelta
from reportlab.lib.pagesizes import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, HRFlowable, KeepTogether
)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

# ── Timezone ──────────────────────────────────────────────────────────────────
PKT = timezone(timedelta(hours=5))

# ── Brand Colours ─────────────────────────────────────────────────────────────
BLACK      = colors.HexColor("#1A1A1A")
GREEN      = colors.HexColor("#059212")
RED        = colors.HexColor("#D32F2F")
LIGHT_GREY = colors.HexColor("#F5F5F5")
MID_GREY   = colors.HexColor("#999999")
DIVIDER    = colors.HexColor("#CCCCCC")

# ── Fonts ─────────────────────────────────────────────────────────────────────
R = "Helvetica"
B = "Helvetica-Bold"
O = "Helvetica-Oblique"

# ── Page geometry ─────────────────────────────────────────────────────────────
PAGE_W   = 80 * mm
L_MARGIN =  5 * mm
R_MARGIN =  5 * mm
T_MARGIN =  6 * mm
B_MARGIN =  6 * mm
INNER_W  = PAGE_W - L_MARGIN - R_MARGIN   # 70 mm usable

# ── Item table column widths (sum = 70 mm) ────────────────────────────────────
COL_ITEM  = 34 * mm
COL_QTY   =  8 * mm
COL_PRICE = 13 * mm
COL_TOTAL = 15 * mm

# ── Summary column widths (sum = 70 mm) ───────────────────────────────────────
SUM_PAD_W = INNER_W * 0.35
SUM_LBL_W = INNER_W * 0.35
SUM_VAL_W = INNER_W * 0.30


# ─────────────────────────────────────────────────────────────────────────────
#  Helper – safe truncation
# ─────────────────────────────────────────────────────────────────────────────
def _trunc(text: str, max_len: int = 30) -> str:
    if not text:
        return ""
    return text if len(text) <= max_len else text[:max_len - 1] + "…"


# ─────────────────────────────────────────────────────────────────────────────
#  Style factory
# ─────────────────────────────────────────────────────────────────────────────
def _styles() -> dict:
    def ps(name, **kw):
        defaults = dict(fontName=R, fontSize=8, textColor=BLACK, leading=10)
        defaults.update(kw)
        return ParagraphStyle(name, **defaults)

    return {
        # ── Header ────────────────────────────────────────────────────────────
        "brand":         ps("brand",   fontName=B, fontSize=17, alignment=TA_CENTER,
                             leading=22, spaceAfter=3),
        "tagline":       ps("tagline", fontName=R, fontSize=7.5, alignment=TA_CENTER,
                             leading=9,  spaceAfter=2),
        "address":       ps("address", fontName=R, fontSize=7,   alignment=TA_CENTER,
                             leading=9,  spaceAfter=4, textColor=MID_GREY),

        # ── Receipt meta ──────────────────────────────────────────────────────
        "meta_lbl":      ps("meta_lbl",   fontName=B, fontSize=7.5, alignment=TA_LEFT),
        "meta_val":      ps("meta_val",   fontName=R, fontSize=7.5, alignment=TA_LEFT),
        "meta_lbl_r":    ps("meta_lbl_r", fontName=B, fontSize=7.5, alignment=TA_RIGHT),
        "meta_val_r":    ps("meta_val_r", fontName=R, fontSize=7.5, alignment=TA_RIGHT),

        # ── Product table ─────────────────────────────────────────────────────
        "th":            ps("th",   fontName=B, fontSize=7.5, alignment=TA_LEFT),
        "th_r":          ps("th_r", fontName=B, fontSize=7.5, alignment=TA_RIGHT),
        "td":            ps("td",   fontName=R, fontSize=7.5, alignment=TA_LEFT),
        "td_r":          ps("td_r", fontName=R, fontSize=7.5, alignment=TA_RIGHT),

        # ── Summary block ─────────────────────────────────────────────────────
        "sum_lbl":       ps("sum_lbl",      fontName=R, fontSize=8.5, alignment=TA_RIGHT),
        "sum_val":       ps("sum_val",      fontName=R, fontSize=8.5, alignment=TA_RIGHT),
        "sum_disc_lbl":  ps("sum_disc_lbl", fontName=R, fontSize=8.5, alignment=TA_RIGHT,
                             textColor=RED),
        "sum_disc_val":  ps("sum_disc_val", fontName=R, fontSize=8.5, alignment=TA_RIGHT,
                             textColor=RED),
        "sum_total_lbl": ps("sum_total_lbl", fontName=B, fontSize=11, alignment=TA_RIGHT),
        "sum_total_val": ps("sum_total_val", fontName=B, fontSize=11, alignment=TA_RIGHT,
                             textColor=GREEN),

        # ── Footer ────────────────────────────────────────────────────────────
        "txn_id":        ps("txn_id",   fontName=R, fontSize=7.5, alignment=TA_CENTER,
                             textColor=MID_GREY),
        "thanks":        ps("thanks",   fontName=B, fontSize=9,   alignment=TA_CENTER,
                             spaceBefore=0),
        "exchange":      ps("exchange", fontName=R, fontSize=7.5, alignment=TA_CENTER,
                             textColor=BLACK, spaceBefore=2, spaceAfter=2),
        "footer":        ps("footer",   fontName=O, fontSize=7,   alignment=TA_CENTER,
                             textColor=MID_GREY, spaceBefore=3),
    }


# ─────────────────────────────────────────────────────────────────────────────
#  Main Service
# ─────────────────────────────────────────────────────────────────────────────
class PdfService:

    # ── Dynamic page-height ───────────────────────────────────────────────────
    @staticmethod
    def _page_height(item_count: int) -> float:
        base_mm = 105
        row_mm  =   8
        minimum = 120
        maximum = 380
        return max(minimum, min(base_mm + item_count * row_mm, maximum)) * mm

    # ── Divider helper ────────────────────────────────────────────────────────
    @staticmethod
    def _hr(thick=0.5, colour=DIVIDER, before=2, after=2):
        return HRFlowable(
            width="100%", thickness=thick, color=colour,
            spaceBefore=before * mm, spaceAfter=after * mm
        )

    # ── Receipt-info 2-column grid ────────────────────────────────────────────
    @staticmethod
    def _info_table(rows: list, s: dict) -> Table:
        half = INNER_W / 2
        tbl = Table(rows, colWidths=[
            half * 0.35,
            half * 0.65 - 1 * mm,
            half * 0.30,
            half * 0.70 + 1 * mm,
        ])
        tbl.setStyle(TableStyle([
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ]))
        return tbl

    # ── Product table ─────────────────────────────────────────────────────────
    @staticmethod
    def _product_table(sale, s: dict) -> Table:
        header = [
            Paragraph("ITEM",  s["th"]),
            Paragraph("QTY",   s["th_r"]),
            Paragraph("PRICE", s["th_r"]),
            Paragraph("TOTAL", s["th_r"]),
        ]
        rows = [header]

        for item in (sale.items or []):
            name  = _trunc(item.product.name if item.product else "Unknown")
            qty   = item.quantity or 0
            price = item.price if item.price is not None else 0.0
            line  = qty * price
            rows.append([
                Paragraph(name,            s["td"]),
                Paragraph(str(qty),        s["td_r"]),
                Paragraph(f"{price:,.0f}", s["td_r"]),
                Paragraph(f"{line:,.0f}",  s["td_r"]),
            ])

        tbl = Table(rows, colWidths=[COL_ITEM, COL_QTY, COL_PRICE, COL_TOTAL])
        tbl.setStyle(TableStyle([
            ("LINEBELOW",     (0, 0), (-1, 0), 0.5, BLACK),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
            ("TOPPADDING",    (0, 0), (-1, 0), 0),
            ("TOPPADDING",    (0, 1), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 1.5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            *[("BACKGROUND", (0, r), (-1, r), LIGHT_GREY)
              for r in range(2, len(rows), 2)],
        ]))
        return tbl

    # ── Summary table ─────────────────────────────────────────────────────────
    @staticmethod
    def _summary_table(sale, s: dict) -> Table:
        subtotal = sale.subtotal        if sale.subtotal        is not None else 0.0
        discount = sale.discount_amount if sale.discount_amount is not None else 0.0
        tax      = getattr(sale, "tax_amount", 0.0) or 0.0
        total    = sale.total_amount    if sale.total_amount    is not None else 0.0

        line_count = len(sale.items) if sale.items else 0

        rows = []

        # Item count right-aligned in value column
        rows.append([
            "",
            "",
            Paragraph(f"{line_count} items", s["sum_val"]),
        ])

        rows.append([
            "",
            Paragraph("Subtotal:", s["sum_lbl"]),
            Paragraph(f"PKR {subtotal:,.0f}", s["sum_val"]),
        ])

        if discount > 0:
            pct       = getattr(sale, "discount_percent", 0) or 0
            pct_label = f" ({pct:.4g}%)" if pct else ""
            rows.append([
                "",
                Paragraph(f"Discount{pct_label}:", s["sum_disc_lbl"]),
                Paragraph(f"-PKR {discount:,.0f}", s["sum_disc_val"]),
            ])

        if tax > 0:
            rows.append([
                "",
                Paragraph("Tax:", s["sum_lbl"]),
                Paragraph(f"PKR {tax:,.0f}", s["sum_val"]),
            ])

        rows.append([
            "",
            Paragraph("TOTAL", s["sum_total_lbl"]),
            Paragraph(f"PKR {total:,.0f}", s["sum_total_val"]),
        ])

        tbl = Table(rows, colWidths=[SUM_PAD_W, SUM_LBL_W, SUM_VAL_W])
        tbl.setStyle(TableStyle([
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            ("TOPPADDING",    (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("LINEABOVE",     (1, -1), (2, -1), 0.8, BLACK),
            ("TOPPADDING",    (1, -1), (2, -1), 3),
        ]))
        return tbl

    # ── Public API ────────────────────────────────────────────────────────────
    @classmethod
    def generate_receipt_pdf(cls, sale, cashier_name: str = "Admin") -> io.BytesIO:
        buffer = io.BytesIO()
        s      = _styles()

        item_count = len(sale.items) if sale.items else 0
        ph = cls._page_height(item_count)

        doc = SimpleDocTemplate(
            buffer,
            pagesize=(PAGE_W, ph),
            rightMargin=R_MARGIN,
            leftMargin=L_MARGIN,
            topMargin=T_MARGIN,
            bottomMargin=B_MARGIN,
        )

        el = []

        # ── 1. Header ────────────────────────────────────────────────────────
        el.append(cls._hr(thick=1.0, colour=BLACK, before=1, after=2))
        el.append(Paragraph("UNIX.CO", s["brand"]))
        el.append(Paragraph("Mechanical Parts &amp; Hardware", s["tagline"]))
        el.append(Paragraph("Karachi, Pakistan", s["address"]))
        el.append(cls._hr(thick=1.0, colour=BLACK, before=2, after=2))

        # ── 2. Receipt Meta ──────────────────────────────────────────────────
        now = sale.date_time or datetime.now(PKT)
        if now.tzinfo is None:
            now = now.replace(tzinfo=PKT)

        customer = (getattr(sale, "customer_name", None) or "Walk-in").strip() or "Walk-in"

        info_rows = [
            [
                Paragraph("Receipt #:", s["meta_lbl"]),
                Paragraph(str(sale.id),             s["meta_val"]),
                Paragraph("Date:",                  s["meta_lbl_r"]),
                Paragraph(now.strftime("%d-%m-%Y"), s["meta_val_r"]),
            ],
            [
                Paragraph("Cashier:",  s["meta_lbl"]),
                Paragraph(_trunc(cashier_name, 20), s["meta_val"]),
                Paragraph("Time:",     s["meta_lbl_r"]),
                Paragraph(now.strftime("%I:%M %p"), s["meta_val_r"]),
            ],
            [
                Paragraph("Customer:", s["meta_lbl"]),
                Paragraph(_trunc(customer, 20), s["meta_val"]),
                "", "",
            ],
        ]
        el.append(cls._info_table(info_rows, s))
        el.append(cls._hr(before=2, after=2))

        # ── 3. Product Table ─────────────────────────────────────────────────
        el.append(cls._product_table(sale, s))
        el.append(cls._hr(before=2, after=2))

        # ── 4. Summary ───────────────────────────────────────────────────────
        el.append(KeepTogether([
            cls._summary_table(sale, s),
            Spacer(1, 2 * mm),
        ]))
        el.append(cls._hr(before=2, after=2))

        # ── 5. Transaction ID ────────────────────────────────────────────────
        el.append(Paragraph(
            f"TXN-{sale.id:05d}  \u00b7  {now.strftime('%d %b %Y, %I:%M %p PKT')}",
            s["txn_id"]
        ))
        el.append(cls._hr(before=2, after=2))

        # ── 6. Footer ────────────────────────────────────────────────────────
        el.append(Paragraph("Thank you for your business!", s["thanks"]))
        el.append(Paragraph("Exchange within 7 days with receipt.", s["exchange"]))
        el.append(Paragraph("Unix software developed by Muhib Khan", s["footer"]))

        doc.build(el)
        buffer.seek(0)
        return buffer


# ─────────────────────────────────────────────────────────────────────────────
#  Local Testing stub
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    class _P:
        def __init__(self, name): self.name = name

    class _I:
        def __init__(self, name, qty, price):
            self.product  = _P(name)
            self.quantity = qty
            self.price    = price

    class _Sale:
        id               = 40
        date_time        = datetime(2026, 3, 10, 4, 37, tzinfo=PKT)
        customer_name    = "Ezaan"
        discount_percent = 15
        tax_amount       = 0
        items            = [
            _I("ACDelco Brake System Master Cylinder", 1, 1141),
            _I("ACDelco Brake System Rotors Deluxe",   1, 1150),
            _I("Engine Oil Synthetic 5W-30",            2, 4500),
            _I("Very Expensive Part With Long Name",    1, 99999),
        ]

        @property
        def subtotal(self):
            return sum((i.quantity or 0) * (i.price or 0) for i in self.items)

        @property
        def discount_amount(self):
            return round(self.subtotal * self.discount_percent / 100)

        @property
        def total_amount(self):
            return self.subtotal - self.discount_amount + (self.tax_amount or 0)

    sale = _Sale()
    buf  = PdfService.generate_receipt_pdf(sale, cashier_name="Admin")
    with open("unix_receipt_test.pdf", "wb") as f:
        f.write(buf.read())
    print(f"Receipt saved → unix_receipt_test.pdf")
    print(f"  Total: PKR {sale.total_amount:,.0f}")