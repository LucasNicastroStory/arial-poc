"""WeasyPrint renderer for the notice of default (BR-404, FR-406)."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from arial.domain.default import Notice
from arial.domain.factcheck import display_date
from arial.domain.money import money_display

TEMPLATES = Path(__file__).resolve().parent / "templates"
_env = Environment(
    loader=FileSystemLoader(TEMPLATES),
    autoescape=select_autoescape(["html"]),
    keep_trailing_newline=True,
)


class WeasyNoticeRenderer:
    def html(self, n: Notice) -> str:
        return _env.get_template("notice_of_default.html").render(
            n=n,
            notice_date=display_date(n.notice_date),
            note_date=display_date(n.note_date) if n.note_date else "on file",
            principal=money_display(n.original_principal),
            rows=n.rows(),
            late=money_display(n.late_charges),
            total=money_display(n.total),
            cure=f"{n.cure_days} days"
            if n.cure_days is not None
            else "the cure period in the Loan Agreement",
            rate=f"{n.default_rate:.2f}%" if n.default_rate is not None else "set in the Note",
        )

    def pdf(self, n: Notice) -> bytes:
        from weasyprint import HTML

        data: bytes = HTML(string=self.html(n)).write_pdf()
        return data
