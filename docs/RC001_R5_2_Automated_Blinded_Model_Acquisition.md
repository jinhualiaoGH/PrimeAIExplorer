# RC001 R5.2 — Automated Blinded Model Acquisition

## Purpose

R5.2 reconnects RC001 to PrimeAIExplorer's current `ai_gateway` provider stack.

It consumes only R5 public execution cases and never reads R4 private target files.

## Current provider contract

PrimeAIExplorer exposes:

- `ProviderRequest`
- `ProviderResponse`
- `ProviderAdapter.invoke()`
- `ProviderAdapter.health()`
- `OpenAIProvider`
- `AnthropicProvider`
- `GeminiProvider`

R5.2 uses those adapters directly.

## Scientific execution rules

1. The exact R5 prompt is passed to the provider.
2. Provider responses are preserved byte-for-text as returned by `ProviderResponse.text`.
3. Provider identity, reported model, request ID, finish reason, token usage, and provider metadata are recorded.
4. Completed cases are never automatically re-invoked.
5. Provider failures leave the scientific case pending.
6. Provider errors are recorded separately and do not become model answers.
7. No hidden target is loaded or revealed.
8. Sealing occurs only after every execution case has one completed response.
9. R5.1 verifies the sealed bundle before scoring/reveal.

## Rollout

- offline fake-provider tests;
- non-live health check;
- one live provider preflight;
- one live case;
- five-case automated pilot;
- sealed-bundle verification;
- only then 100-case canonical acquisition.

## GitHub policy

R5.2 remains local-first. No routine push/fetch/remote synchronization is part of
the development or execution workflow.
