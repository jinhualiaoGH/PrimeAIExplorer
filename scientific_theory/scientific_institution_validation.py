from __future__ import annotations

from .scientific_institution_contracts import (
    ScientificInstitutionRecord,
)


def validate_scientific_institution_record(
    institution: ScientificInstitutionRecord,
) -> None:
    ids = [
        mission.mission_id
        for mission in institution.missions
    ]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "duplicate mission_id in scientific institution."
        )

    known = set(ids)

    for mission in institution.missions:
        if mission.mission_id in mission.complementary_mission_ids:
            raise ValueError(
                "mission cannot complement itself."
            )

        if mission.mission_id in mission.conflicting_mission_ids:
            raise ValueError(
                "mission cannot conflict with itself."
            )

        if set(mission.complementary_mission_ids) & set(
            mission.conflicting_mission_ids
        ):
            raise ValueError(
                "mission cannot be complementary and conflicting simultaneously."
            )

        if not set(
            mission.complementary_mission_ids
        ).issubset(known):
            raise ValueError(
                "unknown complementary mission reference."
            )

        if not set(
            mission.conflicting_mission_ids
        ).issubset(known):
            raise ValueError(
                "unknown conflicting mission reference."
            )

    previous = None
    hashes = set()

    for index, event in enumerate(
        institution.events,
        start=1,
    ):
        if event.sequence != index:
            raise ValueError(
                "scientific institution event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "scientific institution event hash-chain is broken."
            )

        if event.event_sha256 in hashes:
            raise ValueError(
                "duplicate scientific institution event hash."
            )

        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n14_public_api(module: object) -> None:
    required = (
        "MissionPortfolioState",
        "ScientificInstitutionState",
        "ScientificInstitutionEventKind",
        "ScientificInstitutionPolicy",
        "ScientificMissionPortfolioEntry",
        "ScientificInstitutionEvent",
        "ScientificInstitutionRecord",
        "ScientificInstitutionMetrics",
        "InstitutionPortfolioAdaptationResult",
        "ScientificInstitutionEngine",
        "validate_scientific_institution_record",
        "validate_n14_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N14 public API missing: "
            + ", ".join(missing)
        )
