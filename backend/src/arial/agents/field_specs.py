"""AG-02 field lists per document type (02 section 10.2), in extraction order."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    value_type: str  # text, date, money, pct, int, bool


FIELD_SPECS: dict[str, tuple[FieldSpec, ...]] = {
    "PROMISSORY_NOTE": (
        FieldSpec("loan_number", "Loan number", "text"),
        FieldSpec("note_date", "Note date", "date"),
        FieldSpec("borrower_name", "Borrower", "text"),
        FieldSpec("lender_name", "Lender", "text"),
        FieldSpec("principal", "Principal", "money"),
        FieldSpec("rate_type", "Rate type", "text"),
        FieldSpec("annual_rate", "Interest rate", "pct"),
        FieldSpec("day_count", "Day count", "text"),
        FieldSpec("payment_frequency", "Payment frequency", "text"),
        FieldSpec("stated_installment", "Stated installment", "money"),
        FieldSpec("first_payment_date", "First payment date", "date"),
        FieldSpec("payment_day", "Payment day of month", "int"),
        FieldSpec("installments", "Number of installments", "int"),
        FieldSpec("amort_months", "Amortization period (months)", "int"),
        FieldSpec("maturity_date", "Maturity date", "date"),
        FieldSpec("balloon", "Balloon at maturity", "bool"),
        FieldSpec("late_charge_pct", "Late charge", "pct"),
        FieldSpec("grace_days", "Grace period (days)", "int"),
        FieldSpec("default_rate_increment", "Default rate increment", "pct"),
        FieldSpec("prepayment_terms", "Prepayment", "text"),
        FieldSpec("signatories", "Signed by", "text"),
    ),
    "LOAN_AGREEMENT": (
        FieldSpec("agreement_date", "Agreement date", "date"),
        FieldSpec("borrower_name", "Borrower", "text"),
        FieldSpec("loan_amount", "Loan amount", "money"),
        FieldSpec("guarantors_named", "Guarantors", "text"),
        FieldSpec("collateral_summary", "Collateral", "text"),
        FieldSpec("covenants", "Financial covenants", "text"),
        FieldSpec("reporting_requirements", "Reporting requirements", "text"),
        FieldSpec("insurance_requirements", "Insurance requirements", "text"),
        FieldSpec("events_of_default", "Events of default", "text"),
        FieldSpec("cure_days", "Payment-default cure period (days)", "int"),
        FieldSpec("notice_borrower", "Notice address: borrower", "text"),
        FieldSpec("notice_borrower_email", "Notice email: borrower", "text"),
        FieldSpec("notice_lender", "Notice address: lender", "text"),
        FieldSpec("governing_law", "Governing law", "text"),
    ),
    "LOAN_APPLICATION": (
        FieldSpec("borrower_name", "Borrower legal name", "text"),
        FieldSpec("trade_name", "Trade name", "text"),
        FieldSpec("tax_id", "Tax ID", "text"),
        FieldSpec("entity_type", "Entity type", "text"),
        FieldSpec("industry_code", "Industry (NAICS)", "text"),
        FieldSpec("business_address", "Business address", "text"),
        FieldSpec("primary_name", "Primary contact", "text"),
        FieldSpec("primary_title", "Primary contact title", "text"),
        FieldSpec("primary_email", "Primary contact email", "text"),
        FieldSpec("primary_phone", "Primary contact phone", "text"),
        FieldSpec("secondary_name", "Secondary contact", "text"),
        FieldSpec("secondary_title", "Secondary contact title", "text"),
        FieldSpec("secondary_email", "Secondary contact email", "text"),
        FieldSpec("secondary_phone", "Secondary contact phone", "text"),
        FieldSpec("rm_name", "Relationship manager", "text"),
    ),
    "GUARANTY": (
        FieldSpec("guarantor_name", "Guarantor", "text"),
        FieldSpec("borrower_name", "Borrower", "text"),
        FieldSpec("guarantor_type", "Guarantor type", "text"),
        FieldSpec("guaranty_limit", "Guaranty limit", "text"),
        FieldSpec("guarantor_address", "Guarantor address", "text"),
        FieldSpec("guarantor_email", "Guarantor email", "text"),
        FieldSpec("guarantor_phone", "Guarantor phone", "text"),
        FieldSpec("guaranty_date", "Guaranty date", "date"),
    ),
    "SECURITY_AGREEMENT": (
        FieldSpec("borrower_name", "Debtor", "text"),
        FieldSpec("collateral_description", "Collateral", "text"),
        FieldSpec("ucc_filing", "UCC filing", "text"),
    ),
    "INSURANCE_CERTIFICATE": (
        FieldSpec("insured_name", "Insured", "text"),
        FieldSpec("carrier", "Carrier", "text"),
        FieldSpec("policy_number", "Policy number", "text"),
        FieldSpec("coverage_type", "Coverage", "text"),
        FieldSpec("effective_date", "Policy effective", "date"),
        FieldSpec("expiry_date", "Policy expiry", "date"),
        FieldSpec("loss_payee", "Lender is loss payee", "bool"),
        FieldSpec("agent_name", "Agent", "text"),
        FieldSpec("agent_email", "Agent email", "text"),
        FieldSpec("agent_phone", "Agent phone", "text"),
    ),
    "CLOSING_STATEMENT": (
        FieldSpec("borrower_name", "Borrower", "text"),
        FieldSpec("funding_date", "Funding date", "date"),
        FieldSpec("amount_disbursed", "Amount disbursed", "money"),
        FieldSpec("closing_fees", "Closing fees", "money"),
    ),
}
