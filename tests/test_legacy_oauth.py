"""The classic setup CLI must keep credentials out of logs and redirects."""
import base64
import hashlib
import io
import sys
import unittest
from contextlib import ExitStack, redirect_stdout
from getpass import GetPassWarning
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import requests

from dashboard import antigravity as ag, claude


class LegacyOAuthTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        enter = stack.enter_context
        self.output = enter(redirect_stdout(io.StringIO()))
        self.stdin = enter(patch.object(sys, 'stdin'))
        self.stderr = enter(patch.object(sys, 'stderr'))
        self.stdin.isatty.return_value = self.stderr.isatty.return_value = True
        enter(patch.object(ag, 'client_credentials', return_value={
            'client_id': 'example-client', 'client_secret': 'synthetic-private-value'}))
        enter(patch.object(claude, 'load_credentials', return_value=None))
        enter(patch.object(ag, 'load_tokens', return_value=None))
        self.saved = {
            ag: enter(patch.object(ag, 'save_tokens')),
            claude: enter(patch.object(claude, 'save_credentials')),
        }
        self.prompts = {}
        for provider in self.saved:
            enter(patch.object(provider, 'generate_state', return_value='example-state'))
            self.prompts[provider] = enter(patch.object(
                provider, 'getpass', return_value=provider.REDIRECT_URI + '?code=example-code&state=example-state'))
        self.post = enter(patch('requests.post'))
        self.get = enter(patch('requests.get'))
        self.post.return_value.status_code = 200
        self.post.return_value.json.return_value = {'access_token': 'example-access'}

    def test_terminal_prompt_and_pkce(self):
        with self.assertNoLogs(level='DEBUG'):
            for provider, body in ((ag, 'data'), (claude, 'json')):
                with self.subTest(provider=provider.__name__):
                    self.assertTrue(provider.interactive_auth())
                    self.saved[provider].assert_called_once()
                    prompt = self.prompts[provider].call_args.args[0]
                    url = next(line for line in prompt.splitlines() if line.startswith('https://'))
                    params = parse_qs(urlsplit(url).query)
                    self.assertEqual(params['state'], ['example-state'])
                    self.assertEqual(params['redirect_uri'], [provider.REDIRECT_URI])
                    self.assertEqual(params['code_challenge_method'], ['S256'])
                    self.assertNotIn('synthetic-private-value', prompt)
                    kwargs = self.post.call_args.kwargs
                    self.assertIs(kwargs['allow_redirects'], False)
                    verifier = kwargs[body]['code_verifier']
                    self.assertNotIn(verifier, prompt)
                    digest = hashlib.sha256(verifier.encode('ascii')).digest()
                    self.assertEqual(params['code_challenge'], [base64.urlsafe_b64encode(digest).rstrip(b'=').decode()])
                    self.assertEqual(kwargs[body]['code'], 'example-code')
        for marker in ('example-state', 'example-code', 'example-access', 'synthetic-private-value', 'https://'):
            self.assertNotIn(marker, self.output.getvalue())

    def test_rejects_ambiguous_or_unbound_callback_before_exchange(self):
        valid = '?code=c&state=example-state'
        for provider, prompt in self.prompts.items():
            for suffix in ('?code=c', '?state=example-state', '?code=c&state=no', valid + '&state=',
                           valid + '&code=c', valid + '&error=denied', valid + '#untrusted',
                           valid + '&extra=1' * 40, '/other' + valid, '#c#example-state',
                           '?code=c&state=%FF', '?code=&state=example-state'):
                with self.subTest(provider=provider.__name__, suffix=suffix):
                    prompt.return_value = provider.REDIRECT_URI + suffix
                    self.assertFalse(provider.interactive_auth())
            prompt.return_value = 'https://example.invalid/callback' + valid
            self.assertFalse(provider.interactive_auth())
            self.saved[provider].assert_not_called()
        self.post.assert_not_called()

    def test_no_piped_prompt_or_echo_fallback(self):
        for provider, prompt in self.prompts.items():
            for stream in (self.stdin, self.stderr):
                stream.isatty.return_value = False
                self.assertFalse(provider.interactive_auth())
                prompt.assert_not_called()
                stream.isatty.return_value = True
            prompt.side_effect = GetPassWarning
            self.assertFalse(provider.interactive_auth())
        self.post.assert_not_called()

    def test_redirects_blocked_for_sign_in_refresh_and_api(self):
        redirected = Mock(status_code=307, ok=True, text='example-private-response')
        self.post.return_value = self.get.return_value = redirected
        with self.assertLogs(level='WARNING') as logs, patch.object(ag, 'get_valid_access_token', return_value='stub'):
            self.assertFalse(claude.interactive_auth())
            self.assertFalse(ag.interactive_auth())
            self.assertIsNone(ag.refresh_access_token('stub'))
            self.assertIsNone(claude.refresh_access_token({'refreshToken': 'stub'}))
            self.assertIsNone(ag.make_api_request('/test'))
            self.assertIsNone(claude.fetch_usage('stub'))
        self.assertNotIn('example-private-response', ''.join(logs.output))
        self.assertEqual(self.post.call_count, 5)
        self.get.assert_called_once()
        for call in self.post.call_args_list + self.get.call_args_list:
            self.assertIs(call.kwargs['allow_redirects'], False)
        redirected.json.assert_not_called()
        for save in self.saved.values():
            save.assert_not_called()

    def test_bad_responses_do_not_replace_credentials_or_leak_errors(self):
        old = {'accessToken': 'unchanged', 'refreshToken': 'example-refresh'}
        self.post.return_value.json.return_value = {'error': 'example-private-response'}
        with self.assertLogs(level='WARNING') as logs:
            for failure in (None, requests.RequestException('example-private-response')):
                self.post.side_effect = failure
                self.assertIsNone(ag.refresh_access_token('example-refresh'))
                self.assertIsNone(claude.refresh_access_token(old))
        self.assertEqual(old['accessToken'], 'unchanged')
        for marker in ('example-private-response', 'example-refresh'):
            self.assertNotIn(marker, ''.join(logs.output) + self.output.getvalue())
        for save in self.saved.values():
            save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
