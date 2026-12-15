from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission" / "PROJECT_REPORT.pdf"
NAVY = HexColor("#17324d")
TEAL = HexColor("#167c68")
MUTED = HexColor("#526273")
PALE = HexColor("#eaf3f1")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=23, leading=27, textColor=NAVY, alignment=TA_CENTER, spaceAfter=5))
styles.add(ParagraphStyle(name="SubTitle", parent=styles["Normal"], fontSize=10, leading=14, textColor=MUTED, alignment=TA_CENTER, spaceAfter=12))
styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=TEAL, spaceBefore=9, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.7, leading=12, textColor=HexColor("#263445"), spaceAfter=4))
styles.add(ParagraphStyle(name="Cell", parent=styles["BodyText"], fontSize=7.8, leading=10, textColor=HexColor("#263445")))
styles.add(ParagraphStyle(name="CellHead", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.white))
styles.add(ParagraphStyle(name="Meta", parent=styles["BodyText"], fontSize=8.5, leading=11, textColor=MUTED, alignment=TA_CENTER))


def p(text, style="BodySmall"):
    return Paragraph(text, styles[style])


def footer(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(HexColor("#d7e2e8"))
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "INSURANCE MANAGEMENT SYSTEM  |  PY-FN-005")
    canvas.drawRightString(width - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


story = [Spacer(1, 4 * mm), p("INSURANCE MANAGEMENT SYSTEM", "CoverTitle"), p("PYTHON FULL STACK INTERNSHIP PROJECT REPORT", "SubTitle")]
metadata = [[p("<b>Task</b><br/>PY-FN-005", "Meta"), p("<b>Student code</b><br/>DAS-FN-005", "Meta"), p("<b>Organization</b><br/>Data Alcott Systems", "Meta"), p("<b>Domain</b><br/>Insurance", "Meta")]]
table = Table(metadata, colWidths=[42 * mm, 42 * mm, 58 * mm, 34 * mm])
table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE), ("BOX", (0, 0), (-1, -1), .5, HexColor("#d7e2e8")), ("INNERGRID", (0, 0), (-1, -1), .35, HexColor("#d7e2e8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
story += [table, Spacer(1, 4 * mm)]
story += [p("1. Objective", "Section"), p("This project delivers a web application for organizing core insurance operations: policies, customers, agents, claims, premium payments, renewals, commissions, and reports. It is built for the internship task using Django and MySQL, with separate workspaces for customers, agents, and managers.")]
story += [p("2. Technology stack", "Section")]
rows = [[p("Area", "CellHead"), p("Technology", "CellHead")], [p("Backend", "Cell"), p("Python 3.14, Django 6.1.4, Django REST Framework", "Cell")], [p("Database", "Cell"), p("MySQL 8, Django ORM and migrations; MySQL Workbench for administration", "Cell")], [p("Frontend", "Cell"), p("HTML5, CSS3, Bootstrap 5, JavaScript", "Cell")], [p("Analytics and exports", "Cell"), p("Chart.js, ReportLab (PDF), OpenPyXL (Excel)", "Cell")], [p("Windows database driver", "Cell"), p("mysqlclient where available; PyMySQL compatibility driver where needed", "Cell")]]
table = Table(rows, colWidths=[41 * mm, 135 * mm], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), .35, HexColor("#d7e2e8")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, HexColor("#f6f9fb")]), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
story += [table, p("3. Implemented features", "Section")]
story += [p("<b>Policy and customer management.</b> Managers can create, view, update, search, filter, and delete policies. Records link customers, insurance companies, and optional agents and track type, coverage, premium, dates, payment frequency, and status. Supported types are life, health, auto, property, travel, and business. Company, product, and policyholder records are managed separately.")]
story += [p("<b>Claims processing.</b> Customers submit claims for their own policies and attach supporting documents. Managers review claims, record notes and approved amounts, approve or reject claims, and record payment dates and references. Agents see claims related to policies assigned to them.")]
story += [p("<b>Premiums, renewals, and agents.</b> Payment records track amounts, dates, methods, references, receipts, and status. Renewal records track due dates and premium changes; a renewal action updates the policy. Reminder commands select upcoming premium or renewal dates and use Django email settings. Agent profiles store company, contact, license, and commission-rate details. Policy assignment calculates commission from premium and rate; unpaid amounts update when the premium changes.")]
story += [p("<b>Dashboards, reports, and API.</b> Role-specific dashboards show counts, policy mix, due premiums, claims, and agent performance. Managers export policies, claims, payments, commissions, agents, and renewals to PDF or Excel. Authenticated REST endpoints cover the main company, product, policy, customer, claim, payment, agent, commission, and renewal records.")]

story += [PageBreak(), p("4. Database design", "Section"), p("Django migrations define the relational schema. The built-in user model handles sign-in; foreign keys and one-to-one relationships connect accounts to business records.")]
entities = [("InsuranceCompany", "Insurer reference for products, agents, and policies."), ("InsuranceProduct", "Product catalog entry owned by a company."), ("Policy", "Coverage record linked to customer, company, and optional agent."), ("PolicyHolder", "Contact and personal profile linked to an account and policy."), ("Agent", "Agent profile linked to an account and insurance company."), ("Claim / ClaimDocument", "Claim review and payment outcome; evidence files belong to a claim."), ("PremiumPayment", "Payment record linked to a policy."), ("Commission", "Agent-policy commission, unique for each agent and policy."), ("PolicyRenewal", "Renewal history and new premium linked to a policy.")]
rows = [[p("Model", "CellHead"), p("Role in the system", "CellHead")]] + [[p(name, "Cell"), p(description, "Cell")] for name, description in entities]
table = Table(rows, colWidths=[48 * mm, 128 * mm], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), .35, HexColor("#d7e2e8")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, HexColor("#f6f9fb")]), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
story += [table, p("5. Access control and validation", "Section"), p("Customers, agents, and managers use distinct sign-in routes. Customer and agent sign-up are separate; manager accounts are staff-created. Customer and agent pages and API querysets are scoped to their own records. Non-staff users cannot manage shared records, and customer claims must reference their own policies. Forms, model constraints, authentication, and related-object scoping protect the normal web and API workflows.")]
story += [p("6. Testing and learning outcomes", "Section"), p("The project includes 13 Django workflow tests covering policy CRUD and filters, commission calculation, claim review and payment, document upload, renewals, payment actions, reminders, report exports, authenticated API behavior, account data isolation, registration, and role-specific dashboards. Run them with <font name='Courier'>python manage.py test policies --settings=insurance.test_settings</font>.")]
story += [p("The work applies Django modeling, migrations, and ORM queries; MySQL configuration; authentication and role-based access; CRUD pages and REST serialization; document handling; reminder workflows; dashboard charts; and PDF/Excel generation. It also highlights the need to test access boundaries alongside ordinary create, read, update, and delete paths.")]
story += [p("7. Submission status", "Section"), p("The application is configured for local MySQL use, and demo records can be created with <font name='Courier'>python manage.py seed_demo</font>. Ten supplied desktop screenshots and the YouTube demo link are included in the repository. Mobile screenshots are still needed to complete the desktop-and-mobile requirement. A live deployment, generated MySQL schema dump, and internship blog submission are separate submission steps and are not claimed as complete here."), Spacer(1, 3 * mm), p("<b>Task page:</b> https://www.freeinternships.in/blog/"), p("<b>YouTube demo:</b> <link href='https://www.youtube.com/watch?v=LI_qvhTGSl4' color='#167c68'>https://www.youtube.com/watch?v=LI_qvhTGSl4</link>")]

doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=15 * mm, bottomMargin=21 * mm, title="Insurance Management System - Project Report", author="DAS-FN-005")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Created {OUT} ({OUT.stat().st_size} bytes)")

