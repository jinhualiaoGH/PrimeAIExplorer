from __future__ import annotations

from .scientific_federation_contracts import (
    ScientificFederationRecord,
)


def validate_scientific_federation_record(
    federation: ScientificFederationRecord,
) -> None:
    ids = [
        institution.institution_id
        for institution in federation.institutions
    ]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "duplicate institution_id in scientific federation."
        )

    known = set(ids)

    for institution in federation.institutions:
        if institution.institution_id in institution.complementary_institution_ids:
            raise ValueError(
                "institution cannot complement itself."
            )

        if institution.institution_id in institution.conflicting_institution_ids:
            raise ValueError(
                "institution cannot conflict with itself."
            )

        if set(institution.complementary_institution_ids) & set(
            institution.conflicting_institution_ids
        ):
            raise ValueError(
                "institution cannot be both complementary and conflicting."
            )

        if not set(
            institution.complementary_institution_ids
        ).issubset(known):
            raise ValueError(
                "unknown complementary institution reference."
            )

        if not set(
            institution.conflicting_institution_ids
        ).issubset(known):
            raise ValueError(
                "unknown conflicting institution reference."
            )

    previous = None
    hashes = set()

    for index, event in enumerate(
        federation.events,
        start=1,
    ):
        if event.sequence != index:
            raise ValueError(
                "scientific federation event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "scientific federation event hash-chain is broken."
            )

        if event.event_sha256 in hashes:
            raise ValueError(
                "duplicate scientific federation event hash."
            )

        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n16_public_api(module: object) -> None:
    required = (
        "FederationState",
        "InstitutionMembershipState",
        "FederationEventKind",
        "FederationPolicy",
        "FederatedInstitution",
        "FederationEvent",
        "ScientificFederationRecord",
        "FederationMetrics",
        "FederationAdaptationResult",
        "ScientificFederationEngine",
        "validate_scientific_federation_record",
        "validate_n16_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N16 public API missing: "
            + ", ".join(missing)
        )
