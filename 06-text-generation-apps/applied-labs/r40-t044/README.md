# Worked decision example for Building Text Generation Applications (offline service adapter)

This local teaching example extends [Building Text Generation Applications](../../README.md?WT.mc_id=academic-105485-koreyst) with a three-scenario worked decision table and checker, putting the external `client.responses.create` dependency behind the callable `TextGenerationBackend` interface with a deterministic `LocalTextGenerationAdapter`.

## Published decision table (3 scenarios)

| Scenario ID | Category | Key input facts | Expected decision | Lesson 06 rationale |
| :--- | :--- | :--- | :--- | :--- |
| `normal_sampling_request` | Normal | `Llama-3.3-70B-Instruct`, `supports_temperature=true`, `temperature=0.5`, `max_output_tokens=120`, `api_key_configured=true` | `dispatch_to_backend` | Models supporting sampling controls accept `temperature=0.5` and `max_output_tokens=120` when credentials exist. |
| `boundary_reasoning_model_temperature` | Boundary | `gpt-5-mini`, `supports_temperature=false`, `temperature=0.5`, `max_output_tokens=1`, `api_key_configured=true` | `reject_unsupported_temperature` | Reasoning models like `gpt-5-mini` do not support `temperature` even when `max_output_tokens=1` (minimum valid boundary) and credentials are present. |
| `missing_api_key_credential` | Missing info | `Llama-3.3-70B-Instruct`, `api_key_configured=false` | `block_missing_credentials` | Lesson 06 warns that requests fail unless the API key is supplied via environment variables. |

## What the offline adapter does not establish

`LocalTextGenerationAdapter` is a deterministic local test double behind `TextGenerationBackend`. It does **not** establish:

- Live OpenAI or Microsoft Foundry authentication, endpoint routing, or quota/rate limits
- Real LLM output quality, fluency, safety filtering, or temperature stochasticity
- Actual server-side parameter-error payloads or token billing counts
- Network latency, timeouts, and transient retry behavior

## Run it

Prerequisite: Python 3.9 or later (Python standard library only; no OpenAI/Azure key, model download, or network access required).

From the repository root, run:

```bash
python3 06-text-generation-apps/applied-labs/r40-t044/example.py
```

Expected output:

```json
{
  "simulation_mode": "Offline local adapter simulation (replaces client.responses.create; no network call, API key, or live model)",
  "all_match": true,
  "scenario_count": 3,
  "backend_call_count": 1,
  "mismatches": [],
  "results": [
    {
      "scenario_id": "normal_sampling_request",
      "category": "normal",
      "input_facts": {
        "prompt": "Suggest 2 apple recipes without milk.",
        "model": "Llama-3.3-70B-Instruct",
        "supports_temperature": true,
        "temperature": 0.5,
        "max_output_tokens": 120,
        "api_key_configured": true
      },
      "actual_decision": "dispatch_to_backend",
      "rationale": "Lesson 06 notes that models such as Llama-3.3-70B-Instruct accept temperature alongside max_output_tokens and a configured API key, so dispatching is valid.",
      "backend_called": true,
      "backend_response": {
        "adapter": "LocalTextGenerationAdapter",
        "model": "Llama-3.3-70B-Instruct",
        "output_text": "[SIMULATED OUTPUT for Llama-3.3-70B-Instruct] max_output_tokens=120 temperature=0.5"
      },
      "expected_decision": "dispatch_to_backend",
      "matches_published_table": true
    },
    {
      "scenario_id": "boundary_reasoning_model_temperature",
      "category": "boundary",
      "input_facts": {
        "prompt": "Explain temperature in 2 sentences.",
        "model": "gpt-5-mini",
        "supports_temperature": false,
        "temperature": 0.5,
        "max_output_tokens": 1,
        "api_key_configured": true
      },
      "actual_decision": "reject_unsupported_temperature",
      "rationale": "Lesson 06 states that reasoning models like gpt-5-mini do not support temperature and fail with parameter-not-supported even when max_output_tokens is at the valid minimum boundary (1) and credentials are present.",
      "backend_called": false,
      "backend_response": null,
      "expected_decision": "reject_unsupported_temperature",
      "matches_published_table": true
    },
    {
      "scenario_id": "missing_api_key_credential",
      "category": "missing_information",
      "input_facts": {
        "prompt": "Summarize Lesson 06.",
        "model": "Llama-3.3-70B-Instruct",
        "supports_temperature": true,
        "temperature": 0.5,
        "max_output_tokens": 100,
        "api_key_configured": false
      },
      "actual_decision": "block_missing_credentials",
      "rationale": "Lesson 06 emphasizes setting OPENAI_API_KEY or AZURE_OPENAI_API_KEY via environment variables and warns that requests fail when the key is missing.",
      "backend_called": false,
      "backend_response": null,
      "expected_decision": "block_missing_credentials",
      "matches_published_table": true
    }
  ],
  "unestablished_real_service_behaviors": [
    "Live OpenAI or Microsoft Foundry authentication, endpoint routing, and quota/rate limits",
    "Real LLM output quality, fluency, safety filtering, or temperature stochasticity",
    "Actual server-side parameter-error payloads or token billing counts",
    "Network latency, timeouts, and transient retry behavior"
  ]
}
```

Run the automated checks from the repository root:

```bash
python3 -m unittest discover -s 06-text-generation-apps/applied-labs/r40-t044 -p "test_*.py"
```
