from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import pytest

from ai_gateway.providers import (
    ProviderAdapter,
    ProviderError,
    ProviderRequest,
    ProviderResponse,
)
from research_campaigns.rc001.r4_pilot import (
    build_canonical_exp000001_pilot,
    initialize_secret,
)
from research_campaigns.rc001.r5_execution import (
    ModelIdentity,
    prepare_execution_campaign,
)
from research_campaigns.rc001.r5_response_sealing import (
    initialize_acquisition_ledger,
)
from research_campaigns.rc001.r5_automated_acquisition import (
    acquire_and_seal,
    acquire_responses,
    create_provider,
    provider_health,
)


class FakeProvider(ProviderAdapter):
    provider_name = "fake"

    def __init__(self, *, fail_at: int | None = None) -> None:
        self.calls = 0
        self.fail_at = fail_at
        self.requests: list[ProviderRequest] = []

    def invoke(self, request: ProviderRequest) -> ProviderResponse:
        self.calls += 1
        self.requests.append(request)

        if self.fail_at is not None and self.calls == self.fail_at:
            raise ProviderError(
                "fixture failure",
                provider="fake",
                status_code=503,
                retryable=True,
            )

        return ProviderResponse(
            provider="fake",
            model=request.model,
            text=(
                '{"prediction":6,"confidence":42,'
                '"explanation":"fixture"}'
            ),
            request_id=f"req-{self.calls}",
            finish_reason="stop",
            input_tokens=10,
            output_tokens=5,
            total_tokens=15,
            provider_metadata={"fixture": True},
        )

    def health(self, *, live: bool = False) -> dict[str, Any]:
        return {"configured": True, "live": live}


def setup_execution(tmp_path: Path, cases: int = 5):
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)

    pilot = tmp_path / "pilot"
    build_canonical_exp000001_pilot(
        output_root=pilot,
        secret_file=secret,
    )

    execution = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=execution,
        identity=ModelIdentity(
            provider="fixture",
            model="fixture-model",
            model_version="fixture-version",
            interface="automated-ai-gateway",
            decoding={},
        ),
        max_cases=cases,
    )

    ledger = tmp_path / "ledger.jsonl"
    initialize_acquisition_ledger(
        execution_root=execution,
        ledger_path=ledger,
    )
    return execution, ledger


def load_ledger(path: Path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


@pytest.mark.parametrize("name", ["openai", "anthropic", "gemini"])
def test_01_create_supported_provider(name):
    provider = create_provider(name)
    assert isinstance(provider, ProviderAdapter)


def test_02_unknown_provider_rejected():
    with pytest.raises(ValueError):
        create_provider("unknown")


def test_03_health_uses_adapter():
    fake = FakeProvider()
    result = provider_health(
        provider_name="fake",
        provider=fake,
    )
    assert result["health"]["configured"] is True


def test_04_acquire_five_responses(tmp_path):
    execution, ledger = setup_execution(tmp_path, 5)
    fake = FakeProvider()

    result = acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )

    assert result["completed_this_run"] == 5
    assert result["pending_total"] == 0
    assert fake.calls == 5


def test_05_prompt_is_passed_exactly(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    case = json.loads(
        (execution / "execution_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    fake = FakeProvider()

    acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )

    assert fake.requests[0].prompt == case["prompt_text"]


def test_06_request_remains_blinded(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    fake = FakeProvider()

    acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )

    metadata = fake.requests[0].metadata
    text = json.dumps(metadata, sort_keys=True)
    assert "actual_value" not in text
    assert "reveal_nonce" not in text
    assert "target_gap" not in text


def test_07_raw_provider_text_preserved(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    fake = FakeProvider()

    acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )

    row = load_ledger(ledger)[0]
    assert row["raw_response_text"] == (
        '{"prediction":6,"confidence":42,"explanation":"fixture"}'
    )


def test_08_response_metadata_preserved(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    fake = FakeProvider()

    acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )

    metadata = load_ledger(ledger)[0]["metadata"]
    assert metadata["request_id"] == "req-1"
    assert metadata["input_tokens"] == 10
    assert metadata["output_tokens"] == 5
    assert metadata["total_tokens"] == 15


def test_09_completed_responses_are_not_reinvoked(tmp_path):
    execution, ledger = setup_execution(tmp_path, 2)
    fake = FakeProvider()

    first = acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        max_cases=1,
        provider=fake,
    )
    assert first["completed_total"] == 1

    second = acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        provider=fake,
    )
    assert second["completed_total"] == 2
    assert fake.calls == 2


def test_10_max_cases_limits_this_run(tmp_path):
    execution, ledger = setup_execution(tmp_path, 5)
    fake = FakeProvider()

    result = acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        max_cases=2,
        provider=fake,
    )

    assert result["completed_this_run"] == 2
    assert result["pending_total"] == 3


def test_11_provider_error_does_not_create_completed_response(tmp_path):
    execution, ledger = setup_execution(tmp_path, 2)
    fake = FakeProvider(fail_at=1)

    with pytest.raises(ProviderError):
        acquire_responses(
            execution_root=execution,
            ledger_path=ledger,
            provider_name="fake",
            provider_model="fixture-model",
            raw_root=tmp_path / "raw",
            provider=fake,
        )

    assert load_ledger(ledger)[0]["acquisition_status"] == "pending"


def test_12_provider_error_event_is_persisted(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    fake = FakeProvider(fail_at=1)

    with pytest.raises(ProviderError):
        acquire_responses(
            execution_root=execution,
            ledger_path=ledger,
            provider_name="fake",
            provider_model="fixture-model",
            raw_root=tmp_path / "raw",
            provider=fake,
        )

    events = (
        tmp_path / "raw" / "acquisition_events.jsonl"
    ).read_text(encoding="utf-8")
    assert "provider_error" in events
    assert "retryable" in events


def test_13_partial_acquire_does_not_seal(tmp_path):
    execution, ledger = setup_execution(tmp_path, 5)
    fake = FakeProvider()

    result = acquire_and_seal(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        sealed_root=tmp_path / "sealed",
        max_cases=2,
        provider=fake,
    )

    assert result["sealed"] is False
    assert result["reason"] == "pending_responses_remain"


def test_14_full_acquire_and_seal(tmp_path):
    execution, ledger = setup_execution(tmp_path, 5)
    fake = FakeProvider()

    result = acquire_and_seal(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        sealed_root=tmp_path / "sealed",
        provider=fake,
    )

    assert result["sealed"] is True
    assert result["verification"]["verified"] is True
    assert result["verification"]["target_revealed"] is False


def test_15_request_parameters_are_forwarded(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    fake = FakeProvider()

    acquire_responses(
        execution_root=execution,
        ledger_path=ledger,
        provider_name="fake",
        provider_model="fixture-model",
        raw_root=tmp_path / "raw",
        temperature=0.2,
        max_output_tokens=256,
        seed=123,
        json_mode=True,
        provider=fake,
    )

    req = fake.requests[0]
    assert req.temperature == 0.2
    assert req.max_output_tokens == 256
    assert req.seed == 123
    assert req.json_mode is True
