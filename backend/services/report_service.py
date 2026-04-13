from io import BytesIO
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class ReportService:
    """Generate PDF reports for dataset analysis results."""

    def __init__(self, static_root: str = "./static"):
        self.static_root = Path(static_root)
        self.styles = getSampleStyleSheet()
        self._register_styles()

    def _register_styles(self) -> None:
        if "SectionTitle" not in self.styles:
            self.styles.add(
                ParagraphStyle(
                    name="SectionTitle",
                    parent=self.styles["Heading2"],
                    fontSize=15,
                    leading=18,
                    spaceAfter=8,
                    textColor=colors.HexColor("#1F3A5F"),
                )
            )

        if "BodyMuted" not in self.styles:
            self.styles.add(
                ParagraphStyle(
                    name="BodyMuted",
                    parent=self.styles["BodyText"],
                    fontSize=10,
                    leading=14,
                    textColor=colors.HexColor("#4B5563"),
                )
            )

    def generate_report(
        self,
        filename: str,
        dataset_name: str,
        summary: Dict,
        insights: List[str],
        chart_paths: Optional[List[str]] = None,
        chart_descriptions: Optional[Dict[str, str]] = None,
    ) -> bytes:
        """Build a PDF report and return the file content as bytes."""
        buffer = BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=36,
            title=filename,
        )

        story = []
        chart_paths = chart_paths or []
        chart_descriptions = chart_descriptions or {}

        story.append(Paragraph("Data Analysis Report", self.styles["Title"]))
        story.append(Spacer(1, 8))
        story.append(Paragraph(f"Dataset: {self._escape(dataset_name)}", self.styles["BodyText"]))
        story.append(Spacer(1, 16))

        story.extend(self._build_summary_section(summary))
        story.extend(self._build_insights_section(insights))
        story.extend(self._build_chart_section(chart_paths, chart_descriptions))

        document.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes

    def _build_summary_section(self, summary: Dict) -> List:
        rows = [Paragraph("Summary", self.styles["SectionTitle"]), Spacer(1, 6)]

        summary_rows = [
            ["Metric", "Value"],
            ["Total Rows", self._format_value(summary.get("total_rows", "N/A"))],
            ["Total Columns", self._format_value(summary.get("total_columns", "N/A"))],
            ["Memory Usage (MB)", self._format_value(summary.get("memory_usage_mb", "N/A"))],
        ]

        table = Table(summary_rows, colWidths=[2.2 * inch, 3.7 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        rows.append(table)
        rows.append(Spacer(1, 12))

        data_types = summary.get("data_types", summary.get("dtypes", {})) or {}
        if data_types:
            rows.append(Paragraph("Column Data Types", self.styles["SectionTitle"]))
            rows.append(Spacer(1, 4))

            type_rows = [["Column", "Type"]]
            for column, dtype in list(data_types.items())[:20]:
                type_rows.append([self._format_value(column), self._format_value(dtype)])

            type_table = Table(type_rows, colWidths=[3.1 * inch, 2.8 * inch])
            type_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            rows.append(type_table)
            rows.append(Spacer(1, 12))

        return rows

    def _build_insights_section(self, insights: Iterable[str]) -> List:
        rows = [Paragraph("Key Insights", self.styles["SectionTitle"]), Spacer(1, 4)]
        cleaned_insights = [insight for insight in insights if insight]

        if not cleaned_insights:
            rows.append(Paragraph("No insights were generated.", self.styles["BodyMuted"]))
            rows.append(Spacer(1, 12))
            return rows

        for insight in cleaned_insights:
            rows.append(Paragraph(f"- {self._escape(insight)}", self.styles["BodyText"]))
            rows.append(Spacer(1, 4))

        rows.append(Spacer(1, 10))
        return rows

    def _build_chart_section(self, chart_paths: List[str], chart_descriptions: Dict[str, str]) -> List:
        rows = [Paragraph("Charts", self.styles["SectionTitle"]), Spacer(1, 4)]

        if not chart_paths:
            rows.append(Paragraph("No charts were generated for this dataset.", self.styles["BodyMuted"]))
            return rows

        for index, chart_path in enumerate(chart_paths, start=1):
            rows.append(Paragraph(f"Chart {index}", self.styles["Heading3"]))
            rows.append(Spacer(1, 4))

            image_path = self._resolve_chart_path(chart_path)
            if image_path and image_path.exists():
                chart_image = Image(str(image_path))
                chart_image._restrictSize(6.4 * inch, 3.8 * inch)
                rows.append(chart_image)
                rows.append(Spacer(1, 6))
            else:
                rows.append(
                    Paragraph(
                        f"Chart image not found: {self._escape(chart_path)}",
                        self.styles["BodyMuted"],
                    )
                )
                rows.append(Spacer(1, 6))

            explanation = chart_descriptions.get(
                chart_path,
                "This chart provides visual context for the dataset and should be reviewed alongside the written insights.",
            )
            rows.append(Paragraph("Chart Explanation", self.styles["Heading4"]))
            rows.append(Spacer(1, 2))
            rows.append(Paragraph(self._escape(explanation), self.styles["BodyText"]))
            rows.append(Spacer(1, 12))

        return rows

    def _resolve_chart_path(self, chart_path: str) -> Optional[Path]:
        if not chart_path:
            return None

        normalized = chart_path.lstrip("/")
        candidate = Path(normalized)
        if candidate.exists():
            return candidate

        if normalized.startswith("static/"):
            return Path(normalized)

        return self.static_root / normalized.replace("static/", "", 1)

    def _format_value(self, value) -> str:
        if value is None:
            return "N/A"
        return self._escape(str(value))

    def _escape(self, value: str) -> str:
        return (
            value.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
