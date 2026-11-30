import argparse

from sqlalchemy import text

from database import SessionLocal


parser = argparse.ArgumentParser()

parser.add_argument(
    "action",
    choices=["list", "approve", "reject"],
)

parser.add_argument("--user-id")
parser.add_argument("--reviewer")
parser.add_argument("--note", default="")

args = parser.parse_args()


with SessionLocal() as db:
    if args.action == "list":
        rows = db.execute(
            text("""
                SELECT user_id, declared_name,
                       status, requested_at
                FROM candidate_verifications
                ORDER BY requested_at DESC
            """)
        ).mappings().all()

        for row in rows:
            print(dict(row))

    else:
        if not args.user_id or not args.reviewer:
            parser.error(
                "--user-id and --reviewer are required."
            )

        if len(args.reviewer) > 150:
            parser.error("Reviewer name too long.")

        if len(args.note) > 500:
            parser.error("Review note too long.")

        status = (
            "verified"
            if args.action == "approve"
            else "rejected"
        )

        confirmation = input(
            f"Confirm {status} for {args.user_id}? "
            "Type YES: "
        )

        if confirmation != "YES":
            raise SystemExit("Cancelled.")

        result = db.execute(
            text("""
                UPDATE candidate_verifications
                SET status = :status,
                    reviewed_at = NOW(),
                    reviewer = :reviewer,
                    review_note = :note
                WHERE user_id = :uid
                  AND status = 'pending'
            """),
            {
                "uid": args.user_id,
                "status": status,
                "reviewer": args.reviewer,
                "note": args.note,
            },
        )

        if result.rowcount != 1:
            db.rollback()
            raise SystemExit(
                "No pending verification found."
            )

        db.commit()

        print("PASS: Verification updated.")
