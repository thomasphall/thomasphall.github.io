"""Build short, source-ordered scripts from public Jekyll posts."""
import datetime as dt
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
HOST = yaml.safe_load((ROOT / '_config.yml').read_text())['url'].rstrip('/')
PATTERN = re.compile(r'[a-z0-9][a-z0-9-]*')
MD = MarkdownIt('commonmark').enable('table')


def article(path):
    _, front, body = path.read_text().split('---', 2)
    data = yaml.safe_load(front)
    slug = re.sub(r'^\d{4}-\d\d-\d\d-', '', path.stem)
    url = data.get('permalink', '/posts/' + slug + '/')
    if not PATTERN.fullmatch(slug) or not re.fullmatch('/posts/[a-z0-9-]+/', url):
        raise ValueError(f'Unexpected post slug or URL in {path.name}')
    now = dt.datetime.now(ZoneInfo('America/Chicago'))
    date = dt.datetime.fromisoformat(str(data.get('date', path.name[:10])))
    if not date.tzinfo:
        date = date.replace(tzinfo=now.tzinfo)
    if date > now or data.get('hidden') or data.get('published') is False or data.get('short') is False:
        return None
    return dict(slug=slug, data=data, body=body, url=HOST + url)


def paragraphs(body):
    # Ignore code blocks, images, tables, quotations, HTML, link targets and references.
    tokens = MD.parse(body)
    section = ''
    for i, t in enumerate(tokens):
        if t.type != 'inline' or t.level != 1:
            continue
        parts = t.children or []
        if any(c.type in ('html_inline', 'image') or (c.type == 'code_inline' and not re.fullmatch(r'[A-Za-z0-9 -]{1,25}', c.content)) for c in parts):
            continue
        line = ' '.join(''.join(c.content if c.type in ('text','code_inline') else (' ' if c.type.endswith('break') else '') for c in parts).split())
        if tokens[i-1].type == 'heading_open':
            section = re.sub(r'^\d+\.\s*', '', line)
            if section.lower() in ('related posts', 'further reading', 'references', 'sources'):
                break
        elif tokens[i-1].type == 'paragraph_open':
            for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9“])', line):
                if (7 <= len(sentence.split()) <= 30 and len(sentence) <= 190
                        and sentence.endswith(('.', '?', '!'))
                        and not re.search(r'[{}<>\[\]|@/]|https?:|\b(?:disclaimer|personal site|views are|opinions are|click here|read more|see below|above|below)\b', sentence, re.I)):
                    yield section, sentence


def story(post):
    data = post['data']
    custom = HERE / 'scripts' / (post['slug'] + '.json')
    if custom.is_file():
        return json.loads(custom.read_text())
    title = ' '.join((data.get('social_title') or data['title']).split())
    topic = data.get('social_label') or (data.get('categories') or ['Field notes'])[-1]
    options = list(paragraphs(post['body']))
    # Prefer a coherent opening paragraph over disconnected steps from a tutorial.
    lead = []
    for chunk in re.split(r'\n\s*\n', post['body']):
        lead = list(paragraphs(chunk))
        if lead:
            break
    chosen = []
    # Lead with the article's own opening, then one concrete example and a takeaway.
    if len(lead) >= 3 and lead[:3] == options[:3]:
        chosen = lead[:3]
    for k in range(len(chosen), 3):
        group = options[len(options)*k//3:len(options)*(k+1)//3]
        if not group:
            continue
        def rank(pair):
            index, (section, sentence) = pair
            penalty = 5 if re.match(r'^(This|These|It|That|Those|They|Here|But|So|He|She|There)\b', sentence) else 0
            score = 2 if section and section not in [s for s, _ in chosen] else 0
            if k == 0:
                score += max(0, 6 - index)
            elif k == 1:
                score += 4 if re.search(r'\d', sentence) else 0
            else:
                score += 5 if re.search(r'\b(check|verify|measure|run|test|start|before|compare|use|record|confirm|watch|plan)\b',sentence,re.I) else 0
            return score - penalty - abs(len(sentence.split()) - 18)/8
        chosen.append(max(enumerate(group), key=rank)[1])
    if len(chosen) < 2:
        raise ValueError(f"{post['slug']} needs a custom script: insufficient standalone prose")
    scenes = [[str(topic), title, title, 'intro']]
    for i, (section, sentence) in enumerate(chosen):
        heading = section if section and section != title else ['The starting point','A closer look','In practice'][i]
        scenes.append([f'Field note 0{i+1}', heading, sentence, 'quote'])
    scenes.append(['Full article', 'Read the field guide', 'For the full walkthrough, follow the article link in the description.', 'end'])
    return scenes


def eligible():
    return [v for path in sorted((ROOT/'_posts').glob('*.md')) if (v := article(path))]


def find(slug):
    if not PATTERN.fullmatch(slug):
        raise ValueError('Expected the slug only, without a path or date')
    return next((p for p in eligible() if p['slug'] == slug), None)
