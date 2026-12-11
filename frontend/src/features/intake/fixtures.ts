import type { Field, Flag, Intake } from "../../api/client";

export function intake(over: Partial<Intake> = {}): Intake {
  return {
    id: "i-c",
    status: "INCOMPLETE",
    queue_key: "C",
    borrower: "Verde Canyon Foods Co.",
    loan_number: "4100-0117",
    created_by: "u-ops-01",
    documents: [
      {
        id: "d1",
        filename: "VerdeCanyon_Promissory_Note.pdf",
        size_bytes: 20000,
        sha256: "a".repeat(64),
        page_count: 3,
        doc_type: "PROMISSORY_NOTE",
        doc_type_confidence: 0.98,
        doc_type_confirmed_by: null,
        state: "EXTRACTED",
        failure_reason: null,
        late_arrival: false,
      },
      {
        id: "d2",
        filename: "VerdeCanyon_Loan_Agreement.pdf",
        size_bytes: 20000,
        sha256: "b".repeat(64),
        page_count: 4,
        doc_type: "LOAN_AGREEMENT",
        doc_type_confidence: 0.97,
        doc_type_confirmed_by: null,
        state: "EXTRACTED",
        failure_reason: null,
        late_arrival: false,
      },
    ],
    late_files_available: [{ filename: "VerdeCanyon_Guaranty.pdf", doc_hint: "GUARANTY" }],
    completeness: {
      found: ["PROMISSORY_NOTE", "LOAN_AGREEMENT"],
      missing: [
        {
          doc_type: "GUARANTY",
          reason:
            "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found.",
        },
      ],
    },
    document_flags: [],
    open_flags: 0,
    can_activate: false,
    processing: false,
    loan_id: null,
    decline_reason: null,
    ...over,
  };
}

export function flag(over: Partial<Flag> = {}): Flag {
  return {
    id: "f1",
    code: "LOW_CONFIDENCE",
    rule: "BR-102",
    message:
      "Grace period was read with confidence 0.84, below 0.90. Check it against the document.",
    status: "OPEN",
    resolution: null,
    reason: null,
    resolved_by: null,
    document_id: null,
    primary_field_id: "x",
    allowed_resolutions: ["CONFIRM", "CORRECT", "ACCEPT"],
    ...over,
  };
}

export function field(over: Partial<Field> = {}): Field {
  return {
    id: "x",
    document_id: "d1",
    doc_type: "PROMISSORY_NOTE",
    filename: "VerdeCanyon_Promissory_Note.pdf",
    key: "grace_days",
    label: "Grace period (days)",
    value_type: "int",
    value: "10",
    original_value: "10",
    corrected: false,
    confidence: 0.84,
    page: 2,
    source_text: "if any installment is not received within 10 days after its due date",
    highlight: {
      page: 2,
      width: 612,
      height: 792,
      boxes: [{ x0: 70, top: 600, x1: 400, bottom: 607 }],
    },
    flags: [flag()],
    ...over,
  };
}
