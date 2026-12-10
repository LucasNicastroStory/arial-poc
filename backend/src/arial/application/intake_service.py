"""Intake from queue or upload to an active loan (US-01 to US-04, US-21).

Every state change is audited in the same transaction (FR-901). Routes commit; `process` commits
after each document so progress is visible (research R4).
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from arial.adapters.db.models import (
    Contact,
    Document,
    ExtractedField,
    FlagRow,
    Intake,
    Loan,
    User,
)
from arial.agents import classifier, extractor
from arial.agents.schemas import AgentFailed
from arial.application.audit import Actor, AuditWriter
from arial.application.errors import ActivationBlocked, Conflict, Invalid, NotFound
from arial.application.ports import (
    LLM,
    DocumentStore,
    Highlight,
    IntakeQueue,
    NoRecording,
    PageRenderer,
    QueuePackage,
    ServicingLedger,
)
from arial.domain.intake.checks import (
    DocFields,
    FieldValue,
    classification_flag,
    duplicate_type_flags,
    note_terms,
    run_checks,
)
from arial.domain.intake.completeness import CompletenessReport, completeness
from arial.domain.intake.doc_types import DocType
from arial.domain.intake.flags import ACCEPTABLE, Flag, FlagCode
from arial.domain.intake.names import parse_guarantors
from arial.domain.money import money_str
from arial.domain.terms import parse_bool, parse_int

MAX_FILES = 20
MAX_BYTES = 25 * 1024 * 1024
EDITABLE = ("UPLOADED", "INCOMPLETE")
PROCESSING = ("CLASSIFYING", "EXTRACTING")
DOC_LEVEL = (FlagCode.LOW_CLASSIFICATION_CONFIDENCE, FlagCode.DUPLICATE_REQUIRED_TYPE)
CONFIDENCE_FLAGS = (FlagCode.LOW_CONFIDENCE, FlagCode.SOURCE_NOT_FOUND)


@dataclass(frozen=True)
class Adapters:
    documents: DocumentStore
    pages: PageRenderer
    queue: IntakeQueue
    ledger: ServicingLedger
    llm: LLM


@dataclass(frozen=True)
class QueueEntry:
    package: QueuePackage
    state: str  # WAITING, IN_PROGRESS, ACTIVATED
    intake_id: uuid.UUID | None
    intake_status: str | None
    loan_id: uuid.UUID | None


class IntakeService:
    def __init__(self, session: Session, adapters: Adapters, audit: AuditWriter) -> None:
        self.s = session
        self.a = adapters
        self.audit = audit
        self._system = Actor.system()

    # ---------------------------------------------------------------- queue (US-21, FR-113)

    def queue(self) -> list[QueueEntry]:
        entries = []
        for package in self.a.queue.packages():
            intake = self._live_intake_for(package.key)
            if intake is None:
                entries.append(QueueEntry(package, "WAITING", None, None, None))
            else:
                state = "ACTIVATED" if intake.status == "ACTIVE" else "IN_PROGRESS"
                entries.append(QueueEntry(package, state, intake.id, intake.status, intake.loan_id))
        return entries

    def start_from_queue(self, key: str, actor: Actor, *, allow_seeded: bool = False) -> Intake:
        package = self.a.queue.package(key)
        if package is None or not (package.in_queue or allow_seeded):
            raise NotFound(f"No package {key!r} is waiting for intake.")
        existing = self._live_intake_for(key)
        if existing is not None:
            what = "activated" if existing.status == "ACTIVE" else "already in progress"
            raise Conflict(f"{package.borrower} is {what} (intake {existing.id}).")
        intake = Intake(id=uuid.uuid4(), status="UPLOADED", queue_key=key, created_by=actor.id)
        self.s.add(intake)
        self.s.flush()
        self.audit.record(
            actor,
            "INTAKE_STARTED",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after={"queue_key": key, "borrower": package.borrower, "files": len(package.files)},
        )
        for f in package.files:
            self._add_document(intake, f.filename, self.a.queue.read(key, f.filename), actor)
        return intake

    # ---------------------------------------------------------------- upload (US-01, FR-101/102)

    def create(self, actor: Actor) -> Intake:
        intake = Intake(id=uuid.uuid4(), status="UPLOADED", created_by=actor.id)
        self.s.add(intake)
        self.s.flush()
        self.audit.record(
            actor, "INTAKE_CREATED", entity="intake", entity_id=intake.id, intake_id=intake.id
        )
        return intake

    def upload(self, intake_id: uuid.UUID, filename: str, data: bytes, actor: Actor) -> Document:
        intake = self.get(intake_id, lock=True)
        if intake.status not in EDITABLE:
            raise Conflict(f"Files cannot be added while the intake is {intake.status}.")
        return self._add_document(intake, filename, data, actor)

    def _add_document(
        self, intake: Intake, filename: str, data: bytes, actor: Actor, *, late: bool = False
    ) -> Document:
        name = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1][:255] or "document.pdf"
        if len(self.documents(intake.id)) >= MAX_FILES:
            raise Invalid(f"{name}: an intake holds at most {MAX_FILES} files.")
        if not data:
            raise Invalid(f"{name}: the file is empty.")
        if len(data) > MAX_BYTES:
            raise Invalid(f"{name}: over 25 MB.")
        try:
            pages = self.a.pages.page_count(data)
        except ValueError as exc:
            raise Invalid(f"{name}: not a PDF.") from exc
        stored = self.a.documents.put(data)
        duplicate = self.s.scalar(
            select(Document).where(
                Document.intake_id == intake.id, Document.sha256 == stored.sha256
            )
        )
        if duplicate is not None:
            raise Invalid(f"{name}: duplicate of {duplicate.filename}, already in this intake.")
        doc = Document(
            id=uuid.uuid4(),
            intake_id=intake.id,
            filename=name,
            size_bytes=stored.size,
            sha256=stored.sha256,
            storage_key=stored.key,
            page_count=pages,
            state="PENDING",
            late_arrival=late,
            added_by=actor.id,
        )
        self.s.add(doc)
        self.s.flush()
        self.audit.record(
            actor,
            "DOCUMENT_UPLOADED",
            entity="document",
            entity_id=doc.id,
            intake_id=intake.id,
            after={"filename": name, "sha256": stored.sha256, "pages": pages, "late": late},
        )
        return doc

    # ---------------------------------------------------------------- late files (FR-114)

    def late_files_available(self, intake: Intake) -> list[tuple[str, str]]:
        if intake.queue_key is None or intake.submitted_at is None:
            return []
        if intake.status in ("ACTIVE", "DECLINED"):
            return []
        package = self.a.queue.package(intake.queue_key)
        if package is None:
            return []
        have = {d.filename for d in self.documents(intake.id)}
        return [(f.filename, f.doc_type_hint) for f in package.held_back if f.filename not in have]

    def add_late_files(self, intake_id: uuid.UUID, actor: Actor) -> list[Document]:
        intake = self.get(intake_id, lock=True)
        available = self.late_files_available(intake)
        if not available:
            raise Conflict("No late-arriving files are waiting for this intake.")
        if intake.status not in EDITABLE:
            raise Conflict(f"Files cannot be added while the intake is {intake.status}.")
        assert intake.queue_key is not None
        docs = [
            self._add_document(
                intake, name, self.a.queue.read(intake.queue_key, name), actor, late=True
            )
            for name, _ in available
        ]
        self.audit.record(
            actor,
            "LATE_FILES_ADDED",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after={"files": [d.filename for d in docs]},
        )
        return docs

    # ---------------------------------------------------------------- submit and process

    def submit(self, intake_id: uuid.UUID, actor: Actor) -> Intake:
        intake = self.get(intake_id, lock=True)
        if intake.status not in EDITABLE:
            raise Conflict(f"The intake is {intake.status} and cannot be submitted.")
        docs = self.documents(intake.id)
        if not docs:
            raise Invalid("Upload at least one PDF before submitting.")
        if not any(d.state == "PENDING" for d in docs):
            raise Conflict("Add the missing documents before submitting again.")
        intake.status = "CLASSIFYING"
        intake.submitted_at = intake.submitted_at or dt.datetime.now(dt.UTC)
        self.audit.record(
            actor,
            "INTAKE_SUBMITTED",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after={"new_files": [d.filename for d in docs if d.state == "PENDING"]},
        )
        return intake

    def retry(self, intake_id: uuid.UUID, actor: Actor) -> Intake:
        intake = self.get(intake_id, lock=True)
        failed = [d for d in self.documents(intake.id) if d.state == "FAILED"]
        stuck = intake.status in PROCESSING
        if not failed and not stuck:
            raise Conflict("Nothing to retry.")
        for d in failed:
            d.state = "PENDING" if d.doc_type is None else "CLASSIFIED"
            d.failure_reason = None
        if intake.status not in PROCESSING:
            intake.status = "CLASSIFYING"
        self.audit.record(
            actor,
            "INTAKE_RETRIED",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after={"files": [d.filename for d in failed]},
        )
        return intake

    def process(self, intake_id: uuid.UUID, actor: Actor) -> None:
        """Classify new documents, check completeness, extract, run checks. Commits as it goes."""
        intake = self.get(intake_id)
        if intake.status not in PROCESSING:
            return
        # Steps taken by ARIAL itself are audited as `system`, or as `seed` when seeding.
        self._system = actor if actor.type == "SYSTEM" else Actor.system()
        # 1. Classify (FR-103)
        for doc in self.documents(intake.id):
            if doc.state == "PENDING":
                self._classify(intake, doc)
                self.s.commit()
        docs = self.documents(intake.id)
        # 2. Document-level review (BR-102 classification threshold, duplicate required types)
        if self._document_flags(intake, docs):
            intake.status = "CLASSIFICATION_REVIEW"
            self.s.commit()
            return
        # 3. Completeness before extraction (BR-101)
        report = completeness(self._types(docs))
        if not report.complete:
            self._incomplete(intake, report, actor)
            return
        # 4. Extract (FR-105)
        intake.status = "EXTRACTING"
        self.s.commit()
        for doc in self.documents(intake.id):
            if doc.state == "CLASSIFIED" and doc.doc_type != DocType.OTHER:
                self._extract(intake, doc)
                self.s.commit()
        docs = self.documents(intake.id)
        if any(d.state == "FAILED" for d in docs if d.doc_type in _REQUIRED_NAMES):
            return  # wait for Retry
        # 5. Completeness again, now that guarantors are known (BR-101)
        report = self._completeness_after_extraction(intake, docs)
        if not report.complete:
            self._incomplete(intake, report, actor)
            return
        # 6. Checks (FR-106) and review
        flags = self._sync_flags(intake, actor, corrected_field=None)
        intake.status = "DATA_REVIEW"
        intake.completeness = _report_json(report)
        self.audit.record(
            self._system,
            "CHECKS_RUN",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after={"open_flags": [f.code for f in flags]},
        )
        self.s.commit()

    def _classify(self, intake: Intake, doc: Document) -> None:
        try:
            out = classifier.classify(self.a.llm, self.a.documents.get(doc.storage_key))
        except (NoRecording, AgentFailed) as exc:
            doc.state, doc.failure_reason = "FAILED", str(exc)
            self.audit.record(
                self._system,
                "DOCUMENT_FAILED",
                entity="document",
                entity_id=doc.id,
                intake_id=intake.id,
                after={"step": "classify", "reason": str(exc)},
            )
            return
        doc.doc_type = out.value.doc_type
        doc.doc_type_confidence = Decimal(str(out.value.confidence))
        doc.state = "SKIPPED" if doc.doc_type == DocType.OTHER else "CLASSIFIED"
        self.audit.record(
            self._system,
            "DOCUMENT_CLASSIFIED",
            entity="document",
            entity_id=doc.id,
            intake_id=intake.id,
            after={**out.value.model_dump(), "filename": doc.filename, "recording": out.source},
            agent=out.run,
        )

    def _document_flags(self, intake: Intake, docs: Sequence[Document]) -> bool:
        """Raise document-level flags; True while any is open."""
        wanted: list[Flag] = []
        for d in docs:
            if d.doc_type is None or d.doc_type_confirmed_by:
                continue
            assert d.doc_type_confidence is not None
            flag = classification_flag(str(d.id), d.filename, d.doc_type_confidence)
            if flag:
                wanted.append(flag)
        typed = [
            (str(d.id), DocType(d.doc_type), d.filename)
            for d in docs
            if d.doc_type and not d.doc_type_confirmed_by
        ]
        wanted += duplicate_type_flags(typed)
        existing = {(f.code, str(f.document_id)) for f in self._flags(intake.id) if f.document_id}
        for flag in wanted:
            if (flag.code, flag.doc_id) not in existing:
                assert flag.doc_id is not None
                self.s.add(
                    FlagRow(
                        id=uuid.uuid4(),
                        intake_id=intake.id,
                        code=flag.code,
                        rule=flag.rule,
                        message=flag.message,
                        document_id=uuid.UUID(flag.doc_id),
                        related_field_ids=[],
                        status="OPEN",
                    )
                )
        self.s.flush()
        return any(f.status == "OPEN" and f.document_id for f in self._flags(intake.id))

    def confirm_type(
        self, intake_id: uuid.UUID, document_id: uuid.UUID, doc_type: str, actor: Actor
    ) -> Document:
        intake = self.get(intake_id, lock=True)
        if intake.status not in ("CLASSIFICATION_REVIEW", "UPLOADED", "INCOMPLETE"):
            raise Conflict(f"Document types cannot be changed while the intake is {intake.status}.")
        doc = self._document(intake.id, document_id)
        try:
            new_type = DocType(doc_type)
        except ValueError as exc:
            raise Invalid(f"Unknown document type {doc_type!r}.") from exc
        before = doc.doc_type
        doc.doc_type = new_type
        doc.doc_type_confirmed_by = actor.id
        if doc.state in ("CLASSIFIED", "SKIPPED"):
            doc.state = "SKIPPED" if new_type == DocType.OTHER else "CLASSIFIED"
        for f in self._flags(intake.id):
            if f.document_id == doc.id and f.status == "OPEN":
                self._close(f, "CONFIRMED", actor, reason=None)
        self.audit.record(
            actor,
            "DOCUMENT_TYPE_CONFIRMED",
            entity="document",
            entity_id=doc.id,
            intake_id=intake.id,
            before={"doc_type": before},
            after={"doc_type": new_type},
        )
        if intake.status == "CLASSIFICATION_REVIEW" and not any(
            f.status == "OPEN" and f.document_id for f in self._flags(intake.id)
        ):
            intake.status = "CLASSIFYING"  # caller schedules processing to resume
        return doc

    def _incomplete(self, intake: Intake, report: CompletenessReport, actor: Actor) -> None:
        intake.status = "INCOMPLETE"
        intake.completeness = _report_json(report)
        self.audit.record(
            self._system,
            "INTAKE_INCOMPLETE",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            after=_report_json(report),
        )
        self.s.commit()

    def _completeness_after_extraction(
        self, intake: Intake, docs: Sequence[Document]
    ) -> CompletenessReport:
        values = self._values_by_type(intake.id)
        named = parse_guarantors(values.get(DocType.LOAN_AGREEMENT, {}).get("guarantors_named"))
        found = [
            v["guarantor_name"]
            for t, v in self._all_values(intake.id)
            if t == DocType.GUARANTY and v.get("guarantor_name")
        ]
        return completeness(self._types(docs), guarantors_named=named, guarantors_found=found)

    def _extract(self, intake: Intake, doc: Document) -> None:
        pdf = self.a.documents.get(doc.storage_key)
        assert doc.doc_type is not None
        try:
            out = extractor.extract(self.a.llm, pdf, doc.doc_type)
        except (NoRecording, AgentFailed) as exc:
            doc.state, doc.failure_reason = "FAILED", str(exc)
            self.audit.record(
                self._system,
                "DOCUMENT_FAILED",
                entity="document",
                entity_id=doc.id,
                intake_id=intake.id,
                after={"step": "extract", "reason": str(exc)},
            )
            return
        located = self.a.pages.locate_many(pdf, [(f.page, f.source_text) for f in out.value.fields])
        for f, hit in zip(out.value.fields, located, strict=True):
            self.s.add(
                ExtractedField(
                    id=uuid.uuid4(),
                    intake_id=intake.id,
                    document_id=doc.id,
                    doc_type=doc.doc_type,
                    key=f.key,
                    label=f.label,
                    value_type=f.type,
                    value=f.value,
                    original_value=f.value,
                    confidence=Decimal(str(f.confidence)),
                    page=f.page,
                    source_text=f.source_text,
                    source_found=hit is not None,
                    highlight=_highlight_json(hit),
                )
            )
        doc.state = "EXTRACTED"
        self.s.flush()
        self.audit.record(
            self._system,
            "FIELDS_EXTRACTED",
            entity="document",
            entity_id=doc.id,
            intake_id=intake.id,
            after={
                "filename": doc.filename,
                "fields": len(out.value.fields),
                "source_not_found": [
                    f.key for f, h in zip(out.value.fields, located, strict=True) if h is None
                ],
                "recording": out.source,
            },
            agent=out.run,
        )

    # ---------------------------------------------------------------- flags (US-03)

    def _sync_flags(
        self, intake: Intake, actor: Actor, corrected_field: ExtractedField | None
    ) -> list[FlagRow]:
        """Bring field-level flags in line with the current values (research R7)."""
        fields = self.fields(intake.id)
        by_ref = {(str(f.document_id), f.key): f for f in fields}
        docs = [
            DocFields(
                doc_id=str(d.id),
                doc_type=DocType(d.doc_type),
                fields={
                    f.key: FieldValue(f.value, f.confidence, f.label, f.value_type)
                    for f in fields
                    if f.document_id == d.id
                },
            )
            for d in self.documents(intake.id)
            if d.state == "EXTRACTED" and d.doc_type
        ]
        wanted: dict[tuple[str, str, uuid.UUID], tuple[Flag, ExtractedField, list[uuid.UUID]]] = {}
        for flag in run_checks(docs):
            if flag.primary is None:
                continue
            primary = by_ref[(flag.primary.doc_id, flag.primary.key)]
            related = [
                by_ref[(r.doc_id, r.key)].id for r in flag.related if (r.doc_id, r.key) in by_ref
            ]
            wanted[(flag.code, flag.rule, primary.id)] = (flag, primary, related)
        for f in fields:  # research R3: source text not found on its page
            if not f.source_found:
                flag = Flag(
                    FlagCode.SOURCE_NOT_FOUND,
                    "R3",
                    f"The source text for {f.label} was not found on page {f.page}.",
                    primary=None,
                )
                wanted[(flag.code, flag.rule, f.id)] = (flag, f, [])

        current = [f for f in self._flags(intake.id) if f.primary_field_id is not None]
        open_keys = {(f.code, f.rule, f.primary_field_id) for f in current if f.status == "OPEN"}
        for row in current:
            key = (row.code, row.rule, row.primary_field_id)
            if row.status == "OPEN" and key not in wanted and row.code not in CONFIDENCE_FLAGS:
                self._close(row, "CORRECTED", actor, reason=None)
        for key, (flag, primary, related) in wanted.items():
            if key in open_keys:
                continue
            resolved_before = [
                r
                for r in current
                if (r.code, r.rule, r.primary_field_id) == key and r.status == "RESOLVED"
            ]
            if resolved_before:
                if flag.code in CONFIDENCE_FLAGS:
                    continue  # confidence does not change when a value is corrected
                involved = {primary.id, *related}
                if corrected_field is None or corrected_field.id not in involved:
                    continue  # still resolved: nothing it depends on has changed
            self.s.add(
                FlagRow(
                    id=uuid.uuid4(),
                    intake_id=intake.id,
                    code=flag.code,
                    rule=flag.rule,
                    message=flag.message,
                    primary_field_id=primary.id,
                    related_field_ids=related,
                    status="OPEN",
                )
            )
        self.s.flush()
        return [f for f in self._flags(intake.id) if f.status == "OPEN"]

    def resolve_flag(
        self,
        intake_id: uuid.UUID,
        flag_id: uuid.UUID,
        action: str,
        actor: Actor,
        *,
        value: str | None = None,
        reason: str | None = None,
    ) -> FlagRow:
        intake = self.get(intake_id, lock=True)
        if intake.status != "DATA_REVIEW":
            raise Conflict(f"Flags are resolved in data review; the intake is {intake.status}.")
        flag = self.s.get(FlagRow, flag_id)
        if flag is None or flag.intake_id != intake.id:
            raise NotFound("No such flag on this intake.")
        if flag.status != "OPEN":
            raise Conflict("This flag is already resolved.")
        if flag.document_id is not None:
            raise Invalid("Confirm or change the document type instead.")
        code = FlagCode(flag.code)
        field = self.s.get(ExtractedField, flag.primary_field_id)
        assert field is not None
        if action in ("CONFIRM", "ACCEPT") and code not in ACCEPTABLE:
            raise Invalid(
                "An unsupported term cannot be confirmed or accepted. "
                "Correct the value or decline the intake."
            )
        if action == "CONFIRM":
            self._close(flag, "CONFIRMED", actor, reason=reason)
        elif action == "ACCEPT":
            if not reason or len(reason.strip()) < 3:
                raise Invalid("Give a reason for accepting this value.")
            self._close(flag, "ACCEPTED", actor, reason=reason.strip())
        elif action == "CORRECT":
            if value is None or not value.strip():
                raise Invalid("Enter the corrected value.")
            new_value = _normalise(field.value_type, value.strip())
            before = field.value
            field.value = new_value
            field.corrected_by = actor.id
            field.corrected_at = dt.datetime.now(dt.UTC)
            self.audit.record(
                actor,
                "FIELD_CORRECTED",
                entity="field",
                entity_id=field.id,
                intake_id=intake.id,
                before={"key": field.key, "value": before, "original_value": field.original_value},
                after={"key": field.key, "value": new_value},
            )
            self._close(flag, "CORRECTED", actor, reason=reason)
            for other in self._flags(intake.id):  # the field's confidence flags close too
                if (
                    other.status == "OPEN"
                    and other.primary_field_id == field.id
                    and other.code in CONFIDENCE_FLAGS
                ):
                    self._close(other, "CORRECTED", actor, reason=None)
            self._sync_flags(intake, actor, corrected_field=field)
        else:
            raise Invalid(f"Unknown action {action!r}.")
        return flag

    def _close(self, flag: FlagRow, resolution: str, actor: Actor, reason: str | None) -> None:
        flag.status, flag.resolution, flag.reason = "RESOLVED", resolution, reason
        flag.resolved_by, flag.resolved_at = actor.id, dt.datetime.now(dt.UTC)
        self.audit.record(
            actor,
            "FLAG_RESOLVED",
            entity="flag",
            entity_id=flag.id,
            intake_id=flag.intake_id,
            after={
                "code": flag.code,
                "rule": flag.rule,
                "resolution": resolution,
                "reason": reason,
            },
        )

    # ---------------------------------------------------------------- activate and decline (US-04)

    def activate(self, intake_id: uuid.UUID, actor: Actor) -> Loan:
        intake = self.get(intake_id, lock=True)
        if intake.status == "ACTIVE":
            raise Conflict("This intake has already been activated.")
        if intake.status != "DATA_REVIEW":
            raise ActivationBlocked(f"The intake is {intake.status}; finish data review first.")
        open_flags = [f for f in self._flags(intake.id) if f.status == "OPEN"]
        if open_flags:
            raise ActivationBlocked(f"{len(open_flags)} flag(s) are still open (FR-109).")
        values = self._values_by_type(intake.id)
        note_values = values.get(DocType.PROMISSORY_NOTE, {})
        terms = note_terms(_doc_fields(note_values))
        existing = self.s.scalar(select(Loan).where(Loan.loan_number == terms.loan_number))
        if existing is not None:
            raise Conflict(f"Loan {terms.loan_number} already exists (FR-111).")
        txns = self.a.ledger.get_transactions(terms.loan_number)
        closing = values.get(DocType.CLOSING_STATEMENT, {})
        application = values.get(DocType.LOAN_APPLICATION, {})
        rm = self.s.scalar(select(User).where(User.name == application.get("rm_name")))
        loan = Loan(
            id=uuid.uuid4(),
            loan_number=terms.loan_number,
            borrower_legal_name=terms.borrower_name,
            status="ACTIVE",
            principal=terms.principal,
            annual_rate=terms.annual_rate,
            terms=dict(note_values),
            agreement=dict(values.get(DocType.LOAN_AGREEMENT, {})),
            rm_user_id=rm.id if rm else None,
            funding_date=_date(closing.get("funding_date")) or terms.note_date,
            ledger_linked=txns is not None,
            intake_id=intake.id,
            activated_by=actor.id,
            stage_evaluation="PENDING",
        )
        self.s.add(loan)
        self.s.flush()
        for contact in self._contacts(intake.id, loan.id, rm):
            self.s.add(contact)
        for d in self.documents(intake.id):
            d.loan_id = loan.id
        intake.status, intake.loan_id = "ACTIVE", loan.id
        self.audit.record(
            actor,
            "LOAN_ACTIVATED",
            entity="loan",
            entity_id=loan.id,
            intake_id=intake.id,
            loan_id=loan.id,
            after={
                "loan_number": loan.loan_number,
                "ledger_linked": loan.ledger_linked,
                "ledger_transactions": len(txns or []),
                "stage_evaluation": "PENDING",
            },
        )
        return loan

    def decline(self, intake_id: uuid.UUID, reason: str, actor: Actor) -> Intake:
        intake = self.get(intake_id, lock=True)
        if intake.status in ("ACTIVE", "DECLINED") or intake.status in PROCESSING:
            raise Conflict(f"An intake that is {intake.status} cannot be declined.")
        if not reason or len(reason.strip()) < 3:
            raise Invalid("Give a reason for declining.")
        before = intake.status
        intake.status = "DECLINED"
        intake.declined_by, intake.declined_at = actor.id, dt.datetime.now(dt.UTC)
        intake.decline_reason = reason.strip()
        self.audit.record(
            actor,
            "INTAKE_DECLINED",
            entity="intake",
            entity_id=intake.id,
            intake_id=intake.id,
            before={"status": before},
            after={"status": "DECLINED", "reason": intake.decline_reason},
        )
        return intake

    def _contacts(self, intake_id: uuid.UUID, loan_id: uuid.UUID, rm: User | None) -> list[Contact]:
        out: list[Contact] = []

        def add(role: str, src: dict[str, ExtractedField], **attrs: str | None) -> None:
            if any(attrs.values()):
                out.append(
                    Contact(
                        id=uuid.uuid4(),
                        loan_id=loan_id,
                        role=role,
                        source_field_ids=[f.id for f in src.values()],
                        **attrs,
                    )
                )

        rows = self._field_rows_by_type(intake_id)
        app = rows.get(DocType.LOAN_APPLICATION, [{}])[0]
        note = rows.get(DocType.PROMISSORY_NOTE, [{}])[0]
        agr = rows.get(DocType.LOAN_AGREEMENT, [{}])[0]
        ins = rows.get(DocType.INSURANCE_CERTIFICATE, [{}])[0]

        def v(fs: dict[str, ExtractedField], key: str) -> str | None:
            return fs[key].value if key in fs else None

        def pick(fs: dict[str, ExtractedField], *keys: str) -> dict[str, ExtractedField]:
            return {k: fs[k] for k in keys if k in fs}

        borrower = v(note, "borrower_name")
        add(
            "BORROWER_PRIMARY",
            pick(
                app,
                "primary_name",
                "primary_title",
                "primary_email",
                "primary_phone",
                "business_address",
            ),
            name=v(app, "primary_name"),
            organisation=borrower,
            title=v(app, "primary_title"),
            email=v(app, "primary_email"),
            phone=v(app, "primary_phone"),
            address=v(app, "business_address"),
        )
        add(
            "BORROWER_SECONDARY",
            pick(app, "secondary_name", "secondary_title", "secondary_email", "secondary_phone"),
            name=v(app, "secondary_name"),
            organisation=borrower,
            title=v(app, "secondary_title"),
            email=v(app, "secondary_email"),
            phone=v(app, "secondary_phone"),
        )
        signer = v(note, "signatories")
        if signer:
            name, _, title = signer.partition(",")
            add(
                "SIGNER",
                pick(note, "signatories"),
                name=name.strip(),
                organisation=borrower,
                title=title.strip() or None,
            )
        add(
            "NOTICE_BORROWER",
            pick(agr, "notice_borrower", "notice_borrower_email"),
            organisation=borrower,
            address=v(agr, "notice_borrower"),
            email=v(agr, "notice_borrower_email"),
        )
        add("NOTICE_LENDER", pick(agr, "notice_lender"), address=v(agr, "notice_lender"))
        for g in rows.get(DocType.GUARANTY, []):
            add(
                "GUARANTOR",
                pick(
                    g, "guarantor_name", "guarantor_address", "guarantor_email", "guarantor_phone"
                ),
                name=v(g, "guarantor_name"),
                address=v(g, "guarantor_address"),
                email=v(g, "guarantor_email"),
                phone=v(g, "guarantor_phone"),
            )
        agent = v(ins, "agent_name")
        if agent:
            name, _, org = agent.partition(",")
            add(
                "INSURANCE_AGENT",
                pick(ins, "agent_name", "agent_email", "agent_phone"),
                name=name.strip(),
                organisation=org.strip() or v(ins, "carrier"),
                email=v(ins, "agent_email"),
                phone=v(ins, "agent_phone"),
            )
        if rm is not None:
            add(
                "BANK_RM",
                pick(app, "rm_name"),
                name=rm.name,
                email=rm.email,
                phone=rm.phone,
                title="Relationship manager",
            )
        return out

    # ---------------------------------------------------------------- reads

    def get(self, intake_id: uuid.UUID, *, lock: bool = False) -> Intake:
        query = select(Intake).where(Intake.id == intake_id)
        if lock:
            query = query.with_for_update()
        intake = self.s.scalar(query)
        if intake is None:
            raise NotFound("No such intake.")
        return intake

    def documents(self, intake_id: uuid.UUID) -> list[Document]:
        return list(
            self.s.scalars(
                select(Document)
                .where(Document.intake_id == intake_id)
                .order_by(Document.added_at, Document.filename)
            )
        )

    def fields(self, intake_id: uuid.UUID) -> list[ExtractedField]:
        return list(
            self.s.scalars(select(ExtractedField).where(ExtractedField.intake_id == intake_id))
        )

    def flags(self, intake_id: uuid.UUID) -> list[FlagRow]:
        return self._flags(intake_id)

    def _flags(self, intake_id: uuid.UUID) -> list[FlagRow]:
        return list(
            self.s.scalars(
                select(FlagRow)
                .where(FlagRow.intake_id == intake_id)
                .order_by(FlagRow.created_at, FlagRow.id)
            )
        )

    def _document(self, intake_id: uuid.UUID, document_id: uuid.UUID) -> Document:
        doc = self.s.get(Document, document_id)
        if doc is None or doc.intake_id != intake_id:
            raise NotFound("No such document on this intake.")
        return doc

    def _live_intake_for(self, key: str) -> Intake | None:
        return self.s.scalar(
            select(Intake).where(Intake.queue_key == key, Intake.status != "DECLINED")
        )

    def _types(self, docs: Iterable[Document]) -> list[DocType]:
        return [DocType(d.doc_type) for d in docs if d.doc_type and d.state != "FAILED"]

    def _field_rows_by_type(
        self, intake_id: uuid.UUID
    ) -> dict[str, list[dict[str, ExtractedField]]]:
        out: dict[str, list[dict[str, ExtractedField]]] = {}
        docs = {d.id: d for d in self.documents(intake_id)}
        per_doc: dict[uuid.UUID, dict[str, ExtractedField]] = {}
        for f in self.fields(intake_id):
            per_doc.setdefault(f.document_id, {})[f.key] = f
        for doc_id, fs in per_doc.items():
            doc_type = docs[doc_id].doc_type
            if doc_type:
                out.setdefault(doc_type, []).append(fs)
        return out

    def _all_values(self, intake_id: uuid.UUID) -> list[tuple[str, dict[str, str]]]:
        return [
            (t, {k: f.value for k, f in fs.items()})
            for t, docs in self._field_rows_by_type(intake_id).items()
            for fs in docs
        ]

    def _values_by_type(self, intake_id: uuid.UUID) -> dict[str, dict[str, str]]:
        out: dict[str, dict[str, str]] = {}
        for t, values in self._all_values(intake_id):
            out.setdefault(t, values)  # first document of each type
        return out


_REQUIRED_NAMES = {
    DocType.PROMISSORY_NOTE,
    DocType.LOAN_AGREEMENT,
    DocType.LOAN_APPLICATION,
    DocType.GUARANTY,
}


def _report_json(report: CompletenessReport) -> dict[str, Any]:
    return {
        "found": [str(t) for t in report.found],
        "missing": [{"doc_type": str(m.doc_type), "reason": m.reason} for m in report.missing],
    }


def _highlight_json(hit: Highlight | None) -> dict[str, Any] | None:
    return None if hit is None else asdict(hit)


def _doc_fields(values: dict[str, str]) -> DocFields:
    return DocFields(
        doc_id="note",
        doc_type=DocType.PROMISSORY_NOTE,
        fields={k: FieldValue(v, Decimal(1), k) for k, v in values.items()},
    )


def _date(value: str | None) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _normalise(value_type: str, value: str) -> str:
    """Validate a corrected value for its type and store it in the extraction's format."""
    from arial.domain.dates import parse_date
    from arial.domain.money import parse_money, parse_pct

    try:
        if value_type == "money":
            return money_str(parse_money(value))
        if value_type == "pct":
            return f"{parse_pct(value):f}"
        if value_type == "date":
            return parse_date(value).isoformat()
        if value_type == "int":
            return str(parse_int(value))
        if value_type == "bool":
            return "Yes" if parse_bool(value) else "No"
    except ValueError as exc:
        raise Invalid(f"{value!r} is not a valid {value_type} value.") from exc
    return value
