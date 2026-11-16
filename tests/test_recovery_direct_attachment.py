import unittest
from repro.recovery_direct_attachment.compiler import source_preservation


class DirectAttachmentTests(unittest.TestCase):
    def test_preserves_array_copy_and_later_mutation(self):
        before = [{'code': 's = robo.state(arm=1)\ng = np.array(s.grasp_point)\nh = g.copy()\nh[2] += 0.1\nrobo.move_to(h, -1, arm=1)'}]
        after = [{'code': '# native header'}, {'code': before[0]['code'].replace('robo.state', 'pl_observe').replace('robo.move_to', 'pl_move')}]
        proof = source_preservation(before, after)
        self.assertTrue(proof['only_native_api_wrapping']); self.assertEqual(proof['source_cells'], 1)
        for changed in (after[1]['code'].replace('g.copy()', 'g'), after[1]['code'].replace('0.1', '0.2')):
            with self.assertRaises(ValueError): source_preservation(before, [after[0], {'code': changed}])

    def test_rejects_dropped_source_cell(self):
        with self.assertRaises(ValueError): source_preservation([{'code': 'robo.state()'}], [{'code': '# header'}])

if __name__ == '__main__': unittest.main()
