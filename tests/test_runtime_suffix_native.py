import ast
import json
from pathlib import Path
import unittest

from repro.program_learning.artifacts import read, sha
from repro.recovery_runtime_suffix.compiler import application, validate
from repro.recovery_native_sources.registry import registered
from scripts.run_fresh_source_replay import MAPPING

ROOT = Path(__file__).resolve().parents[1]


class NativeContextCompilerTests(unittest.TestCase):
    def test_context_body_and_mask_compile_with_exact_source_restoration(self):
        parent=read(ROOT/'runs/recovery-fresh-source-replay-v1-20261116/parents/5.json')
        ref={'path':'docs/recovery-runtime-suffix-preflight-v1.md',
            'sha256':sha(ROOT/'docs/recovery-runtime-suffix-preflight-v1.md')}
        body='if continuation[0] and len(continuation[1]) > 0:\n    return result\nreturn result'
        with registered(MAPPING):
            for masked in (False,True):
                app=application(parent,ref,body=body,monitor='bool(continuation[0])',masked=masked)
                self.assertEqual(json.loads(json.dumps(app)),app)
                self.assertTrue(app['runtime_suffix']['source_preservation_after_removing_context']['only_native_api_wrapping'])
                self.assertEqual(len(app['runtime_suffix']['sites']),7)
                header=ast.parse(app['program']['candidate']['cells'][0]['code'])
                repair=next(n for n in header.body if isinstance(n,ast.FunctionDef) and n.name=='pl_repair')
                self.assertEqual(repair.args.args[-1].arg,'continuation')
                self.assertEqual(ast.dump(ast.Module(body=repair.body,type_ignores=[])),ast.dump(ast.parse(body)))

    def test_context_does_not_bypass_local_or_identity_restrictions(self):
        for body,monitor in [('continuation = ()\nreturn result','True'),
                ('return result','state.success'),('return secret_value','True')]:
            with self.assertRaises(ValueError): validate(body,monitor)


if __name__=='__main__': unittest.main()
