"""Select newly added posts since the last successful Pages build."""
import json
import os
import subprocess
from pathlib import Path

from story import article, find


def added(base):
    paths = subprocess.check_output([
        'git', 'diff', '--name-only', '-z', '--diff-filter=A', '--no-renames',
        base, 'HEAD', '--', '_posts/'
    ], text=True).split('\0')
    return [p['slug'] for path in map(Path, paths)
            if path.parent == Path('_posts') and path.suffix == '.md' and (p := article(path))]


def select(event):
    if 'workflow_run' not in event:
        slug = event['inputs']['slug'].strip()
        if not find(slug):
            raise ValueError('Enter a published post slug without its date or extension')
        return [slug]
    run = event['workflow_run']
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/pages-deploy.yml/runs?branch=main&status=success&per_page=100"
    builds = json.loads(subprocess.check_output(['gh', 'api', endpoint]))['workflow_runs']
    previous = [b for b in builds if b['run_number'] < run['run_number']]
    if not previous:
        raise RuntimeError('No previous successful build found. Use manual dispatch.')
    return added(max(previous, key=lambda b: b['run_number'])['head_sha'])


if __name__ == '__main__':
    slugs = select(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text()))
    print('Selected', slugs)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print('slugs=' + json.dumps(slugs), file=output)
