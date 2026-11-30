import copy
import unittest

from example import SCENARIOS, process_invoice, trace_matches_final, verify_decision_table


class InvoiceFlowTraceTests(unittest.TestCase):
    def test_normal_boundary_and_missing_information_table(self):
        self.assertTrue(verify_decision_table())

    def test_threshold_boundary_routes_to_manager(self):
        result = process_invoice({"invoice_id": "INV-500", "supplier": "Contoso", "amount": 500.0})
        self.assertEqual(result["final_decision"], "manager_approval")

    def test_missing_invoice_id_is_held_for_correction(self):
        result = process_invoice({"invoice_id": None, "supplier": "Fabrikam", "amount": 80.0})
        self.assertEqual(result["final_decision"], "hold_for_correction")
        self.assertEqual(result["trace"][2]["state"]["missing_fields"], ["invoice_id"])

    def test_each_intermediate_step_is_recorded_and_final_invariant_holds(self):
        result = process_invoice(SCENARIOS[0]["facts"])
        self.assertEqual(
            [step["step"] for step in result["trace"]],
            ["intake", "extract", "validate", "route"],
        )
        self.assertTrue(trace_matches_final(result))

    def test_invariant_rejects_a_changed_final_output(self):
        result = process_invoice(SCENARIOS[0]["facts"])
        result["final_decision"] = "manager_approval"
        self.assertFalse(trace_matches_final(result))

    def test_checker_rejects_a_deliberately_wrong_published_decision(self):
        changed = copy.deepcopy(SCENARIOS)
        changed[0]["expected_decision"] = "manager_approval"
        self.assertFalse(verify_decision_table(changed))


if __name__ == "__main__":
    unittest.main()
