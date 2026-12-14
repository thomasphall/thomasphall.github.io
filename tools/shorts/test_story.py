import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from select_posts import added
from story import article, find, paragraphs, story


class TestShorts(unittest.TestCase):
    def test_exclusions(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / '2020-01-01-example.md'
            for flag in ['published: false', 'short: false', 'hidden: true', 'date: 2099-12-31']:
                path.write_text(f'---\ntitle: Example\n{flag}\n---\nText')
                self.assertIsNone(article(path))

    def test_prose(self):
        line = 'An HTTP probe can detect a failed application.'
        body = f'> {line}\n\n```\n{line}\n```\n\n{line}\n\n## References\n\n{line}'
        self.assertEqual(list(paragraphs(body)), [('', line)])

    def test_path(self):
        with self.assertRaises(ValueError):
            find('../secrets')

    @patch('select_posts.subprocess.check_output')
    def test_selection(self, diff):
        diff.return_value = ''
        self.assertEqual(added('HEAD'), [])
        diff.return_value = ''.join(str(p)+'\0' for p in sorted(Path('_posts').glob('*.md'))[:2])
        self.assertEqual(added('HEAD'), [article(p)['slug'] for p in sorted(Path('_posts').glob('*.md'))[:2] if article(p)])

    def test_automatic(self):
        post = find('openshift-vm-unresponsive-alert')
        scenes = story(post)
        self.assertIn('HTTP probe', scenes[2][2])
        self.assertIn('two minutes', scenes[3][2])
