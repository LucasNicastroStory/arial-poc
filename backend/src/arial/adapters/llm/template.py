"""TemplateWriter: the recorded-mode writer for generated text (research R4).

Deterministic, offline, and built only from the facts payload. Audited as model `template`.
"""

from __future__ import annotations

from arial.application.ports import WrittenBrief
from arial.domain.brief import Facts, template_points

BRIEF_PROMPT_VERSION = "ag03-brief-v1"


class TemplateWriter:
    model_id = "template"
    model_version = "template"

    def brief(self, facts: Facts) -> WrittenBrief:
        return WrittenBrief(
            points=template_points(facts),
            model_id=self.model_id,
            model_version=self.model_version,
            prompt_version=BRIEF_PROMPT_VERSION,
        )
