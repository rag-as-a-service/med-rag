"""
Create Sample PDF for Testing
This script creates a sample lab report PDF for testing the system.
Requires: pip install reportlab
"""
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


def create_sample_pdf(filename="sample_lab_report.pdf"):
    """Create a sample lab report PDF."""
    
    if not HAS_REPORTLAB:
        print("❌ reportlab not installed")
        print("\nTo create PDF programmatically, install reportlab:")
        print("  pip install reportlab")
        print("\nAlternatively, convert sample_lab_report.txt to PDF manually:")
        print("  1. Open sample_lab_report.txt")
        print("  2. Print to PDF or use online converter")
        print("  3. Save as sample_lab_report.pdf")
        return False
    
    print(f"Creating sample PDF: {filename}")
    
    # Create PDF
    doc = SimpleDocTemplate(filename, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Title style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    # Add title
    title = Paragraph("LABORATORY REPORT", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.2*inch))
    
    # Patient info
    patient_info = [
        ['Patient Information:', ''],
        ['Name:', 'John Doe'],
        ['Date of Birth:', '01/15/1980'],
        ['Date of Test:', 'February 25, 2026'],
        ['Order ID:', 'LAB-2026-001234']
    ]
    
    patient_table = Table(patient_info, colWidths=[2*inch, 4*inch])
    patient_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, 0), colors.HexColor('#333333')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    
    elements.append(patient_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # CBC Panel
    cbc_title = Paragraph("<b>COMPLETE BLOOD COUNT (CBC)</b>", styles['Heading2'])
    elements.append(cbc_title)
    elements.append(Spacer(1, 0.1*inch))
    
    cbc_data = [
        ['Test Name', 'Result', 'Unit', 'Reference Range'],
        ['Hemoglobin', '10.2', 'g/dL', '13.0-17.0'],
        ['White Blood Cell Count', '8.5', '10^3/uL', '4.5-11.0'],
        ['Platelet Count', '180', '10^3/uL', '150-400']
    ]
    
    cbc_table = Table(cbc_data, colWidths=[2.5*inch, 1.2*inch, 1.2*inch, 1.5*inch])
    cbc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a90e2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')])
    ]))
    
    elements.append(cbc_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Metabolic Panel
    metabolic_title = Paragraph("<b>METABOLIC PANEL</b>", styles['Heading2'])
    elements.append(metabolic_title)
    elements.append(Spacer(1, 0.1*inch))
    
    metabolic_data = [
        ['Test Name', 'Result', 'Unit', 'Reference Range'],
        ['Glucose', '145', 'mg/dL', '70-100'],
        ['Creatinine', '1.0', 'mg/dL', '0.7-1.3'],
        ['Cholesterol', '185', 'mg/dL', '0-200']
    ]
    
    metabolic_table = Table(metabolic_data, colWidths=[2.5*inch, 1.2*inch, 1.2*inch, 1.5*inch])
    metabolic_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a90e2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')])
    ]))
    
    elements.append(metabolic_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Thyroid Panel
    thyroid_title = Paragraph("<b>THYROID PANEL</b>", styles['Heading2'])
    elements.append(thyroid_title)
    elements.append(Spacer(1, 0.1*inch))
    
    thyroid_data = [
        ['Test Name', 'Result', 'Unit', 'Reference Range'],
        ['TSH', '5.2', 'mIU/L', '0.4-4.0']
    ]
    
    thyroid_table = Table(thyroid_data, colWidths=[2.5*inch, 1.2*inch, 1.2*inch, 1.5*inch])
    thyroid_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a90e2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')])
    ]))
    
    elements.append(thyroid_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Notes
    notes = Paragraph(
        "<b>NOTES:</b><br/>"
        "• Fasting sample collected<br/>"
        "• All tests performed using standard laboratory protocols<br/>"
        "• Results reviewed by Dr. Smith, MD",
        styles['Normal']
    )
    elements.append(notes)
    elements.append(Spacer(1, 0.2*inch))
    
    disclaimer = Paragraph(
        "<i>IMPORTANT: These results should be reviewed with your healthcare provider "
        "for proper interpretation and medical guidance.</i>",
        styles['Normal']
    )
    elements.append(disclaimer)
    
    # Build PDF
    doc.build(elements)
    
    print(f"✅ PDF created successfully: {filename}")
    print(f"\nYou can now test the system with:")
    print(f"  python test_system.py")
    print(f"\nOr start the API and use:")
    print(f'  POST /analyze with {{"pdf_path": "{filename}"}}')
    
    return True


if __name__ == "__main__":
    create_sample_pdf()
