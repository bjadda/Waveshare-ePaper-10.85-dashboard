"""Read-only GitHub settings check for a Paperboard fork. Requires gh auth."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
from urllib.parse import quote


def get(repo, endpoint):
    result = subprocess.run(['gh', 'api', '--method', 'GET', 'repos/' + repo + endpoint],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
    if result.returncode:
        return None
    return json.loads(result.stdout or b'{}')


def checks(repo):
    settings = get(repo, '')
    if not settings:
        raise SystemExit('Cannot read the repository. Check its name and gh auth status.')
    branch = quote(settings['default_branch'], safe='')
    for field in ('secret_scanning', 'secret_scanning_push_protection'):
        value = settings.get('security_and_analysis', {}).get(field)
        yield field, None if value is None else value.get('status') == 'enabled'
    tests = {
        '/private-vulnerability-reporting': lambda x: x['enabled'],
        '/vulnerability-alerts': lambda x: True,  # 204 when enabled
        '/automated-security-fixes': lambda x: x['enabled'] and not x['paused'],
        '/code-scanning/default-setup': lambda x: x['state'] == 'configured' and
            {'python', 'javascript-typescript', 'actions'} <= set(x['languages']),
        '/contents/.github/dependabot.yml': lambda x: x['type'] == 'file',
        '/actions/permissions': lambda x: x['enabled'] and x['sha_pinning_required']
            and x['allowed_actions'] == 'selected',
        '/actions/permissions/selected-actions': lambda x: x['github_owned_allowed']
            and not x['verified_allowed'] and not x.get('patterns_allowed'),
        '/actions/permissions/workflow': lambda x: x['default_workflow_permissions'] == 'read'
            and not x['can_approve_pull_request_reviews'],
        '/actions/permissions/fork-pr-contributor-approval':
            lambda x: x['approval_policy'] == 'all_external_contributors',
        '/rules/branches/' + branch: branch_protected,
        '/immutable-releases': lambda x: x['enabled'],
    }
    with ThreadPoolExecutor(4) as pool:
        for path, value in zip(tests, pool.map(lambda p: get(repo, p), tests)):
            try:
                yield path[1:], tests[path](value) if value is not None else None
            except (KeyError, TypeError):
                yield path[1:], None


def branch_protected(rules):
    kinds = {item['type'] for item in rules}
    if not {'deletion', 'non_fast_forward', 'pull_request', 'required_status_checks'} <= kinds:
        return False
    resolved = strict = False
    contexts = set()
    for item in rules:
        params = item.get('parameters', {})
        if item['type'] == 'pull_request':
            resolved |= params.get('required_review_thread_resolution', False)
        if item['type'] == 'required_status_checks':
            strict |= params.get('strict_required_status_checks_policy', False)
            contexts.update(c['context'] for c in params['required_status_checks']
                            if c.get('integration_id') == 15368)  # GitHub Actions
    return resolved and strict and {'test', 'security'} <= contexts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', help='OWNER/REPO')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+', args.repository):
        parser.error('Expected OWNER/REPO')
    passed = True
    for name, ok in checks(args.repository):
        print({True: 'PASS', False: 'REVIEW', None: 'UNAVAILABLE'}[ok], name)
        passed &= bool(ok)
    print('Also verify UI-only settings and tag rules in docs/security-maintenance.md.')
    raise SystemExit(0 if passed else 1)
