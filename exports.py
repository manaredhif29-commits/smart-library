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