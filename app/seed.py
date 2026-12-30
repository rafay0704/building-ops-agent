"""Loads the documents of a fictional building operator. Run: uv run python -m app.seed"""

from app.db import connect, embed_documents

ALL = ["tenant", "technician", "manager"]
STAFF = ["technician", "manager"]
MANAGER = ["manager"]

DOCS = [
    ("tenant-guide#water-leak", ALL, "If water is leaking in your apartment, close the main valve under the kitchen sink and report it at once. Leaks are treated as urgent."),
    ("tenant-guide#ac", ALL, "If the air conditioning is not cooling, check that the thermostat is set to cool and the filter is clean. Then open a maintenance request."),
    ("tenant-guide#noise", ALL, "Drilling and renovation work is allowed from 9 AM to 6 PM, Monday to Saturday."),
    ("tenant-guide#parking", ALL, "Each apartment has one parking space. Visitor parking is on level B1 for up to 4 hours."),
    ("sla#response-times", ALL, "Response times: urgent requests within 2 hours, normal requests within 24 hours, cosmetic requests within 5 working days."),
    ("tech-manual#chiller-e47", STAFF, "Chiller error E47 means low refrigerant pressure. Isolate the unit, check for leaks at the flare joints, then recharge with R-410A."),
    ("tech-manual#pump-reset", STAFF, "To reset the booster pump, switch off breaker P3, wait 60 seconds, then switch it on and confirm the pressure reaches 4 bar."),
    ("policy#purchase-limit", STAFF, "Technicians may order parts up to AED 500 without approval. Anything above AED 500 needs a manager's approval before the order is placed."),
    ("finance#vendor-rates", MANAGER, "Contracted rates: CoolFix charges AED 350 per AC visit. AquaPro charges AED 420 per plumbing visit. These rates are confidential."),
    ("hr#overtime", MANAGER, "Overtime budget for maintenance staff is AED 18,000 per month. Each overtime shift needs written approval."),
]


def main() -> None:
    vectors = embed_documents([d[2] for d in DOCS])
    with connect() as conn:
        conn.execute("TRUNCATE chunks RESTART IDENTITY")
        for (source, roles, content), vector in zip(DOCS, vectors):
            conn.execute(
                "INSERT INTO chunks (source, content, allowed_roles, embedding) VALUES (%s, %s, %s, %s)",
                (source, content, roles, vector),
            )
    print(f"loaded {len(DOCS)} chunks")


if __name__ == "__main__":
    main()
