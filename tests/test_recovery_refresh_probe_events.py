import json
from pathlib import Path
import tempfile
import unittest

from scripts.run_recovery_refresh_probe_preflight import events, choose


class ProbeEventTests(unittest.TestCase):
    def directory(self, lines):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root/'native_runtime').mkdir()
        (root/'native_runtime/messages.json').write_text(json.dumps([
            {'role': 'tool', 'content': json.dumps({'stdout': '\n'.join(lines)})}]))
        return root

    def sequence(self, index, used, *, invoked, reached=False):
        site = {'checkpoint': index, 'step': index+3, 'repair_invocations_before': used,
                'budget': 30, 'features': {'reached': reached}, 'decision': invoked}
        lines = ['REFRESH_RECOVERY_SITE '+json.dumps(site)]
        if invoked:
            lines.append('REFRESH_RECOVERY_BODY '+json.dumps({'checkpoint': index, 'body_sha256': 'a'*64}))
        lines.append('MONITOR_EVENT '+json.dumps({'index': index, 'step': index+3, 'check': True,
                     'fired': invoked, 'repaired': invoked, 'repair_steps': 0}))
        return lines

    def test_zero_step_body_still_consumes_one_native_invocation(self):
        root = self.directory(self.sequence(0, 0, invoked=True, reached=True)
                              + self.sequence(1, 1, invoked=False))
        self.assertEqual(len(events(root)), 2)
        self.assertEqual(choose(root)['checkpoint'], 1)

    def test_wrong_count_and_orphan_body_are_rejected(self):
        root = self.directory(self.sequence(0, 0, invoked=True)+self.sequence(1, 0, invoked=False))
        with self.assertRaises(ValueError): events(root)
        root = self.directory(['REFRESH_RECOVERY_BODY '+json.dumps({'checkpoint': 0})])
        with self.assertRaises(ValueError): events(root)


if __name__ == '__main__': unittest.main()
