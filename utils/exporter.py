"""Utilitas ekspor laporan ke Excel dan PDF."""
from pathlib import Path
from decimal import Decimal


def _normalize_rows(rows):
    result = []
    for row in rows:
        if hasattr(row, "items"):
            result.append(dict(row))
        else:
            result.append(dict(row))
    return result


def export_excel(path, title, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    records = _normalize_rows(rows)
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan"
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=15)
    if records:
        headers = list(records[0].keys())
        ws.append(headers)
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for row in records:
            ws.append([row.get(h) for h in headers])
        data_last_row = ws.max_row
        for row in ws.iter_rows(min_row=3, max_row=data_last_row):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        # Tambahkan total omzet di bawah data, tetapi jangan masukkan ke area filter.
        if "omzet" in headers and "no_transaksi" in headers and "transaksi" in title.lower():
            summary_row = data_last_row + 1
            ws.cell(summary_row, 1, "TOTAL OMZET")
            omzet_col = headers.index("omzet") + 1
            total_omzet = sum((Decimal(str(row.get("omzet") or 0)) for row in records), Decimal("0"))
            ws.cell(summary_row, omzet_col, float(total_omzet))
            for cell in ws[summary_row]:
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="D9EAF7")
                cell.alignment = Alignment(vertical="center")

        for col_idx, header in enumerate(headers, start=1):
            values = [str(ws.cell(r, col_idx).value or "") for r in range(2, ws.max_row + 1)]
            width = min(max(max((len(v) for v in values), default=10) + 2, len(str(header)) + 2), 42)
            ws.column_dimensions[get_column_letter(col_idx)].width = width
        ws.freeze_panes = "A3"
        ws.auto_filter.ref = f"A2:{get_column_letter(len(headers))}{data_last_row}"
    else:
        ws.append(["Tidak ada data."])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def export_pdf(path, title, rows):
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    records = _normalize_rows(rows)
    headers = list(records[0].keys()) if records else []
    # Laporan transaksi memuat banyak kolom; A3 landscape menjaga tabel tetap terbaca.
    page_size = landscape(A3 if len(headers) > 8 else A4)
    doc = SimpleDocTemplate(
        str(path), pagesize=page_size,
        rightMargin=22, leftMargin=22, topMargin=26, bottomMargin=22
    )
    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle(
        "ReportCell", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=6.5 if len(headers) > 10 else 8, leading=8,
        alignment=TA_LEFT, spaceAfter=0, spaceBefore=0
    )
    header_style = ParagraphStyle(
        "ReportHeader", parent=cell_style, fontName="Helvetica-Bold",
        textColor=colors.white
    )
    story = [Paragraph(escape(str(title)), styles["Title"]), Spacer(1, 12)]
    if records:
        data = [[Paragraph(escape(str(header)).replace("_", " ").title(), header_style) for header in headers]]
        for row in records:
            cells = []
            for header in headers:
                value = row.get(header, "")
                if value is None:
                    value = ""
                text = escape(str(value)).replace("\n", "<br/>")
                cells.append(Paragraph(text, cell_style))
            data.append(cells)

        available_width = page_size[0] - doc.leftMargin - doc.rightMargin
        col_width = available_width / max(len(headers), 1)
        table = Table(data, colWidths=[col_width] * len(headers), repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B8C2CC")),
            ("FONTSIZE", (0, 0), (-1, -1), 6.5 if len(headers) > 10 else 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F8")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("Tidak ada data.", styles["Normal"]))
    doc.build(story)


def export_receipt_pdf(path, header, jasa_rows, spare_rows):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    center = ParagraphStyle("ReceiptCenter", parent=styles["Normal"], alignment=TA_CENTER)
    right = ParagraphStyle("ReceiptRight", parent=styles["Normal"], alignment=TA_RIGHT)
    story = [Paragraph("NOTA PEMBAYARAN SERVIS", styles["Title"]),
             Paragraph("Sistem Informasi Manajemen Bengkel", center), Spacer(1, 10)]
    info = [
        ["No. Pembayaran", str(header["no_pembayaran"])], ["No. Transaksi", str(header["no_transaksi"])],
        ["Tanggal", str(header["tanggal"])], ["Pelanggan", str(header["pelanggan"])],
        ["Kendaraan", f"{header['no_polisi']} - {header['merek']} {header['tipe']}"],
        ["No. HP", str(header["no_hp"])], ["Petugas", str(header["petugas"])],
    ]
    info_table = Table(info, colWidths=[95, 250])
    info_table.setStyle(TableStyle([("FONTSIZE", (0,0),(-1,-1),8), ("VALIGN",(0,0),(-1,-1),"TOP")]))
    story.append(info_table); story.append(Spacer(1, 10))
    rows = [["Rincian", "Qty", "Harga", "Subtotal"]]
    for r in jasa_rows:
        rows.append([str(r["nama"]), str(r["jumlah"]), f"Rp {float(r['harga_jasa']):,.0f}", f"Rp {float(r['subtotal']):,.0f}"])
    for r in spare_rows:
        rows.append([f"Spare part: {r['nama']}", str(r["jumlah"]), f"Rp {float(r['harga_jual']):,.0f}", f"Rp {float(r['subtotal']):,.0f}"])
    if not jasa_rows and not spare_rows: rows.append(["Tidak ada rincian", "-", "-", "-"])
    detail = Table(rows, colWidths=[150, 35, 75, 85], repeatRows=1)
    detail.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#1F4E78")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("GRID",(0,0),(-1,-1),0.35,colors.grey),
        ("FONTSIZE",(0,0),(-1,-1),7),("ALIGN",(1,1),(-1,-1),"RIGHT"),
    ]))
    story.append(detail); story.append(Spacer(1, 10))
    totals = [
        ["Total jasa", f"Rp {float(header['total_jasa']):,.0f}"],
        ["Total spare part", f"Rp {float(header['total_sparepart']):,.0f}"],
        ["Diskon", f"Rp {float(header['diskon']):,.0f}"],
        ["TOTAL", f"Rp {float(header['total']):,.0f}"],
        ["Metode", str(header["metode"])],
        ["Uang diterima", f"Rp {float(header['uang_diterima']):,.0f}"],
        ["Kembalian", f"Rp {float(header['kembalian']):,.0f}"],
    ]
    total_table = Table(totals, colWidths=[150, 195])
    total_table.setStyle(TableStyle([("FONTSIZE",(0,0),(-1,-1),8),("ALIGN",(1,0),(1,-1),"RIGHT"),
                                     ("FONTNAME",(0,3),(-1,3),"Helvetica-Bold"),("LINEABOVE",(0,3),(-1,3),0.8,colors.black)]))
    story.append(total_table); story.append(Spacer(1, 14)); story.append(Paragraph("Terima kasih telah menggunakan layanan bengkel kami.", center))
    SimpleDocTemplate(str(path), pagesize=A5, rightMargin=18, leftMargin=18, topMargin=24, bottomMargin=20).build(story)


def export_laporan_transaksi_pdf(path, title, rows):
    """Ekspor laporan transaksi menjadi ringkasan per transaksi yang mudah dibaca."""
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )

    records = _normalize_rows(rows)
    doc = SimpleDocTemplate(
        str(path), pagesize=A4, rightMargin=34, leftMargin=34,
        topMargin=30, bottomMargin=28
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "TransactionBody", parent=styles["BodyText"], fontSize=8.5,
        leading=11, alignment=TA_LEFT, spaceAfter=2
    )
    small = ParagraphStyle(
        "TransactionSmall", parent=body, fontSize=7.5, leading=9
    )
    heading = ParagraphStyle(
        "TransactionHeading", parent=styles["Heading2"], fontSize=12,
        leading=14, spaceBefore=7, spaceAfter=4, textColor=colors.HexColor("#1F4E78")
    )

    def para(value, style=body):
        text = "-" if value is None or value == "" else str(value)
        text = escape(text).replace("\\n", "<br/>").replace("\n", "<br/>")
        return Paragraph(text, style)

    def money(value):
        try:
            return f"Rp {float(value or 0):,.0f}"
        except (TypeError, ValueError):
            return str(value or "-")

    total_omzet = sum((Decimal(str(row.get("omzet") or 0)) for row in records), Decimal("0"))
    jumlah_lunas = sum(1 for row in records if row.get("status_pembayaran") == "Lunas")
    story = [
        Paragraph(escape(title), styles["Title"]),
        Paragraph(
            f"Dicetak: {__import__('datetime').datetime.now():%d-%m-%Y %H:%M}",
            styles["Normal"]
        ),
        Paragraph(
            f"Jumlah transaksi: {len(records)} &nbsp; | &nbsp; Pembayaran lunas: {jumlah_lunas} "
            f"&nbsp; | &nbsp; Total omzet: Rp {float(total_omzet):,.0f}",
            styles["Normal"]
        ),
        Spacer(1, 10),
    ]

    if not records:
        story.append(Paragraph("Tidak ada transaksi pada periode yang dipilih.", styles["Normal"]))
        doc.build(story)
        return

    for index, row in enumerate(records):
        story.append(Paragraph(
            f"{index + 1}. Transaksi {escape(str(row.get('no_transaksi') or '-'))}",
            heading
        ))

        details = [
            [para("Tanggal masuk", small), para(row.get("tanggal_masuk"), small)],
            [para("Pelanggan", small), para(row.get("pelanggan"), small)],
            [para("No. HP", small), para(row.get("no_hp"), small)],
            [para("Kendaraan", small), para(f"{row.get('no_polisi') or '-'} • {row.get('kendaraan') or '-'} ({row.get('jenis_kendaraan') or '-'})", small)],
            [para("Mekanik", small), para(row.get("mekanik"), small)],
            [para("Status servis", small), para(row.get("status_transaksi"), small)],
            [para("Keluhan pelanggan", small), para(row.get("keluhan"), small)],
        ]
        detail_table = Table(details, colWidths=[112, 390], hAlign="LEFT")
        detail_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C6CDD5")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F6")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(detail_table)

        story.append(Paragraph("Rincian layanan", heading))
        story.append(para(row.get("detail_layanan") or "Tidak ada rincian layanan."))
        story.append(Paragraph("Rincian spare part", heading))
        story.append(para(row.get("detail_sparepart") or "Tidak ada spare part yang tercatat."))

        financial = [
            [para("Biaya dasar", small), para(money(row.get("biaya_dasar")), small),
             para("Total layanan", small), para(money(row.get("total_layanan")), small)],
            [para("Total jasa + biaya dasar", small), para(money(row.get("total_jasa")), small),
             para("Total spare part", small), para(money(row.get("total_sparepart")), small)],
            [para("Diskon", small), para(money(row.get("diskon")), small),
             para("Total biaya", small), para(money(row.get("total_biaya")), small)],
            [para("Metode pembayaran", small), para(row.get("metode_pembayaran"), small),
             para("Status pembayaran", small), para(row.get("status_pembayaran"), small)],
            [para("No. pembayaran", small), para(row.get("no_pembayaran"), small),
             para("Tanggal pembayaran", small), para(row.get("tanggal_pembayaran"), small)],
            [para("Uang diterima", small), para(money(row.get("uang_diterima")), small),
             para("Kembalian", small), para(money(row.get("kembalian")), small)],
            [para("Omzet tercatat", small), para(money(row.get("omzet")), small),
             para("", small), para("", small)],
        ]
        financial_table = Table(
            financial,
            colWidths=[112, 139, 112, 139],
            hAlign="LEFT"
        )
        financial_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C6CDD5")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F6")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EEF2F6")),
            ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(financial_table)
        if index < len(records) - 1:
            story.append(PageBreak())

    doc.build(story)
