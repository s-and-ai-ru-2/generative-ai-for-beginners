# Chat-view streaming state, failure preservation, and recovery (local example)

This local teaching example extends [Building Generative AI-Powered Chat Applications](../../README.md?WT.mc_id=academic-105485-koreyst) by modeling the lifecycle of one assistant response (`pending`, `streaming`, `complete`, `error`) under a stable `message_id`.

## State rules, error handling, and recovery

- **Ordered chunk appending:** Valid non-empty chunks append in arrival order (`"Hello, "` + `"world!"` -> `"Hello, world!"`).
- **Post-completion rejection:** Once `complete()` transitions a message to `"complete"`, any late chunk raises `StateTransitionError` and leaves content unchanged.
- **Documented missing-data error:** Passing an empty chunk `""` (or non-string `None`) raises `ValueError`/`TypeError` with an explicit diagnostic while preserving any already received text.
- **Error preservation & recovery:** Calling `fail("STREAM_TIMEOUT")` sets `status="error"` and `error_marker="STREAM_TIMEOUT"` while retaining `"Partial answer: "` under the same `message_id`. Calling `recover()` clears `error_marker` so the next valid chunk (`"recovered!"`) appends cleanly and completes the response.

## Run it

Prerequisite: Python 3.9 or later (Python standard library only; no OpenAI API key, network stream, or UI runtime required).

From the repository root, run:

```bash
python3 07-building-chat-applications/applied-labs/r40-t045/example.py
```

Expected output:

```json
{
  "simulation_mode": "Local in-memory chat-view state simulation (no live LLM stream, network transport, or UI DOM)",
  "normal_and_post_completion": {
    "final_state": {
      "message_id": "msg-001",
      "status": "complete",
      "content": "Hello, world!",
      "chunks": [
        "Hello, ",
        "world!"
      ],
      "error_marker": null
    },
    "post_completion_rejection": "cannot append chunk after message 'msg-001' is complete",
    "trace": [
      {
        "event": "init",
        "state": {
          "message_id": "msg-001",
          "status": "pending",
          "content": "",
          "chunks": [],
          "error_marker": null
        }
      },
      {
        "event": "append('Hello, ')",
        "state": {
          "message_id": "msg-001",
          "status": "streaming",
          "content": "Hello, ",
          "chunks": [
            "Hello, "
          ],
          "error_marker": null
        }
      },
      {
        "event": "append('world!')",
        "state": {
          "message_id": "msg-001",
          "status": "streaming",
          "content": "Hello, world!",
          "chunks": [
            "Hello, ",
            "world!"
          ],
          "error_marker": null
        }
      },
      {
        "event": "complete",
        "state": {
          "message_id": "msg-001",
          "status": "complete",
          "content": "Hello, world!",
          "chunks": [
            "Hello, ",
            "world!"
          ],
          "error_marker": null
        }
      },
      {
        "event": "append(' extra')_rejected",
        "error": "cannot append chunk after message 'msg-001' is complete",
        "state": {
          "message_id": "msg-001",
          "status": "complete",
          "content": "Hello, world!",
          "chunks": [
            "Hello, ",
            "world!"
          ],
          "error_marker": null
        }
      }
    ]
  },
  "failure_and_recovery": {
    "final_state": {
      "message_id": "msg-002",
      "status": "complete",
      "content": "Partial answer: recovered!",
      "chunks": [
        "Partial answer: ",
        "recovered!"
      ],
      "error_marker": null
    },
    "missing_data_error": "chunk must be non-empty; empty/missing chunk data rejected while preserving prior text",
    "trace": [
      {
        "event": "init",
        "state": {
          "message_id": "msg-002",
          "status": "pending",
          "content": "",
          "chunks": [],
          "error_marker": null
        }
      },
      {
        "event": "append('Partial answer: ')",
        "state": {
          "message_id": "msg-002",
          "status": "streaming",
          "content": "Partial answer: ",
          "chunks": [
            "Partial answer: "
          ],
          "error_marker": null
        }
      },
      {
        "event": "append('')_missing_data_rejected",
        "error": "chunk must be non-empty; empty/missing chunk data rejected while preserving prior text",
        "state": {
          "message_id": "msg-002",
          "status": "streaming",
          "content": "Partial answer: ",
          "chunks": [
            "Partial answer: "
          ],
          "error_marker": null
        }
      },
      {
        "event": "fail('STREAM_TIMEOUT')",
        "state": {
          "message_id": "msg-002",
          "status": "error",
          "content": "Partial answer: ",
          "chunks": [
            "Partial answer: "
          ],
          "error_marker": "STREAM_TIMEOUT"
        }
      },
      {
        "event": "recover()",
        "state": {
          "message_id": "msg-002",
          "status": "streaming",
          "content": "Partial answer: ",
          "chunks": [
            "Partial answer: "
          ],
          "error_marker": null
        }
      },
      {
        "event": "append('recovered!')",
        "state": {
          "message_id": "msg-002",
          "status": "streaming",
          "content": "Partial answer: recovered!",
          "chunks": [
            "Partial answer: ",
            "recovered!"
          ],
          "error_marker": null
        }
      },
      {
        "event": "complete",
        "state": {
          "message_id": "msg-002",
          "status": "complete",
          "content": "Partial answer: recovered!",
          "chunks": [
            "Partial answer: ",
            "recovered!"
          ],
          "error_marker": null
        }
      }
    ]
  }
}
```

## Scope and limitations

- **Local state simulation only:** Models in-memory transitions for a single chat response; it does not demonstrate real SSE/WebSocket transport, browser DOM rendering, multi-user concurrency, or real LLM streaming latency.

Run the automated checks from the repository root:

```bash
python3 -m unittest discover -s 07-building-chat-applications/applied-labs/r40-t045 -p "test_*.py"
```
