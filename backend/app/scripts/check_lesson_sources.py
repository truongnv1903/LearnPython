"""Check active lesson source links.

Run from ``backend`` with:

    python -m app.scripts.check_lesson_sources
"""

from __future__ import annotations

from collections import Counter

from sqlalchemy import select

from app.main import SessionLocal
from app.models import LessonSource, utc_now
from app.source_checker import check_source_url


def main() -> int:
    db = SessionLocal()
    counts: Counter[str] = Counter()
    try:
        sources = db.scalars(
            select(LessonSource)
            .where(LessonSource.is_active.is_(True))
            .order_by(LessonSource.id)
        ).all()
        results_by_url = {}
        for source in sources:
            if source.url not in results_by_url:
                results_by_url[source.url] = check_source_url(
                    source.url, source.domain_approved
                )
            result = results_by_url[source.url]
            source.last_checked_at = utc_now()
            source.check_status = result["status"]
            counts[result["status"]] += 1
            print(
                f"[{result['status']}] lesson={source.lesson_id} "
                f"source={source.id} {source.url}"
            )
        db.commit()
        print(
            f"Checked records: {len(sources)} | unique URLs: {len(results_by_url)} "
            f"| {dict(counts)}"
        )
        return 0 if not counts["UNREACHABLE"] else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
