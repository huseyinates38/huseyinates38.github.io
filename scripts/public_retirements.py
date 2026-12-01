#!/usr/bin/env python3
"""Owner-confirmed public withdrawal, applied after legacy input builders.

The older input builders and their stage-specific tests are intentionally left
intact. This last-pass record supersedes them and must run before deriving
public search, assistant context, CVs and final release checksums.
"""
from datetime import date
import json
import re
from urllib.parse import urlsplit

REVIEWED = '2026-12-01'
PROJECT = 'proposal-turkiye-uae-stem.html'
# The two profiles were added solely to document the withdrawn team.
# Existing co-authored publications are never removed.
PROJECT_ONLY = ('kibar-gul', 'naciye-somuncu-demir')
REMOVED = {PROJECT, *('person-' + slug + '.html' for slug in PROJECT_ONLY)}
AFFECTED = {'proposals.html', 'team.html', 'person-ahmet-sami-konca.html',
            'person-yesim-taktat-ates.html', 'about.html', 'assistant.html', 'search.html'}
RETIRED_TEXT = re.compile(r'\bA[ÜU]B\b|Anadolu Universities Union|Anadolu Üniversiteler Birliği|Anadolu-Universitätenverbund|proposal-turkiye-uae-stem|project-team-aub', re.I)
LABELS = {
    'en': {'published': 'Published joint research', 'focus': 'Scientific agency in preschool STEM',
           'study': 'Related study / application', 'stage': 'Application stage',
           'conference': 'TÜBİTAK 2224-A is an event-participation support application and is listed separately from the research proposals above.'},
    'tr': {'published': 'Yayımlanmış ortak araştırma', 'focus': 'Okul öncesi STEM eğitiminde bilimsel özne olma',
           'study': 'İlgili çalışma / başvuru', 'stage': 'Başvuru aşaması',
           'conference': 'TÜBİTAK 2224-A, bilimsel etkinliğe katılım desteği başvurusudur ve yukarıdaki araştırma önerilerinden ayrı listelenir.'},
    'de': {'published': 'Veröffentlichte gemeinsame Forschung', 'focus': 'Wissenschaftliche Handlungsfähigkeit in der frühkindlichen MINT-Bildung',
           'study': 'Zugehörige Studie / Antrag', 'stage': 'Antragsstatus',
           'conference': 'TÜBİTAK 2224-A betrifft die Förderung der Teilnahme an einer wissenschaftlichen Veranstaltung und wird getrennt von den Forschungsanträgen aufgeführt.'}
}

def date_label(value, lang):
    d = date.fromisoformat(value)
    months = {
        'en': ('January','February','March','April','May','June','July','August','September','October','November','December'),
        'tr': ('Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'),
        'de': ('Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember')
    }
    return f'{d.day}{"." if lang == "de" else ""} {months[lang][d.month-1]} {d.year}'

def plain(n):
    return n.get_text(' ', strip=True) if n else ''

def basename(url):
    return urlsplit(url).path.rsplit('/', 1)[-1]

def encode(value):
    return json.dumps(value, ensure_ascii=False).replace('<', '\\u003c')

def apply(docs, lang):
    labels = LABELS[lang]
    for name in REMOVED:
        docs.pop(name, None)
    team = docs['team.html']
    group = team.select_one('#project-team-aub-stem')
    if group: group.decompose()

    # Retain the independently established Konca coauthorship, not the grant.
    konca = docs['person-ahmet-sami-konca.html']
    facts = konca.select_one('#academic-record .profile-facts')
    assert facts is not None
    for row in list(facts.find_all('div', recursive=False)):
        if row.get('data-project-record') == 'study':
            row.decompose()
        elif row.dd and RETIRED_TEXT.search(plain(row.dd)):
            row.dd.string = labels['published']
        elif row.dt and plain(row.dt) in ('Research focus','Araştırma odağı','Forschungsschwerpunkt'):
            row.dd.string = labels['focus']
    # The hero already describes the published research; retain the DOI link.
    contribution = konca.select_one('#ongoing-research')
    if contribution:
        for n in contribution.select('p.lead'):
            if RETIRED_TEXT.search(plain(n)): n.decompose()
        h = contribution.select_one('h2')
        if h: h.string = labels['published']
    for card in team.select('[data-person="ahmet-sami-konca"]'):
        for n in card.select('.relationship-stage'): n.string = labels['published']
        for n in card.select('.person-topic'): n.string = labels['focus']
    assert konca.select_one('a[href*="10.3389/fpsyg.2026.1868005"]')

    # Yeşim retains her 3501 membership and its existing decision status.
    yesim = docs['person-yesim-taktat-ates.html']
    study = yesim.select_one('[data-project-record="study"]')
    assert study and study.select_one('a[href="project-robot-virtual-agent.html"]')
    for a in list(study.select('a[href]')):
        if basename(a['href']) == PROJECT: a.decompose()
    for br in study.select('br'): br.decompose()
    study.dt.string = labels['study']
    stage = yesim.select_one('[data-project-record="stage"]')
    if stage: stage.dt.string = labels['stage']
    # The earlier concise profile removed the visible lead but retained old
    # social/search metadata. Synchronize it without adding redundant prose.
    desc = {
        'en': 'Independent researcher · TÜBİTAK 3501 proposal team',
        'tr': 'Bağımsız araştırmacı · TÜBİTAK 3501 başvuru ekibi',
        'de': 'Unabhängige Forscherin · TÜBİTAK-3501-Antragsteam'
    }[lang]
    for meta in yesim.select('meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]'):
        meta['content'] = desc
    for tag in yesim.select('script[type="application/ld+json"]'):
        data = json.loads(tag.string or '{}')
        def clean_metadata(value):
            if isinstance(value, dict): return {k: clean_metadata(v) for k,v in value.items()}
            if isinstance(value, list): return [clean_metadata(v) for v in value]
            if isinstance(value, str) and RETIRED_TEXT.search(value): return desc
            return value
        tag.string = encode(clean_metadata(data))


    proposals = docs['proposals.html']
    for card in list(proposals.select('.pipeline-card')):
        if card.select_one('a[href="' + PROJECT + '"]'): card.decompose()
    cards = proposals.select('.pipeline-card')
    if cards:
        h = cards[0].find_parent('section').select_one('h2')
        if h:
            for n in list(h.find_all(string=True)):
                if re.search(r'\b7\b', str(n)):
                    n.replace_with(re.sub(r'\b7\b', str(len(cards)), str(n)))
    for p in proposals.main.select('p'):
        if '2224-A' in plain(p) and re.search(r'\bseven\b|\byedi\b|\bsieben\b', plain(p), re.I):
            p.string = labels['conference']
    for t in proposals.select('.pagehero time'):
        if t.get('datetime','') < REVIEWED:
            t['datetime'] = REVIEWED
            t.string = date_label(REVIEWED, lang)

    # Drop links to withdrawn pages, never removing an unrelated coauthor or DOI.
    for name,s in docs.items():
        for a in list(s.select('a[href]')):
            if basename(a['href']) in REMOVED:
                parent = a.find_parent(class_='person-card') or a.find_parent(class_='pipeline-card')
                if parent: parent.decompose()
                else: a.decompose()
    about = docs['about.html']
    for t in about.select('[data-record-date] time'):
        if t.get('datetime','') < REVIEWED:
            t['datetime'] = REVIEWED
            t.string = date_label(REVIEWED, lang)
    # Replace the structured facts BEFORE the academic update regenerates all
    # narratives and search records, including the server-ready context.
    assistant = docs['assistant.html']
    fact_node = assistant.select_one('#assistant-facts')
    data = json.loads(fact_node.string)
    data['projects'].pop('aub', None)
    for slug in PROJECT_ONLY: data['people'].pop(slug, None)
    for person in data['people'].values():
        person['studies'] = [r for r in person.get('studies', []) if basename(r['url']) not in REMOVED]
    p = data['people']['ahmet-sami-konca']
    p.update(stage=labels['published'], focus=labels['focus'], contribution=plain(konca.select_one('.pagehero .lead')))
    fact_node.string = encode(data)
    search = docs['search.html'].select_one('#site-search-data')
    search.string = encode([r for r in json.loads(search.string) if basename(r['url']) not in REMOVED])

    # Do not silently publish remaining obsolete statements.
    for name,s in docs.items():
        if name in ('assistant.html','search.html'): continue
        assert not RETIRED_TEXT.search(str(s)), (lang, name, 'retired proposal reference')
    assert not RETIRED_TEXT.search(fact_node.string), (lang, 'retired assistant facts')
