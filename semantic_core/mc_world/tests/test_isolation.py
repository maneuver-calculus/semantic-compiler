import unittest
import os
import subprocess
import sys
import time

from mc_world.isolation import boundary_fields, validate_probe, OwnedProcessJob


class IsolationTests(unittest.TestCase):
    def test_profile_disables_environment_and_implicit_roots(self):
        fields = boundary_fields()
        self.assertEqual(fields['environments'], [])
        self.assertEqual(fields['runtimeWorkspaceRoots'], [])
        self.assertEqual(fields['selectedCapabilityRoots'], [])
        self.assertEqual(fields['approvalPolicy'], 'never')

    def test_positive_public_read_and_all_denials_are_required(self):
        with self.assertRaisesRegex(ValueError, 'public'):
            validate_probe([], [], {'active_processes_after_close': 0}, [])

    def test_any_native_route_is_failure(self):
        with self.assertRaisesRegex(ValueError, 'native'):
            validate_probe([], [{'reason': 'NATIVE_ROUTE_OR_DELEGATION'}],
                           {'active_processes_after_close': 0}, [])

    def test_child_tree_must_be_observed_empty(self):
        with self.assertRaisesRegex(ValueError, 'tree'):
            validate_probe([], [], {'parent_exit_observed': True}, [])

    @unittest.skipUnless(os.name == 'nt', 'Windows job implementation')
    def test_owned_job_captures_and_terminates_real_child(self):
        job = OwnedProcessJob()
        program = 'import subprocess,sys,time; subprocess.Popen([sys.executable,"-c","import time; time.sleep(120)"]); time.sleep(120)'
        process = subprocess.Popen([sys.executable, '-c', program], creationflags=4)
        try:
            job.attach_and_resume(process)
            deadline = time.monotonic() + 10
            while job.accounting()['total_processes'] < 2 and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertGreaterEqual(job.accounting()['active_processes'], 2)
        finally:
            result = job.finish()
            process.wait(timeout=10)
        self.assertEqual(result['active_processes_after_close'], 0)
        self.assertGreaterEqual(result['total_processes_observed'], 2)
        self.assertTrue(result['tree_termination_confirmed'])


if __name__ == '__main__':
    unittest.main()
