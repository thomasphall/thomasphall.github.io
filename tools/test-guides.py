"""Check the paths and social metadata rendered by Chirpy."""
from pathlib import Path
from urllib.parse import urlsplit
import sys

from PIL import Image
from importlib import import_module

Head = import_module('test-social-cards').Head
site = Path(sys.argv[1])
cards = set()
for slug in ('', 'guides', 'tools', 'articles', 'labs', 'start-here', 'virtualization',
             'enterprise-ai', 'homelab', 'security', 'platform-engineering', 'about',
             'archives', 'tags', 'categories'):
    html = (site / slug / 'index.html').read_text()
    assert '<title> |' not in html, slug
    assert 'href=""' not in html, slug
    head = Head()
    head.feed(html)
    images = head.metadata['og:image']
    assert len(images) == 1 and head.metadata['twitter:image'] == images, slug
    path = site / urlsplit(images[0]).path.lstrip('/')
    with Image.open(path) as image:
        assert image.size == (1200, 630), slug
    assert path not in cards, slug
    cards.add(path)
assert 'th-hero' in (site / 'index.html').read_text()
assert 'th-hero' not in (site / 'page2/index.html').read_text()
assert 'th-summary' in (site / 'posts/openshift-vm-unresponsive-alert/index.html').read_text()
print(f'Checked {len(cards)} landing cards, pagination and article overview.')
