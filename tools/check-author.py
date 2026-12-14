from pathlib import Path
from importlib import import_module
from xml.etree import ElementTree
Head = import_module('test-social-cards').Head
root=Path('_site')
base='https://thomasphall.github.io/'
urls={node.text for node in ElementTree.parse(root/'sitemap.xml').findall('./{*}url/{*}loc')}
assert base+'sitemap.xml' in (root/'robots.txt').read_text()
def schema(path):
    h=Head()
    h.feed(path.read_text())
    return h.schemas
person=schema(root/'about/index.html')[0]['mainEntity']
assert person['@type']=='Person' and len(person['sameAs'])==2
count=0
for page in (root/'posts').glob('*/index.html'):
    for item in schema(page):
        if item.get('@type')=='BlogPosting':
            assert item['author']['@id']==person['@id'],page
            assert item['url'] in urls,page
            assert 'About the author' in page.read_text(),page
            count+=1
assert count
print(count,'articles linked to author and sitemap')
