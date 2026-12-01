"""Local chat-view response state machine demonstrating streaming, errors, and recovery."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from typing import Any


SIMULATION_LABEL = (
    "Local in-memory chat-view state simulation "
    "(no live LLM stream, network transport, or UI DOM)"
)

VALID_STATES = ("pending", "streaming", "complete", "error")


class StateTransitionError(RuntimeError):
    """Raised when an operation violates chat message lifecycle state rules."""


@dataclass
class ChatResponseState:
    """State machine for a single chat response identified by a stable message_id."""

    message_id: str
    status: str = "pending"
    chunks: list[str] = field(default_factory=list)
    error_marker: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.message_id, str) or not self.message_id.strip():
            raise ValueError("message_id must be a non-empty string")
        if self.status not in VALID_STATES:
            raise ValueError(f"invalid initial status: {self.status!r}")

    @property
    def content(self) -> str:
        return "".join(self.chunks)

    def snapshot(self) -> dict[str, Any]:
        """Return an immutable JSON-serializable view of the current message state."""
        return {
            "message_id": self.message_id,
            "status": self.status,
            "content": self.content,
            "chunks": list(self.chunks),
            "error_marker": self.error_marker,
        }

    def append_chunk(self, chunk: str) -> dict[str, Any]:
        """Append a valid text chunk in order; reject empty data or post-completion writes."""
        if self.status == "complete":
            raise StateTransitionError(
                f"cannot append chunk after message {self.message_id!r} is complete"
            )
        if self.status == "error":
            raise StateTransitionError(
                f"message {self.message_id!r} is in error state ({self.error_marker}); "
                "call recover() before appending new chunks"
            )
        if not isinstance(chunk, str):
            raise TypeError("chunk must be a string; missing or non-text chunk rejected")
        if chunk == "":
            raise ValueError(
                "chunk must be non-empty; empty/missing chunk data rejected while preserving prior text"
            )

        self.status = "streaming"
        self.chunks.append(chunk)
        return self.snapshot()

    def fail(self, error_marker: str) -> dict[str, Any]:
        """Transition into error state while preserving any received text and message_id."""
        if self.status == "complete":
            raise StateTransitionError(
                f"cannot fail completed message {self.message_id!r}"
            )
        if not isinstance(error_marker, str) or not error_marker.strip():
            raise ValueError("error_marker must be a non-empty string")

        self.status = "error"
        self.error_marker = error_marker.strip()
        return self.snapshot()

    def recover(self, reset_partial: bool = False) -> dict[str, Any]:
        """Recover from error state under the same message_id so valid chunks can resume."""
        if self.status != "error":
            raise StateTransitionError(
                f"cannot recover message {self.message_id!r} from status {self.status!r}"
            )
        if reset_partial:
            self.chunks.clear()
        self.error_marker = None
        self.status = "streaming" if self.chunks else "pending"
        return self.snapshot()

    def complete(self) -> dict[str, Any]:
        """Mark the streamed response complete; requires active streaming and no active error."""
        if self.status == "complete":
            raise StateTransitionError(
                f"message {self.message_id!r} is already complete"
            )
        if self.status == "error":
            raise StateTransitionError(
                f"cannot complete message {self.message_id!r} while in error state"
            )
        if self.status == "pending":
            raise StateTransitionError(
                f"cannot complete message {self.message_id!r} before receiving any valid chunk"
            )
        self.status = "complete"
        return self.snapshot()


def run_fixture() -> dict[str, Any]:
    """Run the two-part fixture covering normal completion and failure/recovery."""
    # Part 1: normal two-chunk stream -> complete -> post-completion chunk rejected
    msg_normal = ChatResponseState("msg-001")
    normal_trace: list[dict[str, Any]] = [
        {"event": "init", "state": msg_normal.snapshot()},
        {"event": "append('Hello, ')", "state": msg_normal.append_chunk("Hello, ")},
        {"event": "append('world!')", "state": msg_normal.append_chunk("world!")},
        {"event": "complete", "state": msg_normal.complete()},
    ]
    post_complete_error: str | None = None
    try:
        msg_normal.append_chunk(" extra")
    except StateTransitionError as exc:
        post_complete_error = str(exc)
    normal_trace.append(
        {
            "event": "append(' extra')_rejected",
            "error": post_complete_error,
            "state": msg_normal.snapshot(),
        }
    )

    # Part 2: missing/empty chunk -> stream error preserving text -> recovery on next valid input
    msg_recovery = ChatResponseState("msg-002")
    recovery_trace: list[dict[str, Any]] = [
        {"event": "init", "state": msg_recovery.snapshot()},
        {
            "event": "append('Partial answer: ')",
            "state": msg_recovery.append_chunk("Partial answer: "),
        },
    ]
    empty_chunk_error: str | None = None
    try:
        msg_recovery.append_chunk("")
    except ValueError as exc:
        empty_chunk_error = str(exc)
    recovery_trace.append(
        {
            "event": "append('')_missing_data_rejected",
            "error": empty_chunk_error,
            "state": msg_recovery.snapshot(),
        }
    )
    recovery_trace.append(
        {
            "event": "fail('STREAM_TIMEOUT')",
            "state": msg_recovery.fail("STREAM_TIMEOUT"),
        }
    )
    recovery_trace.append(
        {
            "event": "recover()",
            "state": msg_recovery.recover(),
        }
    )
    recovery_trace.append(
        {
            "event": "append('recovered!')",
            "state": msg_recovery.append_chunk("recovered!"),
        }
    )
    recovery_trace.append(
        {
            "event": "complete",
            "state": msg_recovery.complete(),
        }
    )

    return {
        "simulation_mode": SIMULATION_LABEL,
        "normal_and_post_completion": {
            "final_state": msg_normal.snapshot(),
            "post_completion_rejection": post_complete_error,
            "trace": normal_trace,
        },
        "failure_and_recovery": {
            "final_state": msg_recovery.snapshot(),
            "missing_data_error": empty_chunk_error,
            "trace": recovery_trace,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulate local chat-view streaming state, failure preservation, and recovery."
    )
    parser.add_argument(
        "--check-invalid-chunk",
        help="Validate a single chunk on a streaming message (exits non-zero if invalid)",
    )
    parser.add_argument(
        "--reject-after-complete",
        action="store_true",
        help="Attempt appending a chunk after completion and exit non-zero on rejection",
    )
    args = parser.parse_args()

    if args.check_invalid_chunk is not None:
        state = ChatResponseState("msg-cli")
        state.append_chunk("Prefix ")
        try:
            state.append_chunk(args.check_invalid_chunk)
        except (TypeError, ValueError, StateTransitionError) as error:
            parser.error(str(error))
        print(json.dumps(state.snapshot(), indent=2))
        return

    if args.reject_after_complete:
        state = ChatResponseState("msg-cli")
        state.append_chunk("Done")
        state.complete()
        try:
            state.append_chunk("extra")
        except StateTransitionError as error:
            parser.error(str(error))

    print(json.dumps(run_fixture(), indent=2))


if __name__ == "__main__":
    main()
