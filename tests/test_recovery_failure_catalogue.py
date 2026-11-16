import unittest
from scripts.analyze_recovery_failure_distribution import fault_class, paired_outcome, recovery_class


class FailureCatalogueTests(unittest.TestCase):
    def test_changed_command_can_prevent_acquisition_without_holding_loss(self):
        status = {'scheduled': {'enabled': True}, 'observed_window_steps': 3,
                  'changed_command_steps': 2, 'holding_loss_steps': []}
        self.assertEqual(fault_class(status), 'command_changed_without_measured_holding_loss')
        status['changed_command_steps'] = 0
        self.assertEqual(fault_class(status), 'window_reached_without_command_change')
        status['observed_window_steps'] = 0
        self.assertEqual(fault_class(status), 'window_not_reached')

    def test_preexisting_failure_is_not_fault_associated_regression(self):
        clean = {'supported': True, 'valid': True, 'success': False}
        fault = dict(clean)
        self.assertEqual(paired_outcome(fault, clean), 'both_failed')
        clean['success'] = True
        self.assertEqual(paired_outcome(fault, clean), 'fault_associated_failure')
        clean['valid'] = False
        self.assertEqual(paired_outcome(fault, clean), 'unknown_invalid_pair')
        fault['supported'] = False
        self.assertEqual(paired_outcome(fault, clean), 'unsupported')

    def test_attachment_gain_is_not_task_success(self):
        witnesses = [{'physical_steps': 5, 'attachment_gains_at_call_boundaries': [{'arm': 0}]}]
        self.assertEqual(recovery_class(False, witnesses), 'failed_after_attachment_gain_during_repair')
        self.assertEqual(recovery_class(True, []), 'completed_without_positive_step_repair')
        witnesses[0]['attachment_gains_at_call_boundaries'] = []
        self.assertEqual(recovery_class(False, witnesses), 'failed_after_repair_without_measured_attachment_gain')

if __name__ == '__main__': unittest.main()
