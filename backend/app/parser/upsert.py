from dataclasses import dataclass
from datetime import datetime, time, timedelta

from sqlalchemy.orm import Session

from app.models.economic_event import EconomicEvent
from app.parser.normalize import ParsedEvent


@dataclass(frozen=True)
class UpsertResult:
    parsed: int
    created: int
    updated: int
    skipped: int
    pruned: int = 0
    purged: int = 0
    prune_skipped_reason: str | None = None


# A weekly calendar with fewer events than this is treated as a broken page: nothing is deleted.
MIN_EVENTS_FOR_PRUNE = 5


def upsert_events(
    db: Session,
    events: list[ParsedEvent],
    *,
    prune_source: bool = False,
    keep_impacts: set[str] | None = None,
    min_events_for_prune: int = MIN_EVENTS_FOR_PRUNE,
) -> UpsertResult:
    created = 0
    updated = 0
    skipped = 0
    pruned = 0
    purged = 0
    prune_skipped_reason = None

    # Repeated calendar rows share the same identity, including before the first flush.
    events = list({event.event_hash: event for event in events}.values())
    for event in events:
        existing = db.query(EconomicEvent).filter(EconomicEvent.event_hash == event.event_hash).first()
        values = event.__dict__

        if existing is None:
            db.add(EconomicEvent(**values))
            created += 1
            continue

        changed = False
        for field, value in values.items():
            if getattr(existing, field) != value:
                setattr(existing, field, value)
                changed = True

        if changed:
            updated += 1
        else:
            skipped += 1

    if prune_source:
        if len(events) < min_events_for_prune:
            prune_skipped_reason = f"only {len(events)} events parsed, fewer than {min_events_for_prune}"
        else:
            source = events[0].source
            current_hashes = [event.event_hash for event in events]
            # Only the period covered by the parsed page is pruned (from the start of its first day):
            # older events and other weeks stay.
            covered_from = datetime.combine(min(event.datetime_utc for event in events).date(), time.min)
            covered_until = datetime.combine(max(event.datetime_utc for event in events).date() + timedelta(days=1), time.min)
            pruned = (
                db.query(EconomicEvent)
                .filter(
                    EconomicEvent.source == source,
                    EconomicEvent.datetime_utc >= covered_from,
                    EconomicEvent.datetime_utc < covered_until,
                    EconomicEvent.event_hash.not_in(current_hashes),
                )
                .delete(synchronize_session=False)
            )
            if keep_impacts:
                # Medium and Low events stored by earlier runs are not needed any more (owner decision 3).
                purged = (
                    db.query(EconomicEvent)
                    .filter(EconomicEvent.source == source, EconomicEvent.impact.not_in(keep_impacts))
                    .delete(synchronize_session=False)
                )

    db.commit()

    return UpsertResult(
        parsed=len(events),
        created=created,
        updated=updated,
        skipped=skipped,
        pruned=pruned,
        purged=purged,
        prune_skipped_reason=prune_skipped_reason,
    )
