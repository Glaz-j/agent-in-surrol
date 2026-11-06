import tempfile
import unittest
from pathlib import Path

from scripts.run_with_local_proxy import LOCAL_BASE_URL, proxy_environment


class CredentialPairingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.token = Path(self.temp.name) / 'token'
        self.token.write_text('disposable-local-test-token')

    def test_default_bridge_reads_only_local_credential(self):
        self.assertEqual(proxy_environment([], {}, self.token), {
            'OPENAI_BASE_URL': LOCAL_BASE_URL, 'OPENAI_API_KEY': 'disposable-local-test-token'})

    def test_external_environment_endpoint_never_receives_bridge_token(self):
        with self.assertRaisesRegex(ValueError, 'external endpoint'):
            proxy_environment([], {'OPENAI_BASE_URL': 'https://example.invalid/v1'}, self.token)

    def test_cli_override_cannot_redirect_bridge_token(self):
        for args in (['--base-url', 'https://example.invalid/v1'],
                     ['--base-url=https://example.invalid/v1']):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, 'external endpoint'):
                proxy_environment(args, {'OPENAI_BASE_URL': LOCAL_BASE_URL}, self.token)

    def test_unpaired_real_key_is_not_sent_to_default_bridge(self):
        with self.assertRaisesRegex(ValueError, 'explicit'):
            proxy_environment([], {'OPENAI_API_KEY': 'test-provider-key'}, self.token)

    def test_explicit_external_pair_does_not_read_local_file(self):
        self.token.unlink()
        result = proxy_environment(['--base-url', 'https://example.invalid/v1'],
                                   {'OPENAI_API_KEY': 'test-provider-key'}, self.token)
        self.assertEqual(result, {'OPENAI_BASE_URL': 'https://example.invalid/v1'})

    def test_missing_named_key_cannot_fall_back_to_local_token(self):
        with self.assertRaisesRegex(ValueError, 'selected API key'):
            proxy_environment(['--api-key-env', 'OTHER_API_KEY'], {}, self.token)


if __name__ == '__main__':
    unittest.main()
