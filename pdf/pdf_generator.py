"""PDF report generator for the Smart Life Planner.

PDFGenerator renders the plain report-data dicts built by
ReportGenerator into A4 PDFs with reportlab. It works only from the
dicts — it never imports models or services — so the PDF layout stays
independent of the rest of the app.
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from utils.calculations import format_pkr

_HEADER_BG = colors.HexColor("#1F4E79")
_HEADER_TEXT = colors.white
_GRID = colors.HexColor("#9DB2C8")


class PDFGenerator:
    """Render trip and monthly-budget reports as PDF files."""

    def __init__(self, reports_dir, developer: dict):
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.developer = dict(developer)
        styles = getSampleStyleSheet()
        self._title_style = ParagraphStyle(
            "ReportTitle", parent=styles["Title"], fontSize=22,
            leading=26, alignment=TA_CENTER, spaceAfter=4 * mm)
        self._subtitle_style = ParagraphStyle(
            "ReportSubtitle", parent=styles["Heading1"], fontSize=15,
            leading=19, alignment=TA_CENTER, spaceAfter=3 * mm,
            textColor=_HEADER_BG)
        self._section_style = ParagraphStyle(
            "ReportSection", parent=styles["Heading2"], fontSize=13,
            leading=16, spaceBefore=6 * mm, spaceAfter=2 * mm,
            textColor=_HEADER_BG)
        self._day_style = ParagraphStyle(
            "ReportDay", parent=styles["Heading3"], fontSize=11,
            leading=14, spaceBefore=3 * mm, spaceAfter=1 * mm)
        self._body_style = ParagraphStyle(
            "ReportBody", parent=styles["Normal"], fontSize=10.5,
            leading=14, alignment=TA_LEFT, spaceAfter=1 * mm)
        self._meta_style = ParagraphStyle(
            "ReportMeta", parent=styles["Normal"], fontSize=10,
            leading=13, alignment=TA_CENTER, spaceAfter=1 * mm)
        self._note_style = ParagraphStyle(
            "ReportNote", parent=styles["Normal"], fontSize=9.5,
            leading=13, alignment=TA_LEFT, spaceBefore=6 * mm,
            textColor=colors.HexColor("#555555"))

    # -- page furniture -----------------------------------------------------
    def _footer(self, canvas, doc):
        """Footer on every page: developer credit left, page number right."""
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#555555"))
        left = (f"Developed by {self.developer.get('developer_name', '')} "
                f"| GitHub: {self.developer.get('github_username', '')} "
                f"| {self.developer.get('email', '')}")
        canvas.drawString(15 * mm, 12 * mm, left)
        canvas.drawRightString(A4[0] - 15 * mm, 12 * mm,
                               f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    # -- file handling ------------------------------------------------------
    def _unique_path(self, base_name):
        """A free path in the reports dir; never overwrites an existing file."""
        path = self.reports_dir / base_name
        if not path.exists():
            return path
        stem = path.stem
        suffix = path.suffix
        counter = 2
        while True:
            candidate = self.reports_dir / f"{stem}-{counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def _build(self, filename_base, story):
        """Build the story into a PDF and return its path as a string."""
        path = self._unique_path(filename_base)
        doc = SimpleDocTemplate(
            str(path), pagesize=A4, pageCompression=0,
            title=self.developer.get("app_name", "Smart Life Planner"),
            leftMargin=18 * mm, rightMargin=18 * mm,
            topMargin=18 * mm, bottomMargin=18 * mm)
        doc.build(story, onFirstPage=self._footer,
                  onLaterPages=self._footer)
        return str(path)

    # -- shared story pieces ------------------------------------------------
    def _heading(self, story, app_name, subtitle):
        """Big centred app heading, subtitle, and a divider is not needed."""
        story.append(Paragraph(app_name, self._title_style))
        story.append(Paragraph(subtitle, self._subtitle_style))

    def _detail_table(self, rows):
        """A two-column label/value table with a light grid."""
        table = Table(rows, colWidths=[55 * mm, 119 * mm])
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10.5),
            ("LEADING", (0, 0), (-1, -1), 14),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.5, _GRID),
            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#EAF0F6")),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return table

    def _money_table(self, header, rows):
        """A table with a dark header row and grid lines.

        The four column widths sum to the 174 mm text width
        (A4 minus the 18 mm side margins), so the table never
        overflows the page.
        """
        table = Table([header] + rows,
                      colWidths=[62 * mm, 38 * mm, 38 * mm, 36 * mm],
                      repeatRows=1)
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10.5),
            ("LEADING", (0, 0), (-1, -1), 14),
            ("BACKGROUND", (0, 0), (-1, 0), _HEADER_BG),
            ("TEXTCOLOR", (0, 0), (-1, 0), _HEADER_TEXT),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, _GRID),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return table

    # -- trip report --------------------------------------------------------
    def generate_trip_pdf(self, report_data: dict, filename=None):
        """Render a Pakistan trip plan report to PDF; return its path."""
        if filename is None:
            filename = (f"SmartLifePlanner_Trip_"
                        f"{report_data['report_id']}.pdf")
        breakdown = report_data.get("breakdown", {})
        emergency_pct = breakdown.get("emergency_allowance_pct", 5.0)
        try:
            emergency_pct = float(emergency_pct)
        except (TypeError, ValueError):
            emergency_pct = 5.0
        pct_text = (f"{int(emergency_pct)}"
                    if emergency_pct == int(emergency_pct)
                    else f"{emergency_pct:g}")

        story = []
        self._heading(story, report_data.get("app_name",
                                             "Smart Life Planner"),
                      "Pakistan Trip Plan")
        story.append(Paragraph(
            f"Generated on {report_data.get('generated_at', '')}",
            self._meta_style))
        story.append(Paragraph(
            f"Report ID: {report_data.get('report_id', '')}",
            self._meta_style))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph("Trip Details", self._section_style))
        story.append(self._detail_table([
            ["Destination", str(report_data.get("destination", ""))],
            ["Departure City", str(report_data.get("departure_city", ""))],
            ["Travellers", str(report_data.get("travellers", ""))],
            ["Days", str(report_data.get("days", ""))],
            ["Nights", str(report_data.get("nights", ""))],
            ["Travel Category", str(report_data.get("travel_category", ""))],
            ["Transport Preference",
             str(report_data.get("transport_preference", ""))],
            ["Accommodation Preference",
             str(report_data.get("accommodation_preference", ""))],
        ]))

        story.append(Paragraph("Cost Breakdown", self._section_style))
        cost_rows = [
            ["Transport", format_pkr(breakdown.get("transport", 0))],
            ["Accommodation",
             format_pkr(breakdown.get("accommodation", 0))],
            ["Food", format_pkr(breakdown.get("food", 0))],
            ["Activities", format_pkr(breakdown.get("activities", 0))],
            ["Miscellaneous", format_pkr(breakdown.get("misc", 0))],
            ["Subtotal", format_pkr(breakdown.get("subtotal", 0))],
            [f"Emergency Allowance ({pct_text}%)",
             format_pkr(breakdown.get("emergency_allowance", 0))],
            ["Total Estimated Cost",
             format_pkr(report_data.get("total", 0))],
            ["Cost per Person",
             format_pkr(report_data.get("cost_per_person", 0))],
        ]
        cost_table = Table([["Item", "Amount"]] + cost_rows,
                           colWidths=[110 * mm, 64 * mm], repeatRows=1)
        cost_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10.5),
            ("LEADING", (0, 0), (-1, -1), 14),
            ("BACKGROUND", (0, 0), (-1, 0), _HEADER_BG),
            ("TEXTCOLOR", (0, 0), (-1, 0), _HEADER_TEXT),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, -2), (-1, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, _GRID),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(cost_table)

        story.append(Paragraph("Budget Summary", self._section_style))
        remaining = report_data.get("remaining", 0)
        shortage = report_data.get("shortage", 0)
        if shortage:
            budget_line = (f"Shortage: {format_pkr(shortage)} "
                           f"(over budget)")
        else:
            budget_line = f"Remaining Budget: {format_pkr(remaining)}"
        story.append(self._detail_table([
            ["Budget", format_pkr(report_data.get("budget", 0))],
            ["Remaining / Shortage", budget_line],
            ["Feasibility Status", str(report_data.get("feasibility", ""))],
        ]))

        story.append(Paragraph("Day-wise Itinerary", self._section_style))
        itinerary = report_data.get("itinerary", [])
        if not itinerary:
            story.append(Paragraph("No itinerary available.",
                                   self._body_style))
        for day in itinerary:
            day_no = day.get("day", "")
            title = day.get("title", "")
            story.append(Paragraph(f"Day {day_no}: {title}",
                                   self._day_style))
            details = day.get("details", [])
            if isinstance(details, str):
                details = [details]
            for detail in details:
                story.append(Paragraph(f"\u2022  {detail}",
                                       self._body_style))

        story.append(Paragraph(
            "Note: All costs shown in this report are estimates based on "
            "current standard rates and are not guaranteed prices. Actual "
            "costs may vary depending on season, availability and the "
            "service providers chosen.",
            self._note_style))
        return self._build(filename, story)

    # -- budget report ------------------------------------------------------
    def generate_budget_pdf(self, report_data: dict, filename=None):
        """Render a monthly financial report to PDF; return its path."""
        if filename is None:
            filename = (f"SmartLifePlanner_Budget_"
                        f"{report_data['report_id']}.pdf")

        story = []
        self._heading(story, report_data.get("app_name",
                                             "Smart Life Planner"),
                      "Monthly Financial Report")
        story.append(Paragraph(
            f"Month: {report_data.get('month', '')}",
            self._meta_style))
        story.append(Paragraph(
            f"Generated on {report_data.get('generated_at', '')}",
            self._meta_style))
        story.append(Paragraph(
            f"Report ID: {report_data.get('report_id', '')}",
            self._meta_style))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph("Budget Overview", self._section_style))
        story.append(self._detail_table([
            ["Budget Type", str(report_data.get("budget_type", ""))],
            ["Total Amount", format_pkr(report_data.get("total_amount", 0))],
        ]))

        story.append(Paragraph("Category-wise Breakdown",
                               self._section_style))
        rows = []
        for row in report_data.get("categories", []):
            rows.append([
                str(row.get("category", "")),
                format_pkr(row.get("planned", 0)),
                format_pkr(row.get("actual", 0)),
                format_pkr(row.get("difference", 0)),
            ])
        if not rows:
            rows.append(["No categories", format_pkr(0), format_pkr(0),
                         format_pkr(0)])
        story.append(self._money_table(
            ["Category", "Planned", "Actual", "Difference"], rows))

        story.append(Paragraph("Summary", self._section_style))
        story.append(self._detail_table([
            ["Total Planned",
             format_pkr(report_data.get("total_planned", 0))],
            ["Total Actual",
             format_pkr(report_data.get("total_actual", 0))],
            ["Remaining Balance",
             format_pkr(report_data.get("remaining_balance", 0))],
            ["Savings", format_pkr(report_data.get("savings", 0))],
            ["Savings %",
             f"{report_data.get('savings_percentage', 0):.1f}%"],
            ["Unallocated Amount",
             format_pkr(report_data.get("unallocated_amount", 0))],
        ]))

        story.append(Paragraph("Overspending", self._section_style))
        overspending = report_data.get("overspending_categories", [])
        if overspending:
            for category in overspending:
                story.append(Paragraph(f"\u2022  {category}",
                                       self._body_style))
        else:
            story.append(Paragraph(
                "No overspending \u2014 all categories are within their "
                "planned amounts.", self._body_style))
        return self._build(filename, story)
