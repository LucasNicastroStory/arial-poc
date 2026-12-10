# ADR-007: Mailpit for outbound email

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Outreach must really send email in the demo, so the path is real, but nothing may ever reach a real inbox.

## Options considered

- Fake the send in code
- SMTP to a local mail catcher (Mailpit)

## Decision

ARIAL sends over SMTP through a `Mailer` port. In demo and dev, the only allowed hosts are `mailpit`, `localhost` and `127.0.0.1`; the settings and the adapter both refuse anything else. Mailpit shows every message at <http://localhost:8025>.

## Consequences

- The send path is the real one, and the presenter can open each sent email.
- A misconfigured host stops the service at start-up instead of sending mail.
