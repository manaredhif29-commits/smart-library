import csv
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


def export_csv(rows: list[dict], path: str):
    """Exports a list of dictionaries to a CSV file."""
    if not rows:
        return False
        
    with open(path, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return True


def export_pdf(rows: list[dict], path: str, title: str):
    """Exports a list of dictionaries to a PDF table."""
    if not rows:
        return False

    doc = SimpleDocTemplate(path, pagesize=landscape(letter))
    elements = []
    
    # Title
    styles = getSampleStyleSheet()
    elements.append(Paragraph(title, styles['Title']))
    
    # Table Data
    headers = list(rows[0].keys())
    data = [headers]
    
    for row in rows:
        # Convert all values to strings, handle None
        data.append([str(row.get(h, "")) for h in headers])
        
    # Create Table
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(table)
    doc.build(elements)
    return True

def export_member_statement(member: dict, loans: list[dict], path: str):
    """PDF statement ("relevé") of one member's loans, with totals."""
    from datetime import date
    from reportlab.lib.units import cm

    today = str(date.today())
    active = [l for l in loans if not l.get("return_date")]
    late = [l for l in active if l["due_date"] < today]
    penalties = sum(float(l.get("penalty") or 0) for l in loans)

    doc = SimpleDocTemplate(path, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    el = [Paragraph("Loan Statement", styles["Title"]),
          Paragraph(f"<b>Member:</b> {member.get('name', '')} &nbsp;&nbsp; "
                    f"<b>ID:</b> ADH-{int(member.get('id') or 0):04d} &nbsp;&nbsp; "
                    f"<b>Email:</b> {member.get('email') or '-'} &nbsp;&nbsp; "
                    f"<b>Date:</b> {today}", styles["Normal"]),
          Paragraph("<br/>", styles["Normal"])]

    data = [["Book", "Loan date", "Due date", "Returned", "Status", "Penalty"]]
    for l in loans:
        if l.get("return_date"):
            status = "Returned"
        elif l["due_date"] < today:
            status = "LATE"
        else:
            status = "On loan"
        data.append([l["title"], l["loan_date"], l["due_date"],
                     l.get("return_date") or "-", status, f"{float(l.get('penalty') or 0):.2f}"])
    if len(data) == 1:
        data.append(["No loans", "", "", "", "", ""])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F5F5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    for i, row in enumerate(data[1:], start=1):
        if row[4] == "LATE":
            table.setStyle(TableStyle([("TEXTCOLOR", (4, i), (4, i), colors.red)]))
    el.append(table)
    el.append(Paragraph("<br/>", styles["Normal"]))
    el.append(Paragraph(
        f"<b>Total loans:</b> {len(loans)} &nbsp;&nbsp; <b>Currently borrowed:</b> {len(active)} "
        f"&nbsp;&nbsp; <b>Late:</b> {len(late)} &nbsp;&nbsp; <b>Total penalties:</b> {penalties:.2f}",
        styles["Normal"]))
    doc.build(el)
    return True