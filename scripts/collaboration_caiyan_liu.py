"""Add the owner-authorized ongoing Caiyan Liu research relationship at final release.
No private correspondence, identifiers, unpublished results or funding claims.
"""
from pathlib import Path
import copy
import json
from io import BytesIO
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from PIL import Image
from html import escape as e
from bs4 import BeautifulSoup as Soup
from add_1002_team import encoded, normalized, text
from build_german import language_links
from public_retirements import date_label

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'content/collaboration-caiyan-liu.json').read_text())
PAGE = DATA['page']
SLUG = DATA['slug']
REVIEWED = DATA['reviewed']
AFFECTED_PAGES = {PAGE, 'team.html', 'research-network.html', 'index.html', 'about.html', 'assistant.html', 'search.html'}
BASE = 'https://huseyinates38.github.io/'
LOGO = json.loads((ROOT / 'content/institution-logo-sources.json').read_text())['bnu']['selected']
LOGO_PATH = Path('assets/institutions') / LOGO['path']
LOGO_ALT = {
    'en': 'Beijing Normal University logo',
    'tr': 'Beijing Normal University logosu',
    'de': 'Logo der Beijing Normal University',
}

def install_logo():
    """Publish the official logo locally, so visitors do not depend on a hotlink."""
    target = ROOT / '_site' / LOGO_PATH
    if target.is_file():
        return
    local = ROOT / LOGO_PATH
    if local.is_file():
        data = local.read_bytes()
    else:
        request = Request(LOGO['source'], headers={
            'User-Agent': 'Academic-Website-Logo-Verification/1.0',
            'Accept': 'image/jpeg',
        })
        with urlopen(request, timeout=30) as response:
            final = urlsplit(response.geturl())
            if final.scheme != 'https' or final.hostname != 'english.bnu.edu.cn':
                raise ValueError('Unexpected BNU logo source redirect')
            data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError('Unexpected BNU logo file size')
    with Image.open(BytesIO(data)) as image:
        if image.format != 'JPEG' or image.width < 300 or not 3.3 < image.width / image.height < 4.1:
            raise ValueError('Unexpected official BNU logo image')
        image.verify()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def fragment(html):
    return Soup(html, 'html.parser')

def apply(docs, lang):
    l = DATA['locales'][lang]
    name = DATA['name']
    institution = DATA['institution']
    install_logo()
    prefix = '' if lang == 'en' else '../'
    logo_url = prefix + LOGO_PATH.as_posix()
    affiliation = (
        f'<div class="affiliation-list"><div class="affiliation-item">'
        f'<span class="institution-mark"><img src="{e(logo_url)}" alt="{e(LOGO_ALT[lang])}" '
        f'width="120" height="54" loading="lazy" decoding="async"/></span>'
        f'<div><span class="affiliation-kind">{e(l["institution_label"])}</span>'
        f'<a class="institution-name" href="{e(DATA["institution_url"])}">{e(institution)}</a>'
        f'<span class="country-tag">{e(l["country"])}</span></div></div></div>'
    )
    profile_link = f'<a class="textlink" href="{PAGE}">{e(l["profile"])}</a>'
    card = fragment(
        f'<article class="person-card" data-person="{SLUG}"><div class="person-top"><div>'
        f'<p class="micro-label">{e(l["role"])}</p><h3>{e(name)}</h3></div></div>'
        f'<p class="person-topic">{e(l["topic"])}</p>{affiliation}{profile_link}</article>'
    ).article
    team = docs['team.html']
    grid = team.select_one('#collaborators .people-grid')
    if grid is None:
        raise ValueError('Missing final collaborators directory')
    for old in grid.select(f'[data-person="{SLUG}"]'):
        old.decompose()
    grid.append(card)
    # Use the same-language shell; replace only page-specific content and metadata.
    s = copy.deepcopy(team)
    s.main.clear()
    s.main.append(fragment(
        f'<section class="pagehero"><div class="container"><p class="eyebrow">{e(l["role"])}</p>'
        f'<h1>{e(name)}</h1><p class="lead">{e(l["topic"])}</p></div></section>'
    ).section)
    s.main.append(fragment(
        f'<section class="section white" id="academic-record"><div class="container">'
        f'<h2>{e(l["institution_label"])}</h2>{affiliation}'
        f'<p><a class="textlink" href="{e(DATA["affiliation_source"])}">{e(l["source"])}</a></p>'
        f'<dl class="profile-facts"><div><dt>{e(l["status_label"])}</dt><dd>{e(l["stage"])}</dd></div>'
        f'<div><dt>{e(l["contribution_label"])}</dt><dd>{e(l["contribution"])}</dd></div></dl>'
        f'</div></section>'
    ).section)
    s.main.append(fragment(
        f'<section class="section muted" id="ongoing-research"><div class="container">'
        f'<h2>{e(l["ongoing"])}</h2><p>{e(l["summary"])}</p><p>{e(l["boundary"])}</p>'
        f'<p class="academic-record-date">{e(l["review_label"])}: <time datetime="{REVIEWED}">{e(date_label(REVIEWED, lang))}</time></p>'
        f'<a class="textlink" href="team.html#collaborators">{e(l["team"])}</a>'
        f'</div></section>'
    ).section)
    canonical = BASE + ('' if lang == 'en' else lang + '/') + PAGE
    s.title.string = name + ' | Hüseyin Ateş'
    for meta in s.select('meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]'):
        meta['content'] = l['summary']
    for meta in s.select('meta[property="og:title"],meta[name="twitter:title"]'):
        meta['content'] = s.title.string
    for meta in s.select('meta[property="og:url"]'):
        meta['content'] = canonical
    for link in s.select('link[rel="canonical"]'):
        link['href'] = canonical
    for tag in s.select('script[type="application/ld+json"]'):
        tag.decompose()
    ld = s.new_tag('script', type='application/ld+json')
    ld.string = encoded({'@context':'https://schema.org', '@type':'ProfilePage',
                         'url':canonical, 'inLanguage':lang, 'name':name,
                         'description':l['summary'], 'dateModified':REVIEWED,
                         'mainEntity':{'@type':'Person','name':name,
                                       'affiliation':{'@type':'CollegeOrUniversity','name':institution,
                                                      'url':DATA['institution_url']}}})
    s.head.append(ld)
    language_links(s, PAGE, lang)
    docs[PAGE] = s

    # Supplement the historical network poster without changing its snapshot totals.
    network = docs['research-network.html']
    section = fragment(
        f'<section class="section white" id="collaboration-caiyan-liu"><div class="container">'
        f'<h2>{e(l["network"])}</h2><p><strong>{e(name)}</strong></p>{affiliation}'
        f'<p>{e(l["summary"])}</p><p>{e(l["boundary"])}</p>{profile_link}</div></section>'
    ).section
    old = network.select_one('#collaboration-caiyan-liu')
    if old:
        old.replace_with(section)
    else:
        network.main.append(section)

    home = docs['index.html'].select_one('#latest-academic-updates .academic-update-grid')
    for old in home.select(f'[data-person="{SLUG}"]'):
        old.decompose()
    home.append(fragment(
        f'<article class="academic-update-card" data-person="{SLUG}">'
        f'<p class="micro-label">{e(l["role"])}</p><h3>{e(name)}</h3>'
        f'{affiliation}<p>{e(l["topic"])}</p>'
        f'<p>{e(l["stage"])}</p>{profile_link}</article>'
    ).article)

    for page_name in (PAGE, 'team.html', 'research-network.html', 'index.html'):
        page = docs[page_name]
        if not page.select_one('link[href*="team-directory.css"]'):
            page.head.append(page.new_tag('link', rel='stylesheet', href=prefix + 'assets/team-directory.css'))

    facts_tag = docs['assistant.html'].select_one('#assistant-facts')
    facts = json.loads(facts_tag.string)
    facts['people'][SLUG] = {'name':name,'url':PAGE,'role':l['role'],
        'institutions':[institution], 'studies':[], 'stage':l['stage'],
        'contribution':l['contribution'], 'focus':l['summary'], 'degree':''}
    facts_tag.string = encoded(facts)
    search = docs['search.html'].select_one('#site-search-data')
    rows = [r for r in json.loads(search.string) if r['url'] != PAGE]
    rows.append({'title':name,'url':PAGE,'category':'people','label':l['people'],
                 'summary':l['summary'],'key':normalized(name + ' ' + text(s.main))})
    search.string = encoded(rows)
    cv = docs['about.html'].select_one('a[href*="Huseyin_Ates_Public_Academic_CV.pdf"]')
    if cv:
        for time in cv.find_parent('section').select('[data-record-date="page"] time,[data-record-date="cv"] time'):
            time['datetime'] = REVIEWED
            time.string = date_label(REVIEWED, lang)
