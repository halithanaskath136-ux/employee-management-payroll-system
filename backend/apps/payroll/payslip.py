"""Builds the payslip PDF with ReportLab."""
import calendar
from io import BytesIO

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor("#1f2a44")
LINE = colors.HexColor("#cfd6e4")


def _money(value):
    return f"Rs. {value:,.2f}"


def build_payslip_pdf(payroll):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=f"Payslip {payroll.employee.employee_id} {payroll.year}-{payroll.month:02d}",
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], textColor=INK, fontSize=18, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=styles["Normal"], textColor=colors.grey, alignment=1, fontSize=10)
    small = ParagraphStyle("small", parent=styles["Normal"], textColor=colors.grey, fontSize=8, alignment=1)

    employee = payroll.employee
    period = f"{calendar.month_name[payroll.month]} {payroll.year}"
    story = [
        Paragraph(settings.COMPANY_NAME, title),
        Paragraph(f"Payslip for {period}", sub),
        Spacer(1, 8 * mm),
    ]

    info = [
        ["Employee ID", employee.employee_id, "Employee name", employee.full_name],
        ["Department", employee.department.name, "Designation", employee.designation],
        ["Date of joining", employee.date_of_joining.strftime("%d %b %Y"), "Pay period", period],
        ["Working days", str(payroll.working_days), "Unpaid days", f"{payroll.unpaid_days:g}"],
    ]
    info_table = Table(info, colWidths=[32 * mm, 52 * mm, 32 * mm, 52 * mm])
    info_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [info_table, Spacer(1, 8 * mm)]

    earnings = [
        ("Basic salary", payroll.basic_salary),
        ("House rent allowance", payroll.hra),
        ("Conveyance allowance", payroll.conveyance_allowance),
        ("Other allowances", payroll.other_allowances),
    ]
    deductions = [
        ("Provident fund", payroll.pf_deduction),
        ("Income tax", payroll.tax_deduction),
        ("Professional tax", payroll.professional_tax),
        ("Other deductions", payroll.other_deductions),
        ("Unpaid-day deduction", payroll.absence_deduction),
    ]
    rows = [["Earnings", "Amount", "Deductions", "Amount"]]
    for i in range(max(len(earnings), len(deductions))):
        e = earnings[i] if i < len(earnings) else ("", None)
        d = deductions[i] if i < len(deductions) else ("", None)
        rows.append([e[0], _money(e[1]) if e[1] is not None else "", d[0], _money(d[1]) if d[1] is not None else ""])
    rows.append(["Gross earnings", _money(payroll.gross_earnings), "Total deductions", _money(payroll.total_deductions)])

    pay_table = Table(rows, colWidths=[44 * mm, 40 * mm, 44 * mm, 40 * mm])
    pay_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("ALIGN", (3, 0), (3, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 0.75, INK),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [pay_table, Spacer(1, 8 * mm)]

    net = Table([["Net salary payable", _money(payroll.net_salary)]], colWidths=[84 * mm, 84 * mm])
    net.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e6f2ef")),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    story += [net, Spacer(1, 10 * mm), Paragraph("This is a computer-generated payslip and does not need a signature.", small)]
    doc.build(story)
    return buffer.getvalue()
