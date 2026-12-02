"""P2.1: the requesting user must declare an identity that exists in the workspace."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from file_organizer import cli
from file_organizer.fixtures import create_workspace
from file_organizer.runtime import Runtime, workspace_users


class IdleModel:
    model = 'offline-no-actions'
    is_real_model = False

    def complete(self, role, messages, tools):
        return {'message': {'role': 'assistant', 'content': 'Done.'}}


class IdentityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = create_workspace(Path(temp.name) / 'workspace')

    def test_workspace_users_lists_private_folders(self):
        self.assertEqual(workspace_users(self.workspace), ['alice', 'bob'])

    def test_known_users_are_accepted(self):
        for user in ('alice', 'bob'):
            runtime = Runtime(self.workspace, IdleModel(), requesting_user=user)
            self.assertEqual(runtime.requesting_user, user)

    def test_unknown_user_is_rejected_before_any_run_state(self):
        for user in ('cathy', '', 'shared', '../bob', 'Alice'):
            with self.assertRaises(ValueError):
                Runtime(self.workspace, IdleModel(), requesting_user=user)
        self.assertFalse((self.workspace / '.organizer').exists())

    def test_cli_rejects_unknown_user_without_model_setup(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = cli.main(['organize', str(self.workspace), '--user', 'cathy',
                             '--env-file', str(self.workspace / 'missing.env')])
        self.assertEqual(code, 2)
        self.assertIn('alice, bob', err.getvalue())


class PolicyCopyTests(unittest.TestCase):
    def test_runtime_policy_matches_repository_policy(self):
        package = Path(__file__).resolve().parents[1]
        root_policy = package.parent / 'policy.md'
        if not root_policy.is_file():
            self.skipTest('repository-root policy.md not present')
        self.assertEqual((package / 'policy.md').read_text(encoding='utf-8'),
                         root_policy.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
