"""BR-101 completeness. Pure."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from arial.domain.intake.doc_types import ALWAYS_REQUIRED, LABELS, DocType
from arial.domain.intake.names import same_name


@dataclass(frozen=True)
class MissingDocument:
    doc_type: DocType
    reason: str


@dataclass(frozen=True)
class CompletenessReport:
    found: tuple[DocType, ...]
    missing: tuple[MissingDocument, ...]

    @property
    def complete(self) -> bool:
        return not self.missing


def completeness(
    doc_types: Iterable[DocType],
    guarantors_named: Sequence[str] | None = None,
    guarantors_found: Sequence[str] = (),
) -> CompletenessReport:
    """Check the package against BR-101.

    `guarantors_named` is None before the loan agreement has been extracted; the guaranty rule is
    applied once it is known ("checked again after extraction").
    """
    present = [t for t in doc_types if t != DocType.OTHER]
    missing: list[MissingDocument] = []
    for required in ALWAYS_REQUIRED:
        if required not in present:
            label = LABELS[required]
            missing.append(MissingDocument(required, f"No {label} found."))
    for guarantor in guarantors_named or ():
        if not any(same_name(guarantor, found) for found in guarantors_found):
            missing.append(
                MissingDocument(
                    DocType.GUARANTY,
                    f"Loan agreement names {guarantor} as guarantor. No guaranty found.",
                )
            )
    return CompletenessReport(found=tuple(dict.fromkeys(present)), missing=tuple(missing))
