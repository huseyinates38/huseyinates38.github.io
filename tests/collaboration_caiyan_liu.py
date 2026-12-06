"""Verify the new collaborator's public surfaces in the final multilingual release."""
import json
from pathlib import Path
from bs4 import BeautifulSoup as Soup
from pypdf import PdfReader
from PIL import Image
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / '_site'
C = json.loads((ROOT / 'content/collaboration-caiyan-liu.json').read_text())
page, name, slug = C['page'], C['name'], C['slug']
context = json.loads((SITE / 'assets/assistant-context.json').read_text())
manifest = json.loads((SITE / 'deployment.json').read_text())
sitemap = (SITE / 'sitemap.xml').read_text()
logo_record = json.loads((ROOT / 'content/institution-logo-sources.json').read_text())['bnu']['selected']
logo_path = 'assets/institutions/' + logo_record['path']
with Image.open(SITE / logo_path) as logo:
    assert logo.format == 'JPEG' and logo.width >= 300 and 3.3 < logo.width / logo.height < 4.1
    logo.verify()
for lang, loc in C['locales'].items():
    prefix = '' if lang == 'en' else lang + '/'
    def read(p):
        return Soup((SITE / (prefix + p)).read_text(), 'html.parser')
    profile = read(page)
    assert profile.html['lang'] == lang and profile.main.h1.get_text(strip=True) == name
    assert loc['boundary'] in profile.main.get_text(' ', strip=True)
    assert profile.select_one('a[href="' + C['affiliation_source'] + '"]')
    assert profile.select_one('link[rel="canonical"]')['href'].endswith('/' + prefix + page)
    assert len(read('team.html').select('#collaborators [data-person="' + slug + '"]')) == 1
    assert read('index.html').select_one('#latest-academic-updates [data-person="' + slug + '"] a[href="' + page + '"]')
    assert read('research-network.html').select_one('#collaboration-caiyan-liu a[href="' + page + '"]')
    for node in (
        profile.select_one('#academic-record'),
        read('team.html').select_one('#collaborators [data-person="' + slug + '"]'),
        read('index.html').select_one('#latest-academic-updates [data-person="' + slug + '"]'),
        read('research-network.html').select_one('#collaboration-caiyan-liu'),
    ):
        logo = node.select_one('.institution-mark img')
        assert logo and logo['src'] == ('' if lang == 'en' else '../') + logo_path
        assert 'Beijing Normal University' in logo['alt']
        assert not node.select_one('.institution-text-mark')
    search = json.loads(read('search.html').select_one('#site-search-data').string)
    assert len([r for r in search if r['url'] == page and r['category'] == 'people']) == 1
    a = read('assistant.html')
    facts = json.loads(a.select_one('#assistant-facts').string)
    person = facts['people'][slug]
    assert person['stage'] == loc['stage'] and not person['studies']
    assert person['institutions'] == [C['institution']]
    knowledge = json.loads(a.select_one('#assistant-knowledge').string)
    assert any(r['url'] == page and name in r['title'] for r in knowledge['records'])
    if lang in context:
        assert name in context[lang]['names']
        assert any(r['url'] == page for r in context[lang]['records'])
    assert prefix + page in manifest['pages']
    assert 'https://huseyinates38.github.io/' + prefix + page in sitemap
    assert name not in read('publications.html').main.get_text(' ', strip=True)
for stem in ('Huseyin_Ates_Public_Academic_CV', 'Huseyin_Ates_Akademik_Ozgecmis_TR'):
    pdf = PdfReader(SITE / 'downloads' / (stem + '.pdf'))
    assert len(pdf.pages) == 4 and name in pdf.pages[3].extract_text()
    with ZipFile(SITE / 'downloads' / (stem + '.docx')) as doc:
        assert name.encode() in doc.read('word/document.xml')
print('Caiyan Liu: EN/TR/DE profiles, team, network, home, search, assistant, sitemap, and EN/TR CV verified.')
