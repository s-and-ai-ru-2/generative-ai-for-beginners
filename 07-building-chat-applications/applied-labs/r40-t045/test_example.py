"""Unit tests for the local chat-view state machine, failure handling, and recovery."""
from __future__ import annotations

import unittest

from example import (
    SIMULATION_LABEL,
    ChatResponseState,
    StateTransitionError,
    run_fixture,
)


class ChatResponseStateTests(unittest.TestCase):
    def test_two_chunks_append_in_order_and_reject_after_completion(self) -> None:
        msg = ChatResponseState("msg-001")
        self.assertEqual(msg.status, "pending")

        msg.append_chunk("Hello, ")
        self.assertEqual(msg.status, "streaming")
        self.assertEqual(msg.content, "Hello, ")

        msg.append_chunk("world!")
        self.assertEqual(msg.status, "streaming")
        self.assertEqual(msg.content, "Hello, world!")
        self.assertEqual(msg.chunks, ["Hello, ", "world!"])

        msg.complete()
        self.assertEqual(msg.status, "complete")

        with self.assertRaisesRegex(StateTransitionError, "complete"):
            msg.append_chunk(" extra")
        self.assertEqual(msg.content, "Hello, world!")
        self.assertEqual(msg.message_id, "msg-001")

    def test_error_preserves_received_text_and_recovers_on_next_valid_input(self) -> None:
        msg = ChatResponseState("msg-002")
        msg.append_chunk("Partial answer: ")

        # Documented invalid/missing-data case: empty string chunk rejected safely
        with self.assertRaisesRegex(ValueError, "non-empty"):
            msg.append_chunk("")
        self.assertEqual(msg.content, "Partial answer: ")

        # Stream failure preserves received text and sets error marker under stable ID
        failed = msg.fail("STREAM_TIMEOUT")
        self.assertEqual(failed["message_id"], "msg-002")
        self.assertEqual(failed["status"], "error")
        self.assertEqual(failed["content"], "Partial answer: ")
        self.assertEqual(failed["error_marker"], "STREAM_TIMEOUT")

        # Chunks while still in error state are rejected until recovery
        with self.assertRaisesRegex(StateTransitionError, "recover"):
            msg.append_chunk("premature")

        # Recovery resumes under the same message_id on next valid input
        recovered = msg.recover()
        self.assertEqual(recovered["message_id"], "msg-002")
        self.assertEqual(recovered["status"], "streaming")
        self.assertIsNone(recovered["error_marker"])

        msg.append_chunk("recovered!")
        completed = msg.complete()
        self.assertEqual(completed["status"], "complete")
        self.assertEqual(completed["content"], "Partial answer: recovered!")
        self.assertEqual(completed["message_id"], "msg-002")

    def test_boundary_pending_completion_and_invalid_inputs_are_rejected(self) -> None:
        msg = ChatResponseState("msg-boundary")
        with self.assertRaisesRegex(StateTransitionError, "before receiving any valid chunk"):
            msg.complete()

        with self.assertRaisesRegex(TypeError, "string"):
            msg.append_chunk(None)  # type: ignore[arg-type]

        with self.assertRaisesRegex(ValueError, "non-empty"):
            ChatResponseState("  ")

        with self.assertRaisesRegex(ValueError, "error_marker"):
            msg.fail("   ")

    def test_fixture_output_and_deliberate_wrong_assertion(self) -> None:
        report = run_fixture()
        self.assertEqual(report["simulation_mode"], SIMULATION_LABEL)
        self.assertEqual(
            report["normal_and_post_completion"]["final_state"]["content"],
            "Hello, world!",
        )
        self.assertEqual(
            report["failure_and_recovery"]["final_state"]["content"],
            "Partial answer: recovered!",
        )

        with self.assertRaises(AssertionError):
            self.assertEqual(
                report["normal_and_post_completion"]["final_state"]["content"],
                "world!Hello, ",
            )


if __name__ == "__main__":
    unittest.main()
