"""Exercise the published local handoff and its error paths in normal and optimized Python."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import household_handoff as handoff


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_cli_reports_observed_state_for_each_interruption(self):
        flags = ['-O'] if sys.flags.optimize else []
        raw = subprocess.check_output([sys.executable, *flags, handoff.__file__], text=True)
        before, after = json.loads(raw)
        self.assertEqual([before['interruption'], after['interruption']],
                         ['before_local_commit', 'after_local_commit'])
        for position, row in enumerate((before, after)):
            with self.subTest(position=position):
                self.assertEqual(row['receipts_at_interruption'], position)
                self.assertEqual(row['candidates_at_interruption'], position)
                self.assertEqual(row['new_candidates_on_recovery'], 1 - position)
                self.assertEqual(row['duplicates_on_recovery'], position)
                self.assertEqual(row['local_receipts'], 1)
                self.assertEqual(row['staged_candidates'], 1)
                self.assertEqual(row['recovered_acknowledgments'], 1)
                self.assertEqual(row['persisted_transport'], 'locally_received')
                self.assertEqual(row['after_review'], 'CANDIDATE')
                self.assertEqual(row['after_handoff_and_reopen'], 'OPEN')
                self.assertEqual(row['after_user_completion'], 'DONE')
                self.assertEqual(row['after_user_undo'], 'OPEN')
                self.assertEqual(row['live_provider_writes'], 0)

    def test_swapped_faults_fail_even_with_correct_error_name(self):
        original_tick = handoff.ConsumerWorker.tick
        opposites = {'before_local_commit': 'after_local_commit', 'after_local_commit': 'before_local_commit'}

        def swap(worker, *, fault=None):
            return original_tick(worker, fault=opposites.get(fault))

        with patch.object(handoff.ConsumerWorker, 'tick', swap):
            for requested in opposites:
                with self.subTest(requested=requested), self.assertRaisesRegex(RuntimeError, 'receipts at interruption'):
                    handoff.trace(self.folder / requested, requested)

    def test_fake_acknowledgment_fails_without_persisted_gateway_state(self):
        with patch.object(handoff.Gateway, 'acknowledge', return_value={'status': 'locally_received'}):
            with self.assertRaisesRegex(RuntimeError, 'persisted acknowledgment'):
                handoff.trace(self.folder, 'before_local_commit')

    def test_transport_cannot_close_household_work(self):
        original_snapshot = handoff.Household.snapshot

        def premature_completion(household, *args, **kwargs):
            state = original_snapshot(household, *args, **kwargs)
            if state['actions'] and state['obligations']:
                state['obligations'][0]['status'] = 'DONE'
            return state

        with patch.object(handoff.Household, 'snapshot', premature_completion):
            with self.assertRaisesRegex(RuntimeError, 'household state after transport'):
                handoff.trace(self.folder, 'after_local_commit')


if __name__ == '__main__':
    if sys.argv[1:] == ['--one-mode']:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for flags in ([], ['-O']):
            subprocess.run([sys.executable, *flags, __file__, '--one-mode'], check=True)
