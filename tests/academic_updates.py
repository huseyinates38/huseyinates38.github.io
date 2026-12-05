#!/usr/bin/env python3
"""Release gate for reviewed publication, conference, COST and visitor updates.

Default: final HTML, downloads, search/assistant data and real JS answer engines.
--browser: additionally exercise 45 local page loads in Chromium for CI.
No external requests, model downloads or source-building side effects are needed.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import threading
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup as Soup
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / '_site'
CFG = json.loads((ROOT / 'content/academic-updates.json').read_text())
VISITING = json.loads((ROOT / 'content/visiting-2221.json').read_text())
CONFERENCE = json.loads((ROOT / 'content/conference-biltek-2027.json').read_text())
FUNDING = CFG['publication']['funding']
import sys
sys.path.insert(0, str(ROOT / 'scripts'))
from public_retirements import REVIEWED as RETIREMENT_REVIEWED, REMOVED, RETIRED_TEXT, date_label
from publication_metrics import RECORDS as JOURNAL_METRICS, get_record, annotation, LABELS as METRIC_LABELS, CAREER_SSCI, CAREER_LABELS
from collaboration_caiyan_liu import REVIEWED as CAIYAN_REVIEWED
CV_REVIEWED = max(VISITING['reviewed'], FUNDING['reviewed'], RETIREMENT_REVIEWED, CAIYAN_REVIEWED)
CV_DATE = {lang: date_label(CV_REVIEWED, lang) for lang in ('en', 'tr', 'de')}
LANGS = ('en', 'tr', 'de')
DOI = '10.1016/j.compedu.2026.105805'
VISITING_PAGE = 'proposal-visiting-researchers-2221.html'
CONFERENCE_PAGE = 'conference-biltek-2027.html'
CONFERENCE_TITLE = 'What can students do when AI support is removed? A comparison of three experiments in mathematics and science education'
MEMBERS = VISITING['members']
NAMES = [member['name'] for member in MEMBERS]
SLUGS = [member['slug'] for member in MEMBERS]
PRIVATE = re.compile(r'(?:drive\.google\.com/(?:file|drive)|docs\.google\.com/(?:document|spreadsheets|presentation)/d/|1059B\d{8,}|libfile_|file-inline-libfile_)', re.I)
BAD_2221_STATUS = re.compile(r'application(?:s)? in preparation|applications? are being prepared|başvuru hazırlığında|başvuru(?:lar)? hazırlanıyor|Antr(?:ag|äge) in Vorbereitung|werden vorbereitet|desteklenmektedir|funding awarded|funding approved|Förderung bewilligt', re.I)
SUBMITTED_2221 = {
    'en': re.compile(r'\bsubmitted\b', re.I),
    'tr': re.compile(r'başvuru(?:su|lar|ları)? (?:yapıldı|yapılan|sunuldu)', re.I),
    'de': re.compile(r'\beingereicht\w*\b', re.I),
}
QUESTIONS = {
    'en': {'cost': 'COST activities', 'endueai': 'COST CA25177 ENDUeAI', 'sciepi': 'SciEpi-Feedback status', 'roster': 'Who is on the 2221 team?', 'paper': 'Show 2027 publications', 'kazem_visit': 'Kazem Banihashem visit', 'omid_visit': 'Omid Noroozi 2221 visit dates', 'biltek': 'BILTEK 2027 presentation'},
    'tr': {'cost': 'COST çalışmaları', 'endueai': 'COST CA25177 ENDUeAI', 'sciepi': 'SciEpi-Feedback durumu', 'roster': '2221 ekibinde kimler var?', 'paper': '2027 yayınlarını göster', 'kazem_visit': 'Kazem Banihashem ziyareti', 'omid_visit': 'Omid Noroozi 2221 ziyaret tarihleri', 'biltek': 'BİLTEK 2027 bildirisi'},
    'de': {'cost': 'COST-Aktivitäten', 'endueai': 'COST CA25177 ENDUeAI', 'sciepi': 'SciEpi-Feedback Status', 'roster': 'Wer gehört zum 2221-Team?', 'paper': 'Publikationen 2027', 'kazem_visit': 'Kazem Banihashem Besuch', 'omid_visit': 'Omid Noroozi 2221 Besuchstermine', 'biltek': 'Biltek 2027 Vortrag'},
}


def text(node):
    return node.get_text(' ', strip=True) if node else ''


def normalized(value):
    value = value.lower().replace('ı', 'i').replace('ß', 'ss')
    return ''.join(c for c in unicodedata.normalize('NFKD', value) if not unicodedata.combining(c))


def folder(lang):
    return SITE / ('' if lang == 'en' else lang)


@functools.lru_cache(maxsize=None)
def read(path):
    return Soup(Path(path).read_text(encoding='utf-8'), 'html.parser')


def embedded(doc, id_):
    node = doc.find(id=id_)
    assert node is not None, ('missing embedded data', id_)
    return json.loads(node.string or node.get_text())


def publication_dois(doc):
    values = []
    for item in doc.select('.publication'):
        links = item.select('a[href*="doi.org/"]')
        assert len(links) == 1, ('publication DOI links', text(item.h3))
        values.append(links[0]['href'].split('doi.org/', 1)[1].lower())
    assert len(values) == len(set(values)) == 24, ('publication count', len(values))
    return set(values)


def assert_current_2221(value, label):
    assert not BAD_2221_STATUS.search(value), (label, 'incorrect 2221 status')
    assert SUBMITTED_2221[label[0]].search(value), (label, 'submitted 2221 status missing')
    assert not re.search(r'Moritz\s+Krell|Elena\s+Novak', value, re.I), (label, 'closed 2027 visitor')
    assert not PRIVATE.search(value), (label, 'private record leaked')


def check_links(doc, source):
    ids = [n['id'] for n in doc.select('[id]')]
    assert len(ids) == len(set(ids)), (source, 'duplicate ID')
    for a in doc.select('a[href]'):
        u = urlsplit(a['href'])
        if u.scheme or u.netloc:
            continue
        target = ((SITE / unquote(u.path).lstrip('/')) if u.path.startswith('/') else
                  (source.parent / unquote(u.path) if u.path else source)).resolve()
        if target.is_dir():
            target /= 'index.html'
        assert target.is_relative_to(SITE.resolve()) and target.is_file(), (source, a['href'])
        if u.fragment and target.suffix == '.html' and '=' not in u.fragment:
            assert read(target).find(id=unquote(u.fragment)), (source, a['href'], 'missing anchor')


def static_checks(report):
    expected_dois = None
    engine_inputs = []
    for lang in LANGS:
        loc, base = CFG['locales'][lang], folder(lang)
        docs = {name: read(base / name) for name in (
            'index.html', 'publications.html', VISITING_PAGE, CONFERENCE_PAGE, 'research-network.html',
            'about.html', 'assistant.html', 'search.html', 'proposals.html',
            'proposal-sciepi-feedback.html', 'team.html', 'project-space-debris.html', FUNDING['project_page'],
            'person-naomi-winstone.html', *[m['profile'] for m in MEMBERS],
            'person-moritz-krell.html', 'person-elena-novak.html')}
        pubs = docs['publications.html']
        dois = publication_dois(pubs)
        if expected_dois is None:
            expected_dois = dois
        assert dois == expected_dois, (lang, 'different DOI catalogue')
        matches = [a for a in pubs.select('.publication') if DOI in str(a)]
        assert len(matches) == 1, (lang, 'new publication duplicated or missing')
        item = matches[0]
        assert item['data-year'] == '2027' and text(item.select_one('.year')) == '2027'
        assert text(item.h3) == CFG['publication']['title']
        assert all(x in text(item) for x in ('Computers & Education', '258', '105805', DOI))
        assert FUNDING['note'][lang] in text(item)
        assert item.select_one('a[href="' + FUNDING['project_page'] + '#related-publication"]')
        assert item.select_one('a[href="' + FUNDING['source_url'] + '"]')
        linked = docs[FUNDING['project_page']].select_one('#related-publication')
        assert linked and DOI in text(linked) and FUNDING['note'][lang] in text(linked)
        assert linked.select_one('a[href="publications.html#' + item['id'] + '"]')
        assert linked.select_one('time')['datetime'] == FUNDING['reviewed']
        assert FUNDING['note'][lang] in text(docs['index.html'].select_one('#latest-academic-updates'))
        assert pubs.select_one('#pub-year option[value="2027"]')
        assert re.search(r'\b24\b', text(pubs.select_one('#pub-count')))
        assert text(pubs.select_one('#publication-metrics .journal-metrics-source')) == METRIC_LABELS[lang]['source']
        assert len(pubs.select('.publication[data-quartile="Q1"]')) == 22
        assert len(pubs.select('.publication[data-quartile="Q4"]')) == 2
        assert CAREER_SSCI['count'] == 24
        assert text(pubs.select_one('#career-ssci-total')) == CAREER_LABELS[lang]['total'] + ': 24'
        assert text(docs['index.html'].select_one('#career-ssci-stat strong')) == '24'
        assert CAREER_LABELS[lang]['home'] in text(docs['index.html'].select_one('#career-ssci-stat'))
        assert text(docs['about.html'].select_one('#career-ssci-about')) == CAREER_LABELS[lang]['total'] + ': 24'
        assert len(pubs.select('.publication[data-index="SSCI"]')) == 24
        assert not pubs.select('.publication[data-index="SCIE"]')
        assert not pubs.select('#pub-index option[value="SCIE"]')
        summary = text(pubs.select_one('#publication-metrics .journal-metrics-totals:not(#career-ssci-total)'))
        assert '24 SSCI' in summary and '22 Q1' in summary and '2 Q4' in summary and 'SCIE' not in summary
        for article in pubs.select('.publication'):
            doi = article.select_one('a[href*="doi.org/"]')['href'].split('doi.org/',1)[1].casefold()
            row = JOURNAL_METRICS[doi]
            assert article['data-quartile'] == row['quartile'] and article['data-index'] == row['index']
            assert article['data-impact-factor'] == row['impact_factor']
            metric = text(article.select_one('.journal-metrics'))
            assert all(x in metric for x in (row['quartile'],row['index'],row['impact_factor']))
        assert docs['index.html'].select_one('a[href="publications.html#' + item['id'] + '"]')
        assert docs['index.html'].select_one('#latest-academic-updates')

        # An accepted abstract must remain distinct from the journal bibliography.
        conference = docs[CONFERENCE_PAGE]
        body = text(conference.main)
        assert CONFERENCE['paper_title'] == CONFERENCE_TITLE
        assert (CONFERENCE['date_start'], CONFERENCE['date_end']) == ('2027-01-23', '2027-01-28')
        assert all(value in body for value in (CONFERENCE_TITLE, CONFERENCE['status'][lang],
                                               CONFERENCE['dates'][lang], CONFERENCE['location'][lang]))
        assert 'Hüseyin Ateş' in body and 'BİLTEK' in body
        assert not any(CONFERENCE_TITLE in text(item) for item in pubs.select('.publication'))
        for name in ('index.html', 'publications.html', 'about.html'):
            assert docs[name].select_one(f'a[href="{CONFERENCE_PAGE}"]'), (lang, name, 'conference entry missing')
        canonical = conference.select_one('link[rel="canonical"]')
        expected_url = 'https://huseyinates38.github.io/' + ('' if lang == 'en' else lang + '/') + CONFERENCE_PAGE
        assert canonical and canonical['href'] == expected_url, (lang, 'conference canonical')
        assert expected_url in (SITE / 'sitemap.xml').read_text(), (lang, 'conference sitemap')

        page = docs[VISITING_PAGE]
        assert page.select_one('#visiting-researcher-plans')
        assert text(page.h1) == VISITING['locales'][lang]['page_title']
        cards = page.select('.visiting-plan-card')
        assert [c['data-visiting-researcher'] for c in cards] == SLUGS
        assert len(cards) == 4
        assert VISITING['status_code'] == 'submitted' and VISITING['application_call'] == '2026/4'
        assert_current_2221(text(page.main), (lang, VISITING_PAGE))
        record_date = page.select_one('#visiting-researcher-plans time')
        assert record_date['datetime'] == VISITING['reviewed']
        assert text(record_date) == VISITING['locales'][lang]['reviewed_date']
        for card, member in zip(cards, MEMBERS):
            assert card['id'] == 'visit-' + member['slug']
            assert text(card.h3) == member['name']
            assert text(card.h4) == member['title'][lang]
            assert text(card.select_one('.status-pill')) == VISITING['locales'][lang]['status_label']
            assert member['institution'][lang] in text(card)
            assert member['summary'][lang] in text(card)
            assert member['planned_visit'][lang] in text(card)
            assert card.select_one('a[href="' + member['profile'] + '"]')
            profile = docs[member['profile']].select_one('#visiting-2221')
            assert profile and member['title'][lang] in text(profile)
            assert_current_2221(text(profile), (lang, member['slug']))
        for slug in VISITING['closed_2027_profile_slugs']:
            assert not docs['person-' + slug + '.html'].select(f'a[href^="{VISITING_PAGE}"]')
        pipeline = [a for a in docs['proposals.html'].select('.pipeline-card') if a.select_one(f'a[href="{VISITING_PAGE}"]')]
        assert len(pipeline) == 1 and pipeline[0]['data-proposal-state'] == 'submitted'
        assert 'status-submitted' in pipeline[0].select_one('.status-pill')['class']
        home_2221 = docs['index.html'].select_one(f'.showcase-news-card a[href="{VISITING_PAGE}"]').find_parent('article')
        assert VISITING['locales'][lang]['status_label'] in text(home_2221)

        cost = docs['research-network.html'].select_one('#cost-endueai')
        assert cost and all(x in text(cost) for x in ('CA25177', 'ENDUeAI', 'WG1', 'WG6'))
        assert CFG['cost']['role'][lang] in text(cost)
        assert {text(c.strong) for c in cost.select('.working-group-card')} == {'WG1', 'WG6'}
        assert cost.select_one('a[href="' + CFG['cost']['official_url'] + '"]')
        assert cost.select_one('time')['datetime'] == CFG['reviewed'], (lang, 'unchanged COST review date advanced')
        assert docs['about.html'].select_one('#cost-membership')
        assert 'SciEpi' in text(docs['proposal-sciepi-feedback.html'].main)
        assert 'CA25177' not in text(docs['proposal-sciepi-feedback.html'].select_one('.pagehero'))
        for kind in ('page', 'cv'):
            date = docs['about.html'].select_one(f'[data-record-date="{kind}"] time')
            assert date and date['datetime'] == CV_REVIEWED and text(date) == CV_DATE[lang]

        # Protect the earlier roster and editorial corrections after the new final pass.
        assert len(docs['team.html'].select('#project-team-1002 .person-card')) == 4
        project = docs['project-space-debris.html']
        assert len(project.select('#project-1002-team .person-card')) == 4
        assert project.select_one('#funding-decision-note') is None
        assert not re.search(r'Destek kararı kaydı|Funding decision evidence|Nachweis der Förderentscheidung', text(project.main))
        naomi = docs['person-naomi-winstone.html']
        assert '2219' in text(naomi.main) and 'Surrey' in text(naomi.main)
        assert naomi.select_one('a[href="proposal-feedback-fading.html"]')
        assert not re.search(r'manuscript|manuskript|makale|co-author', text(naomi.main), re.I)

        facts = embedded(docs['assistant.html'], 'assistant-facts')
        kb = embedded(docs['assistant.html'], 'assistant-knowledge')
        search = embedded(docs['search.html'], 'site-search-data')
        accepted = facts['conferences']['biltek-2027']
        assert accepted['paper_title'] == CONFERENCE_TITLE and accepted['url'] == CONFERENCE_PAGE
        assert accepted['stage'] == CONFERENCE['status'][lang]
        assert accepted['date'] == CONFERENCE['dates'][lang]
        assert accepted['location'] == CONFERENCE['location'][lang]
        for corpus_name, rows in [('search', search), ('assistant', kb['records'])]:
            conference_rows = [r for r in rows if r['url'].split('#')[0] == CONFERENCE_PAGE]
            assert conference_rows, (lang, corpus_name, 'no conference source')
            assert normalized(CONFERENCE_TITLE) in normalized(json.dumps(conference_rows, ensure_ascii=False))
        visit = facts['projects']['2221']
        assert [m['slug'] for m in visit['members']] == SLUGS
        assert [m['name'] for m in visit['members']] == NAMES
        assert visit['stage'] == VISITING['locales'][lang]['status_label']
        assert visit['reviewed'] == VISITING['locales'][lang]['reviewed_date']
        assert len(visit['visits']) == 4
        assert_current_2221(json.dumps(visit, ensure_ascii=False), (lang, 'assistant 2221'))
        for member in MEMBERS:
            person = facts['people'][member['slug']]
            links = [s for s in person['studies'] if s['url'].split('#')[0] == VISITING_PAGE]
            assert len(links) == 1 and links[0]['url'].endswith('#visit-' + member['slug'])
            assert person['visiting_2221']['stage'] == visit['stage']
        for slug in VISITING['closed_2027_profile_slugs']:
            assert not any(s['url'].split('#')[0] == VISITING_PAGE for s in facts['people'][slug]['studies'])
        assert facts['projects']['endueai']['stage'] == CFG['cost']['role'][lang]
        assert [g['code'] for g in facts['projects']['endueai']['groups']] == ['WG1', 'WG6']
        assert facts['projects']['cost']['url'] == 'proposal-sciepi-feedback.html'
        assert facts['projects']['endueai']['url'] == 'research-network.html#cost-endueai'
        assert facts['career_ssci'] == CAREER_SSCI
        assert len(facts['publications']) == 24
        assert sum(p['journal_metrics']['quartile']=='Q1' for p in facts['publications']) == 22
        assert sum(p['journal_metrics']['quartile']=='Q4' for p in facts['publications']) == 2
        assert all(p['journal_metrics']['jcr_year'] is None for p in facts['publications'])
        assert len([p for p in facts['publications'] if DOI in p['citation']]) == 1
        paper_facts = next(p for p in facts['publications'] if DOI in p['citation'])
        assert paper_facts['funding']['award'] == FUNDING['award']
        assert any(FUNDING['award'] in r['text'] and r['url'] == FUNDING['project_page'] + '#related-publication' for r in kb['records'])
        assert any(normalized(FUNDING['award']) in r['key'] and r['url'] == paper_facts['url'] for r in search)
        entries = [r for r in search if r['url'].split('#')[0] == VISITING_PAGE]
        assert entries and all(normalized(n) in ' '.join(r['key'] for r in entries) for n in NAMES)
        assert len([r for r in search if DOI in r['key'] and r['url'].startswith('publications.html#')]) == 1
        for corpus_name, rows in [('search', search), ('assistant', kb['records'])]:
            affected = [r for r in rows if r['url'].split('#')[0] == VISITING_PAGE]
            assert affected, (lang, corpus_name, 'no 2221 record')
            for r in affected:
                assert_current_2221(json.dumps(r, ensure_ascii=False), (lang, corpus_name, r['url']))
            joined = json.dumps(rows, ensure_ascii=False)
            searchable = normalized(joined)
            assert DOI in searchable and 'ca25177' in searchable and all(normalized(n) in searchable for n in NAMES)
            assert not PRIVATE.search(joined), (lang, corpus_name, 'private record')
        for name, doc in docs.items():
            assert not PRIVATE.search(str(doc)), (lang, name, 'private record')
            check_links(doc, base / name)
        engine_name = 'german-guide.js' if lang == 'de' else 'academic-answer-engine.js'
        engine_inputs.append({'lang': lang, 'facts': facts, 'corpus': kb,
                              'script': str(SITE / 'assets' / engine_name), 'questions': QUESTIONS[lang]})
        report['languages'].append(lang)
        report['static_pages'] += len(docs)
    return expected_dois, engine_inputs


def download_checks(expected_dois, report):
    downloads = SITE / 'downloads'
    records = json.loads((downloads / 'publication-records.json').read_text())
    assert len(records) == 24 and {r['doi'].lower() for r in records} == expected_dois
    assert set(JOURNAL_METRICS) == expected_dois
    for record in records:
        assert record['journal_metrics'] == get_record(record['doi'])
    assert all(record['title'] != CONFERENCE_TITLE for record in records)
    paper = next(r for r in records if r['doi'].lower() == DOI)
    assert (str(paper['year']), paper['volume'], paper['article_number']) == ('2027', '258', '105805')
    assert paper['title'] == CFG['publication']['title']
    assert paper['funding']['award'] == FUNDING['award'] and paper['funding']['source_url'] == FUNDING['source_url']
    bib = (downloads / 'selected-publications.bib').read_text()
    ris = (downloads / 'selected-publications.ris').read_text()
    assert FUNDING['award'] in bib and FUNDING['award'] in ris
    bib_dois = re.findall(r'^\s*doi\s*=\s*\{([^}]+)\}', bib, re.M | re.I)
    ris_dois = re.findall(r'^DO\s+-\s+(.+)$', ris, re.M)
    for kind, values in [('BibTeX', bib_dois), ('RIS', ris_dois)]:
        assert len(values) == 24 and {v.lower() for v in values} == expected_dois, kind
        assert values.count(DOI) == 1, (kind, 'duplicate new DOI')
    assert len(re.findall(r'^@article\{', bib, re.M)) == 24
    assert len(re.findall(r'^TY\s+-\s+JOUR$', ris, re.M)) == 24
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
          'dcterms': 'http://purl.org/dc/terms/'}
    for lang, stem in [('en', 'Huseyin_Ates_Public_Academic_CV'), ('tr', 'Huseyin_Ates_Akademik_Ozgecmis_TR')]:
        date = CV_DATE[lang]
        pages = [p.extract_text() for p in PdfReader(downloads / (stem + '.pdf')).pages]
        assert len(pages) == 4 and all(date in p for p in pages), (lang, 'CV pages/date')
        all_text = '\n'.join(pages)
        assert FUNDING['award'] in pages[1]
        assert CAREER_LABELS[lang]['total'] + ': 24' in ' '.join(pages[0].split())
        for doi in (DOI,'10.1186/s41239-026-00614-9','10.1007/s10639-024-12970-y','10.30191/ETS.202401_27(1).RP05'):
            row = get_record(doi)
            assert all(x in pages[1] for x in (row['index'],row['impact_factor'],row['quartile']))
        assert normalized(CONFERENCE_TITLE) in normalized(' '.join(all_text.split())), (lang, 'conference missing from PDF CV')
        assert normalized(CONFERENCE['status'][lang]) in normalized(all_text), (lang, 'accepted status missing from PDF CV')
        assert DOI in all_text and all(x in all_text for x in ('CA25177', 'WG1', 'WG6'))
        assert all(name in pages[2] for name in NAMES), (lang, 'four submitted CV records')
        assert '2221' in pages[2] and VISITING['locales'][lang]['status_label'] in pages[2]
        assert '2221' not in pages[3], (lang, 'submitted applications left on development page')
        assert not PRIVATE.search(all_text)
        with ZipFile(downloads / (stem + '.docx')) as archive:
            doc = ET.fromstring(archive.read('word/document.xml'))
            body = doc.find('w:body', ns)
            doc_pages = ['']
            for paragraph in body.findall('w:p', ns):
                if paragraph.find('.//w:br[@w:type="page"]', ns) is not None:
                    doc_pages.append('')
                doc_pages[-1] += ' '.join(t.text or '' for t in paragraph.findall('.//w:t', ns)) + '\n'
            assert len(doc_pages) == 4, (lang, 'DOCX page breaks')
            joined = '\n'.join(doc_pages)
            assert FUNDING['award'] in doc_pages[1]
            assert normalized(CONFERENCE_TITLE) in normalized(' '.join(joined.split())), (lang, 'conference missing from DOCX CV')
            assert normalized(CONFERENCE['status'][lang]) in normalized(joined), (lang, 'accepted status missing from DOCX CV')
            assert DOI in joined and all(x in joined for x in ('CA25177', 'WG1', 'WG6'))
            assert all(name in doc_pages[2] for name in NAMES)
            assert '2221' in doc_pages[2] and VISITING['locales'][lang]['status_label'] in doc_pages[2]
            assert '2221' not in doc_pages[3]
            footer_text = ' '.join(' '.join(t.text or '' for t in ET.fromstring(archive.read(n)).findall('.//w:t', ns))
                                   for n in archive.namelist() if re.fullmatch(r'word/footer\d+\.xml', n))
            assert date in footer_text, (lang, 'DOCX date')
            modified = ET.fromstring(archive.read('docProps/core.xml')).find('dcterms:modified', ns)
            assert modified is not None and modified.text.startswith(CV_REVIEWED)
        report['cv_pages'][lang] = 4
    report['publication_exports'] = 24


for _lang, _query in {'en':'How many SSCI articles in total?', 'tr':'Toplam kaç SSCI makaleniz var?', 'de':'Wie viele SSCI-Artikel insgesamt?'}.items():
    QUESTIONS[_lang]['career_ssci'] = _query


def engine_checks(inputs, report):
    node = shutil.which('node') or os.environ.get('CODEX_PRIMARY_RUNTIME_NODE')
    assert node, 'Node is required to check the deployed deterministic answer engines'
    script = r'''
const fs = require('fs'), vm = require('vm');
const rows = JSON.parse(fs.readFileSync(0, 'utf8'));
const output = rows.map(row => {
  const sandbox = {window:{}}; vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(row.script, 'utf8'), sandbox, {timeout:5000});
  const engine = sandbox.window.AcademicAnswerEngine.create(row.facts, row.corpus);
  const answers = {};
  for (const [key, question] of Object.entries(row.questions)) {
    engine.reset(); answers[key] = engine.answer(question);
  }
  return {lang:row.lang, answers};
});
process.stdout.write(JSON.stringify(output));
'''
    result = subprocess.run([node, '-e', script], input=json.dumps(inputs, ensure_ascii=False),
                            text=True, capture_output=True, timeout=30, check=True)
    facts_by_language = {row['lang']: row['facts'] for row in inputs}
    for row in json.loads(result.stdout):
        lang, answers = row['lang'], row['answers']
        assert all(a and a.get('text') for a in answers.values()), (lang, answers)
        generic = answers['cost']
        assert {s['url'] for s in generic['sources']} == {'research-network.html#cost-endueai', 'proposal-sciepi-feedback.html'}
        assert all(x in generic['text'] for x in ('CA25177', 'SciEpi', 'WG1', 'WG6'))
        network = answers['endueai']
        assert [s['url'] for s in network['sources']] == ['research-network.html#cost-endueai']
        assert CFG['cost']['role'][lang] in network['text'] and 'SciEpi' not in network['text']
        proposal = answers['sciepi']
        assert [s['url'] for s in proposal['sources']] == ['proposal-sciepi-feedback.html']
        assert 'SciEpi' in proposal['text'] and 'CA25177' not in proposal['text']
        roster = answers['roster']['text']
        assert all(roster.count(name) == 1 for name in NAMES), (lang, roster)
        assert VISITING['locales'][lang]['status_label'] in roster
        assert_current_2221(roster, (lang, 'roster answer'))
        assert DOI in answers['paper']['text'] and '2027' in answers['paper']['text']
        conference = answers['biltek']
        assert all(value in conference['text'] for value in (CONFERENCE_TITLE, CONFERENCE['status'][lang],
                                                              CONFERENCE['dates'][lang], CONFERENCE['location'][lang]))
        assert CONFERENCE_PAGE in {s['url'] for s in conference['sources']}, (lang, 'conference answer source')
        for answer_key, slug in [('kazem_visit', 'kazem-banihashem'), ('omid_visit', 'omid-noroozi')]:
            person = facts_by_language[lang]['people'][slug]
            visit = person['visiting_2221']
            answer = answers[answer_key]
            assert all(visit[field] in answer['text'] for field in ('stage', 'planned_visit', 'scope')), (lang, answer_key, answer)
            assert VISITING_PAGE + '#visit-' + slug in {s['url'] for s in answer['sources']}, (lang, answer_key, 'missing visit source')
            general_stage = person.get('stage', '')
            if general_stage and general_stage != visit['stage']:
                assert general_stage not in answer['text'], (lang, answer_key, 'unrelated general status')
            assert_current_2221(answer['text'], (lang, answer_key))
        assert answers['career_ssci']['text'].count('24') >= 2
        assert '23' not in answers['career_ssci']['text']
        assert answers['career_ssci']['sources'][0]['url'] == 'publications.html#career-ssci-total'
        report['engine_answers'] += len(answers)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def browser_checks(report):
    from playwright.sync_api import sync_playwright, expect
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright() as playwright:
            executable = shutil.which('chromium') or shutil.which('google-chrome')
            launch = {'args': ['--no-sandbox']}
            if executable:
                launch['executable_path'] = executable
            browser = playwright.chromium.launch(**launch)
            page = browser.new_page(reduced_motion='reduce')
            page.on('pageerror', lambda error: report['errors'].append(str(error)))
            page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin) else route.abort())
            for width in (390, 768, 1440):
                page.set_viewport_size({'width': width, 'height': 1000})
                for lang in LANGS:
                    pre = '' if lang == 'en' else lang + '/'
                    for name in ('publications.html', VISITING_PAGE, CONFERENCE_PAGE, 'research-network.html', 'assistant.html'):
                        page.goto(origin + pre + name, wait_until='load')
                        assert page.locator('h1').count() == 1
                        if name == 'publications.html':
                            page.locator('#pub-year').select_option('2027')
                            expect(page.locator('.publication:visible')).to_have_count(1)
                            assert DOI in page.locator('.publication:visible').inner_text()
                            assert re.search(r'\b1\b', page.locator('#pub-count').inner_text())
                            page.locator('#pub-reset').click()
                            expect(page.locator('.publication:visible')).to_have_count(24)
                            page.locator('#pub-quartile').select_option('Q4')
                            expect(page.locator('.publication:visible')).to_have_count(2)
                            page.locator('#pub-index').select_option('SSCI')
                            expect(page.locator('.publication:visible')).to_have_count(2)
                            assert page.locator('#pub-index option[value="SCIE"]').count() == 0
                            assert '10.1080/03670244.2020.1865339' in ' '.join(page.locator('.publication:visible').all_inner_texts())
                            page.locator('#pub-reset').click()
                            expect(page.locator('.publication:visible')).to_have_count(24)
                            report['browser_interactions'] += 5
                        elif name == VISITING_PAGE:
                            assert page.locator('.visiting-plan-card:visible').count() == 4
                        elif name == 'assistant.html':
                            for key in ('cost', 'roster', 'biltek'):
                                page.locator('#chat-clear').click()
                                page.locator('#chat-question').fill(QUESTIONS[lang][key])
                                page.locator('#chat-send').click()
                                answer = page.locator('.chat-assistant').last
                                expect(answer).to_contain_text('CA25177' if key == 'cost' else CONFERENCE_TITLE if key == 'biltek' else NAMES[0])
                                value = answer.inner_text()
                                if key == 'cost':
                                    assert all(x in value for x in ('CA25177', 'SciEpi', 'WG1', 'WG6'))
                                    assert answer.locator('a[href="research-network.html#cost-endueai"]').count() == 1
                                    assert answer.locator('a[href="proposal-sciepi-feedback.html"]').count() == 1
                                elif key == 'biltek':
                                    assert CONFERENCE['status'][lang] in value
                                    assert answer.locator(f'a[href="{CONFERENCE_PAGE}"]').count() == 1
                                else:
                                    assert all(n in value for n in NAMES)
                                    assert_current_2221(value, (lang, 'browser roster'))
                                report['browser_interactions'] += 1
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (lang, width, name, 'horizontal overflow')
                        report['browser_page_loads'] += 1
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    assert report['browser_page_loads'] == 45
    assert not report['errors'], report['errors']


def retirement_checks(report):
    for lang in LANGS:
        base = folder(lang)
        assert all(not (base / n).exists() for n in REMOVED), lang
        for path in base.glob('*.html'):
            assert not RETIRED_TEXT.search(path.read_text()), (lang, path.name)
        team = read(base / 'team.html')
        assert team.select_one('#project-team-aub-stem') is None
        assert len(team.select('#project-team-3501 .person-card')) == 7
        assert team.select_one('#project-team-3501 [data-person="yesim-taktat-ates"]')
        assert len(team.select('#project-team-1002 .person-card')) == 4
        konca = read(base / 'person-ahmet-sami-konca.html')
        assert konca.select_one('a[href*="10.3389/fpsyg.2026.1868005"]')
        yesim = read(base / 'person-yesim-taktat-ates.html')
        assert [a['href'] for a in yesim.select('[data-project-record="study"] a')] == ['project-robot-virtual-agent.html']
        facts = embedded(read(base / 'assistant.html'), 'assistant-facts')
        assert 'aub' not in facts['projects']
        assert not {'kibar-gul','naciye-somuncu-demir'}.intersection(facts['people'])
        assert len(facts['projects']['2221']['members']) == 4
        assert 'ahmet-sami-konca' in facts['people']
        assert not RETIRED_TEXT.search(json.dumps(facts, ensure_ascii=False))
        rows = embedded(read(base / 'search.html'), 'site-search-data')
        assert not any(r['url'].split('#')[0] in REMOVED for r in rows)
        assert len(read(base / 'proposals.html').select('.pipeline-card')) == 6
    for name in ('sitemap.xml','assets/assistant-context.json','deployment.json'):
        assert not RETIRED_TEXT.search((SITE / name).read_text()), name
    for stem in ('Huseyin_Ates_Public_Academic_CV','Huseyin_Ates_Akademik_Ozgecmis_TR'):
        assert not RETIRED_TEXT.search('\n'.join(p.extract_text() for p in PdfReader(SITE/'downloads'/(stem+'.pdf')).pages))
        with ZipFile(SITE/'downloads'/(stem+'.docx')) as doc:
            assert not RETIRED_TEXT.search(doc.read('word/document.xml').decode())
    report['retired_proposal_checks'] = 'passed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='Run the bounded Chromium interaction/layout gate')
    args = parser.parse_args()
    report = {'result': 'running', 'languages': [], 'static_pages': 0, 'cv_pages': {},
              'publication_exports': 0, 'engine_answers': 0, 'browser_page_loads': 0,
              'browser_interactions': 0, 'errors': []}
    dois, inputs = static_checks(report)
    download_checks(dois, report)
    engine_checks(inputs, report)
    retirement_checks(report)
    if args.browser:
        browser_checks(report)
    report['result'] = 'passed'
    (ROOT / 'academic-updates-test-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
