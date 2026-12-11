"""Deterministic outreach drafts per alert rule (recorded-mode AG-04). Pure; facts only.

Every amount and date comes from the facts payload, so the BR-305 check passes on an unedited
draft. No draft recommends a credit or default decision (03 section 6, rule 3).
"""

from __future__ import annotations

from dataclasses import dataclass

from arial.domain.brief import Facts


@dataclass(frozen=True)
class Draft:
    subject: str
    body: str


def _past_due_lines(facts: Facts) -> list[str]:
    lines = []
    for f in facts.items:
        if f.key.startswith("pd_") and f.key.endswith("_amount"):
            n = f.key.removeprefix("pd_").removesuffix("_amount")
            due = facts.value(f"pd_{n}_due")
            line = f"- installment {n}: {f.value} due on {due}"
            late = facts.value(f"pd_{n}_late")
            if late:
                line += f", plus a late charge of {late}"
            lines.append(line)
    return lines


def draft_outreach(facts: Facts, rule: str | None) -> Draft:
    v = facts.value
    hello = f"Dear {v('recipient_first_name')},"
    sign = f"Kind regards,\n{v('sender_name')}\n{v('lender_name')}"
    loan = v("loan_number")
    as_of = v("as_of")
    past = _past_due_lines(facts)
    past_block = "\n".join(past)

    if rule == "AL-03":
        first = next(
            (f for f in facts.items if f.key.endswith("_amount") and f.key.startswith("pd_")), None
        )
        n = first.key.removeprefix("pd_").removesuffix("_amount") if first else ""
        late = v(f"pd_{n}_late")
        body = (
            f"{hello}\n\nOur records show that the installment of {v(f'pd_{n}_amount')} due on "
            f"{v(f'pd_{n}_due')} for loan {loan} has not been received"
            + (f", and a late charge of {late} now applies." if late else ".")
            + f"\n\nAs of {as_of}, the total past due is {v('past_due_total')}."
            "\n\nIf the payment is already on its way, thank you. Otherwise, please arrange it or "
            f"call me so we can talk it through.\n\n{sign}"
        )
        return Draft(f"Loan {loan}: payment due {v(f'pd_{n}_due')} is past due", body)

    if rule in ("AL-04", "AL-05", "AL-06"):
        days = v("dpd")
        heading = {
            "AL-04": f"Loan {loan}: account {days} days past due",
            "AL-05": f"Demand for payment: loan {loan}",
            "AL-06": f"Demand for payment: loan {loan}",
        }[rule]
        ask = {
            "AL-04": "Please bring the account current or contact us within five business days.",
            "AL-05": "We ask that you bring the account current or contact us within five "
            "business days to discuss how you will do so.",
            "AL-06": "The account is now under review. Please contact us within five business "
            "days.",
        }[rule]
        body = (
            f"{hello}\n\nAs of {as_of}, loan {loan} is {days} days past due. "
            f"The total past due is {v('past_due_total')}:\n\n{past_block}\n\n{ask}\n\n{sign}"
        )
        return Draft(heading, body)

    if rule == "AL-07":
        balloon = v("balloon_amount")
        body = (
            f"{hello}\n\nLoan {loan} matures on {v('maturity_date')}"
            + (f", when the balloon payment of {balloon} is due." if balloon else ".")
            + f" As of {as_of}, the payoff estimate is {v('payoff')}; this is an estimate, and "
            "we will confirm the exact figure before any payoff.\n\nI would like to talk about "
            "your plans for renewal or repayment. When would suit you?"
            f"\n\n{sign}"
        )
        return Draft(f"Loan {loan}: maturity on {v('maturity_date')}", body)

    if rule == "AL-08":
        expiry = v("insurance_expiry")
        body = (
            f"{hello}\n\nThe insurance certificate on file for loan {loan}, from "
            f"{v('insurance_carrier')}, runs to {expiry}. Please send us a renewed certificate "
            f"that names {v('lender_name')} as loss payee.\n\n{sign}"
        )
        return Draft(f"Loan {loan}: renewed insurance certificate needed", body)

    if rule == "AL-09":
        body = (
            f"{hello}\n\nWhen we spoke, you promised a payment of {v('alert_promised')} by "
            f"{v('alert_promised_by')} on loan {loan}. As of {as_of} we have received "
            f"{v('alert_received')} since then. The total past due is {v('past_due_total')}."
            f"\n\nPlease call me today so we can agree on the next step.\n\n{sign}"
        )
        return Draft(f"Loan {loan}: payment promised by {v('alert_promised_by')}", body)

    if rule == "AL-01":
        body = (
            f"{hello}\n\nWelcome to {v('lender_name')}, and thank you for choosing us for loan "
            f"{loan}. Your first installment of {v('first_amount')} is due on {v('first_due')}. "
            f"I am your relationship manager; please contact me with any question.\n\n{sign}"
        )
        return Draft(f"Welcome to {v('lender_name')}: loan {loan}", body)

    if rule == "AL-02":
        body = (
            f"{hello}\n\nA reminder that the first installment on loan {loan}, "
            f"{v('first_amount')}, is due on {v('first_due')}.\n\n{sign}"
        )
        return Draft(f"Loan {loan}: first installment due {v('first_due')}", body)

    body = f"{hello}\n\nI am writing about loan {loan}."
    if v("next_due"):
        body += f" The next installment, {v('next_amount')}, is due on {v('next_due')}."
    body += f"\n\n{sign}"
    return Draft(f"Loan {loan}", body)
