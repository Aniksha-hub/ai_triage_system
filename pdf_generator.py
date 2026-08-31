from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def generate_pdf(filename, patient, diagnosis, appointment):

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()

    content = []

    content.append(Paragraph("AI Medical Report", styles['Title']))
    content.append(Spacer(1, 20))

    # Patient
    content.append(Paragraph(f"Name: {patient['name']}", styles['Normal']))
    content.append(Paragraph(f"Age: {patient['age']}", styles['Normal']))
    content.append(Paragraph(f"Gender: {patient['gender']}", styles['Normal']))
    content.append(Spacer(1, 20))

    # Risk
    content.append(Paragraph("Health Risk Analysis", styles['Heading2']))
    content.append(Paragraph(f"Risk Level: {diagnosis['risk_level']}", styles['Normal']))
    content.append(Paragraph(f"Risk Score: {diagnosis['risk']}%", styles['Normal']))
    content.append(Paragraph(f"Recommendation: {diagnosis['recommendation']}", styles['Normal']))
    content.append(Spacer(1, 20))

    # Appointment
    content.append(Paragraph("Appointment Details", styles['Heading2']))
    content.append(Paragraph(f"Date: {appointment['date']}", styles['Normal']))
    content.append(Paragraph(f"Time: {appointment['time']}", styles['Normal']))

    doc.build(content)