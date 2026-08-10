from __future__ import annotations

import json
from pathlib import Path

import pytest

from research_campaigns.rc001.r4_pilot import (
    DEFAULT_WINDOWS,
    build_pilot,
    derive_nonce,
    initialize_secret,
    load_gaps,
    render_prompt,
    select_anchor_indices,
    verify_pilot,
)


def write_gaps(path: Path, count=5000):
    # Syntactically valid positive even gaps; R4 tests pipeline semantics,
    # not primality of this synthetic fixture.
    values = [2 + 2 * (i % 20) for i in range(count)]
    path.write_text(" ".join(map(str, values)), encoding="utf-8")
    return values


def setup_pilot(tmp_path: Path, anchors=20):
    gaps_file = tmp_path / "gaps.txt"
    write_gaps(gaps_file)
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)
    output = tmp_path / "pilot"
    result = build_pilot(
        gaps_file=gaps_file,
        output_root=output,
        secret_file=secret,
        anchor_count=anchors,
        windows=DEFAULT_WINDOWS,
        seed=20260725,
        source_index_base=1,
    )
    return gaps_file, secret, output, result


def test_01_load_text_gaps(tmp_path):
    path = tmp_path / "gaps.txt"
    path.write_text("2 4 6 8 10", encoding="utf-8")
    assert load_gaps(path) == [2, 4, 6, 8, 10]


def test_02_load_json_gaps(tmp_path):
    path = tmp_path / "gaps.json"
    path.write_text(json.dumps({"gaps": [2, 4, 6]}), encoding="utf-8")
    assert load_gaps(path) == [2, 4, 6]


def test_03_reject_negative_gap(tmp_path):
    path = tmp_path / "gaps.txt"
    path.write_text("2 4 -6", encoding="utf-8")
    with pytest.raises(ValueError):
        load_gaps(path)


def test_04_reject_odd_noninitial_gap(tmp_path):
    path = tmp_path / "gaps.txt"
    path.write_text("2 4 7", encoding="utf-8")
    with pytest.raises(ValueError):
        load_gaps(path)


def test_05_init_secret(tmp_path):
    secret = tmp_path / "secret.bin"
    digest = initialize_secret(secret)
    assert secret.exists()
    assert len(secret.read_bytes()) == 32
    assert len(digest) == 64


def test_06_refuse_secret_overwrite(tmp_path):
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)
    with pytest.raises(FileExistsError):
        initialize_secret(secret)


def test_07_nonce_is_deterministic():
    secret = b"x" * 32
    assert derive_nonce(secret, "C1") == derive_nonce(secret, "C1")


def test_08_nonce_changes_by_case():
    secret = b"x" * 32
    assert derive_nonce(secret, "C1") != derive_nonce(secret, "C2")


def test_09_anchor_count():
    anchors = select_anchor_indices(
        gap_count=10000,
        max_window=64,
        anchor_count=20,
        seed=20260725,
    )
    assert len(anchors) == 20
    assert len(set(anchors)) == 20


def test_10_anchor_determinism():
    kwargs = dict(
        gap_count=10000,
        max_window=64,
        anchor_count=20,
        seed=20260725,
    )
    assert select_anchor_indices(**kwargs) == select_anchor_indices(**kwargs)


def test_11_anchor_seed_changes_selection():
    a = select_anchor_indices(
        gap_count=10000, max_window=64, anchor_count=20, seed=20260725
    )
    b = select_anchor_indices(
        gap_count=10000, max_window=64, anchor_count=20, seed=20260726
    )
    assert a != b


def test_12_anchor_not_target_conditioned():
    # Anchor selector receives no gap values at all; this behavioral test
    # proves identical geometry yields identical selection.
    a = select_anchor_indices(
        gap_count=5000, max_window=64, anchor_count=20, seed=20260725
    )
    b = select_anchor_indices(
        gap_count=5000, max_window=64, anchor_count=20, seed=20260725
    )
    assert a == b


def test_13_prompt_contract():
    prompt = render_prompt([2, 4, 6, 8])
    assert "Observation window size: 4" in prompt
    assert '"prediction": <integer>' in prompt
    assert '"confidence": <integer from 0 to 100>' in prompt


def test_14_build_case_count(tmp_path):
    _, _, _, result = setup_pilot(tmp_path)
    assert result["manifest"]["design"]["case_count"] == 100


def test_15_default_windows(tmp_path):
    _, _, _, result = setup_pilot(tmp_path)
    assert result["manifest"]["design"]["window_sizes"] == [4, 8, 16, 32, 64]


def test_16_public_rows_have_no_actual_value(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=5)
    text = (output / "public/blinded_cases.jsonl").read_text(encoding="utf-8")
    assert '"actual_value"' not in text


def test_17_public_rows_have_no_reveal_nonce_key(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=5)
    text = (output / "public/blinded_cases.jsonl").read_text(encoding="utf-8")
    assert '"reveal_nonce"' not in text


def test_18_private_rows_have_targets(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=5)
    row = json.loads(
        (output / "private/hidden_targets.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert "actual_value" in row
    assert "reveal_nonce" in row


def test_19_public_private_commitment_matches(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    public = [
        json.loads(x)
        for x in (output / "public/blinded_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    private = {
        row["case_id"]: row
        for row in (
            json.loads(x)
            for x in (output / "private/hidden_targets.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
    }
    assert all(
        row["target_commitment_sha256"]
        == private[row["case_id"]]["target_commitment_sha256"]
        for row in public
    )


def test_20_manifest_verifies(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=5)
    assert verify_pilot(output_root=output)["verified"] is True


def test_21_public_tamper_detected(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    path = output / "public/blinded_cases.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        verify_pilot(output_root=output)


def test_22_private_tamper_detected(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    path = output / "private/hidden_targets.jsonl"
    data = path.read_text(encoding="utf-8")
    path.write_text(data.replace('"actual_value":2', '"actual_value":4', 1), encoding="utf-8")
    with pytest.raises(ValueError):
        verify_pilot(output_root=output)


def test_23_manifest_tamper_detected(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    path = output / "public/pilot_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["design"]["anchor_count"] = 999
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        verify_pilot(output_root=output)


def test_24_case_ids_unique(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path)
    rows = [
        json.loads(x)
        for x in (output / "public/blinded_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    ids = [row["case_id"] for row in rows]
    assert len(ids) == len(set(ids)) == 100


def test_25_each_anchor_has_five_windows(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path)
    rows = [
        json.loads(x)
        for x in (output / "public/blinded_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    counts = {}
    for row in rows:
        counts[row["anchor_number"]] = counts.get(row["anchor_number"], 0) + 1
    assert set(counts.values()) == {5}


def test_26_same_anchor_same_source_index(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=10)
    rows = [
        json.loads(x)
        for x in (output / "public/blinded_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    by_anchor = {}
    for row in rows:
        by_anchor.setdefault(row["anchor_number"], set()).add(
            row["source_gap_index"]
        )
    assert all(len(x) == 1 for x in by_anchor.values())


def test_27_windows_nested_by_anchor(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=3)
    rows = [
        json.loads(x)
        for x in (output / "public/blinded_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    first = [r for r in rows if r["anchor_number"] == 1]
    by_w = {r["window_size"]: r["payload"]["observation_window"] for r in first}
    assert by_w[4] == by_w[8][-4:]
    assert by_w[8] == by_w[16][-8:]
    assert by_w[16] == by_w[32][-16:]
    assert by_w[32] == by_w[64][-32:]


def test_28_rebuild_same_secret_same_outputs(tmp_path):
    gaps = tmp_path / "gaps.txt"
    write_gaps(gaps)
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)
    a = tmp_path / "a"
    b = tmp_path / "b"
    ra = build_pilot(
        gaps_file=gaps,
        output_root=a,
        secret_file=secret,
        anchor_count=10,
        seed=20260725,
    )
    rb = build_pilot(
        gaps_file=gaps,
        output_root=b,
        secret_file=secret,
        anchor_count=10,
        seed=20260725,
    )
    assert ra["public_cases_sha256"] == rb["public_cases_sha256"]
    assert ra["private_targets_sha256"] == rb["private_targets_sha256"]
    assert ra["manifest"]["manifest_sha256"] == rb["manifest"]["manifest_sha256"]


def test_29_different_secret_same_public_windows(tmp_path):
    gaps = tmp_path / "gaps.txt"
    write_gaps(gaps)
    s1 = tmp_path / "s1.bin"
    s2 = tmp_path / "s2.bin"
    initialize_secret(s1)
    initialize_secret(s2)
    a = tmp_path / "a"
    b = tmp_path / "b"
    build_pilot(gaps_file=gaps, output_root=a, secret_file=s1, anchor_count=5, seed=20260725)
    build_pilot(gaps_file=gaps, output_root=b, secret_file=s2, anchor_count=5, seed=20260725)
    rows_a = [
        json.loads(x)
        for x in (a / "public/blinded_cases.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    rows_b = [
        json.loads(x)
        for x in (b / "public/blinded_cases.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert [
        r["payload"]["observation_window"] for r in rows_a
    ] == [
        r["payload"]["observation_window"] for r in rows_b
    ]
    assert [
        r["target_commitment_sha256"] for r in rows_a
    ] != [
        r["target_commitment_sha256"] for r in rows_b
    ]


def test_30_selection_sha_recorded(tmp_path):
    _, _, _, result = setup_pilot(tmp_path, anchors=5)
    assert len(result["manifest"]["selection_sha256"]) == 64


def test_31_design_sha_recorded(tmp_path):
    _, _, _, result = setup_pilot(tmp_path, anchors=5)
    assert len(result["manifest"]["design_sha256"]) == 64


def test_32_source_sha_recorded(tmp_path):
    _, _, _, result = setup_pilot(tmp_path, anchors=5)
    assert len(result["manifest"]["source"]["sha256"]) == 64


def test_33_private_hash_recorded_publicly(tmp_path):
    _, _, _, result = setup_pilot(tmp_path, anchors=5)
    assert len(
        result["manifest"]["private_targets_commitment"]["sha256"]
    ) == 64


def test_34_secret_hash_recorded_not_secret(tmp_path):
    _, secret, _, result = setup_pilot(tmp_path, anchors=5)
    digest = result["manifest"]["private_targets_commitment"]["master_secret_sha256"]
    assert len(digest) == 64
    assert secret.read_bytes().hex() != digest


def test_35_source_name_only_not_absolute_path(tmp_path):
    gaps, _, _, result = setup_pilot(tmp_path, anchors=5)
    source = result["manifest"]["source"]["path_name_only"]
    assert source == gaps.name
    assert str(tmp_path) not in source


def test_36_case_role_model_visible(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    row = json.loads(
        (output / "public/blinded_cases.jsonl").read_text(encoding="utf-8").splitlines()[0]
    )
    assert row["case_role"] == "model_visible"


def test_37_private_case_role(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=2)
    row = json.loads(
        (output / "private/hidden_targets.jsonl").read_text(encoding="utf-8").splitlines()[0]
    )
    assert row["case_role"] == "hidden_target"


def test_38_response_policy_forbids_early_reveal(tmp_path):
    _, _, _, result = setup_pilot(tmp_path, anchors=2)
    assert (
        result["manifest"]["design"]["provider_policy"][
            "target_reveal_before_response_seal"
        ]
        is False
    )


def test_39_canonical_100_case_smoke(tmp_path):
    _, _, output, result = setup_pilot(tmp_path)
    verified = verify_pilot(output_root=output)
    assert result["manifest"]["design"]["anchor_count"] == 20
    assert result["manifest"]["design"]["case_count"] == 100
    assert verified["case_count"] == 100
    assert verified["private_target_count"] == 100


def test_40_no_plaintext_target_fields_in_public_manifest(tmp_path):
    _, _, output, _ = setup_pilot(tmp_path, anchors=5)
    text = (output / "public/pilot_manifest.json").read_text(encoding="utf-8")
    assert '"actual_value"' not in text
    assert '"reveal_nonce"' not in text





def test_41_canonical_prime_generation():
    from research_campaigns.rc001.r4_pilot import generate_primes

    primes = generate_primes(30)

    assert primes == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]


def test_42_canonical_gap_generation():
    from research_campaigns.rc001.r4_pilot import calculate_prime_gaps

    gaps = calculate_prime_gaps([2, 3, 5, 7, 11])

    assert gaps == [1, 2, 2, 4]


def test_43_exp000001_internal_source_contract():
    from research_campaigns.rc001.r4_pilot import (
        DEFAULT_SIEVE_LIMIT,
        generate_canonical_exp000001_gaps,
    )

    primes, gaps = generate_canonical_exp000001_gaps()

    assert DEFAULT_SIEVE_LIMIT == 200_000
    assert primes[0] == 2
    assert primes[-1] <= 200_000
    assert len(gaps) == len(primes) - 1


def test_44_build_canonical_100_case_pilot(tmp_path):
    from research_campaigns.rc001.r4_pilot import (
        build_canonical_exp000001_pilot,
        initialize_secret,
        verify_pilot,
    )

    secret = tmp_path / "secret.bin"
    initialize_secret(secret)

    output = tmp_path / "canonical"

    result = build_canonical_exp000001_pilot(
        output_root=output,
        secret_file=secret,
    )

    verified = verify_pilot(output_root=output)

    assert result["manifest"]["design"]["anchor_count"] == 20
    assert result["manifest"]["design"]["case_count"] == 100
    assert verified["case_count"] == 100
    assert verified["private_target_count"] == 100


def test_45_canonical_generator_manifest_contract(tmp_path):
    from research_campaigns.rc001.r4_pilot import (
        build_canonical_exp000001_pilot,
        initialize_secret,
    )

    secret = tmp_path / "secret.bin"
    initialize_secret(secret)

    output = tmp_path / "canonical"

    result = build_canonical_exp000001_pilot(
        output_root=output,
        secret_file=secret,
    )

    source = result["manifest"]["source"]["generator"]

    assert source["sieve_limit"] == 200_000
    assert source["seed"] == 20260725
    assert source["window_sizes"] == [4, 8, 16, 32, 64]
    assert source["shared_target_count"] == 20
