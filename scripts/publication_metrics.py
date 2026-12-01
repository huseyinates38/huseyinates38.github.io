#!/usr/bin/env python3
"""Apply the owner's DOI-keyed journal metrics without asserting JCR verification."""
from pathlib import Path
import json
import re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'content/publication-metrics.json').read_text(encoding='utf-8'))
REVIEWED = CONFIG['recorded_on']
RECORDS = CONFIG['records']
CAREER_SSCI = CONFIG['career_ssci']
CAREER_LABELS = {
    'en': {'home': 'SSCI articles (total)', 'total': 'Total published SSCI articles', 'selected': 'Selected list'},
    'tr': {'home': 'SSCI makale (toplam)', 'total': 'Yayımlanmış toplam SSCI makale sayısı', 'selected': 'Seçilmiş yayınlar'},
    'de': {'home': 'SSCI-Artikel (gesamt)', 'total': 'Veröffentlichte SSCI-Artikel insgesamt', 'selected': 'Ausgewählte Publikationen'}
}
LABELS = {
    'en': {'heading': 'Journal metrics for selected publications', 'if': 'Impact Factor',
           'all_q': 'All quartiles', 'q': 'Filter by journal quartile',
           'all_i': 'All indexes', 'i': 'Filter by journal index',
           'unknown': 'Not specified', 'source': 'Journal metrics supplied by the website owner (1 December 2026). JCR reference year and category were not specified; values have not been independently verified. They are journal-level metrics, not article citation impact.',
           'cv': 'Journal metrics: owner-supplied; JCR year/category not specified.'},
    'tr': {'heading': 'Seçilmiş yayınların dergi metrikleri', 'if': 'Etki faktörü',
           'all_q': 'Tüm Q dereceleri', 'q': 'Dergi Q derecesine göre filtrele',
           'all_i': 'Tüm indeksler', 'i': 'Dergi indeksine göre filtrele',
           'unknown': 'Belirtilmemiş', 'source': 'Dergi metrikleri, site sahibinin 1 Aralık 2026 tarihli listesinden alınmıştır. JCR referans yılı ve kategorisi belirtilmemiş, değerler bağımsız olarak doğrulanmamıştır. Bunlar makaleye özgü atıf etkisi değil, dergi metrikleridir.',
           'cv': 'Dergi metrikleri: sağlanan liste; JCR yılı ve kategorisi belirtilmemiştir.'},
    'de': {'heading': 'Zeitschriftenkennzahlen ausgewählter Publikationen', 'if': 'Impact-Faktor',
           'all_q': 'Alle Quartile', 'q': 'Nach Zeitschriftenquartil filtern',
           'all_i': 'Alle Indizes', 'i': 'Nach Zeitschriftenindex filtern',
           'unknown': 'Nicht angegeben', 'source': 'Zeitschriftenkennzahlen gemäß der vom Websiteinhaber am 1. Dezember 2026 bereitgestellten Liste. JCR-Bezugsjahr und Kategorie sind nicht angegeben; die Werte wurden nicht unabhängig verifiziert. Es handelt sich um Kennzahlen der Zeitschriften, nicht um den Zitationseinfluss einzelner Artikel.',
           'cv': 'Zeitschriftenkennzahlen: bereitgestellte Liste; JCR-Jahr/Kategorie nicht angegeben.'}
}

def plain(node):
    return node.get_text(' ', strip=True) if node else ''

def get_record(doi):
    row = RECORDS.get(doi.casefold())
    if row is None:
        return None
    return {**row, 'source': CONFIG['source'], 'recorded_on': REVIEWED,
            'jcr_year': CONFIG['jcr_year'], 'jcr_category': CONFIG['jcr_category'],
            'independently_verified': CONFIG['independently_verified']}

def annotation(row, lang='en', short=False):
    label = 'JIF' if short else LABELS[lang]['if']
    return f"{row['index']} · {label}: {row['impact_factor']} · {row['quartile']}"

def record_for_article(article):
    link = article.select_one('a[href*="doi.org/"]')
    if not link:
        raise ValueError('Missing publication DOI')
    doi = link['href'].split('doi.org/', 1)[1].strip().casefold()
    row = get_record(doi)
    if row and row['journal'].casefold() not in plain(article.select_one('em')).casefold():
        raise ValueError('Journal mismatch for DOI ' + doi)
    return doi, row

def apply(docs, lang):
    page = docs['publications.html']
    labels = LABELS[lang]
    by_id = {}
    seen = set()
    for article in page.select('.publication'):
        doi, row = record_for_article(article)
        if doi in seen:
            raise ValueError('Duplicate publication DOI: ' + doi)
        seen.add(doi)
        if not row:
            continue  # Never infer values for future papers.
        if row['index'] not in ('SSCI', 'SCIE', 'ESCI', 'AHCI') or row['quartile'] not in ('Q1','Q2','Q3','Q4'):
            raise ValueError('Invalid supplied journal classification: ' + doi)
        if not re.fullmatch(r'\d+(?:\.\d+)?', row['impact_factor']):
            raise ValueError('Invalid impact factor: ' + doi)
        by_id[article['id']] = row
        for old in article.select('.journal-metrics'):
            old.decompose()
        article['data-quartile'] = row['quartile']
        article['data-index'] = row['index']
        article['data-impact-factor'] = row['impact_factor']
        p = page.new_tag('p', attrs={'class':'journal-metrics', 'lang':lang})
        # Text labels remain visible; the presentation does not rely on color.
        for i, value in enumerate((row['index'], labels['if'] + ': ' + row['impact_factor'], row['quartile'])):
            span = page.new_tag('span', attrs={'class': 'journal-metric' + (' quartile-' + row['quartile'].lower() if i == 2 else '')})
            span.string = value
            p.append(span)
        article.h3.parent.append(p)
    if set(RECORDS) - seen:
        raise ValueError('The supplied DOI set is missing from the selected publications: ' + ', '.join(sorted(set(RECORDS)-seen)))
    toolbar = page.select_one('#pub-year').parent
    for id_, field, all_label, label in (('pub-quartile','quartile','all_q','q'), ('pub-index','index','all_i','i')):
        if page.select_one('#'+id_):
            page.select_one('#'+id_).decompose()
        control = page.new_tag('select', id=id_, attrs={'aria-label':labels[label]})
        options = [('all',labels[all_label])] + [(v,v) for v in sorted({row[field] for row in by_id.values()})]
        if len(by_id) != len(seen):
            options.append(('unknown', labels['unknown']))
        for value, name in options:
            option = page.new_tag('option', value=value)
            option.string = name
            control.append(option)
        page.select_one('#pub-count').insert_before(control)
    old = page.select_one('#publication-metrics')
    if old: old.decompose()
    panel = page.new_tag('div', id='publication-metrics', attrs={'class':'journal-metrics-overview','lang':lang})
    title = page.new_tag('h2'); title.string = labels['heading']; panel.append(title)
    quartiles = Counter(r['quartile'] for r in by_id.values())
    indexes = Counter(r['index'] for r in by_id.values())
    line = page.new_tag('p', attrs={'class':'journal-metrics-totals'})
    career = page.new_tag('p', id='career-ssci-total', attrs={'class':'journal-metrics-totals', 'data-count':str(CAREER_SSCI['count'])})
    career.string = CAREER_LABELS[lang]['total'] + ': ' + str(CAREER_SSCI['count'])
    panel.append(career)
    line.string = CAREER_LABELS[lang]['selected'] + ': ' + str(len(seen)) + ' · ' + ' · '.join(f'{n} {k}' for k,n in sorted(quartiles.items())) + '  |  ' + ' · '.join(f'{n} {k}' for k,n in sorted(indexes.items()))
    panel.append(line)
    note = page.new_tag('p', attrs={'class':'journal-metrics-source'})
    note.string = labels['source']; panel.append(note)
    toolbar.insert_before(panel)
    # The first homepage statistic previously represented the selected catalogue.
    # Use the owner-confirmed career SSCI count, with a scope-specific label.
    home = docs['index.html']
    stat = home.select_one('.showcase-stat')
    if not stat or not stat.strong:
        raise ValueError('Missing homepage publication statistic')
    stat['id'] = 'career-ssci-stat'
    stat.strong.string = str(CAREER_SSCI['count'])
    label = stat.select('span')[-1]
    label.string = CAREER_LABELS[lang]['home']
    # Add one compact, clearly scoped value in the existing academic profile.
    about = docs['about.html']
    lead = about.select_one('.pagehero .lead') or about.main.select_one('p')
    if not lead: raise ValueError('Missing academic profile lead')
    info = about.new_tag('p', id='career-ssci-about', attrs={'class':'journal-metrics-totals'})
    info.string = CAREER_LABELS[lang]['total'] + ': ' + str(CAREER_SSCI['count'])
    lead.insert_after(info)
    return by_id

def annotate_cv(pages, lang):
    # Keep the existing concise CV selection. Do not expand it to a 24-paper CV.
    # Keep the overall metric separate from the short bibliography in the CV.
    heading = 'Research profile' if lang == 'en' else 'Araştırma profili'
    for i,(kind,value) in enumerate(pages[0]):
        if kind == 'h' and value == heading:
            k, paragraph = pages[0][i+1]
            pages[0][i+1] = (k, paragraph + ' ' + CAREER_LABELS[lang]['total'] + ': ' + str(CAREER_SSCI['count']) + '.')
            break
    found = 0
    for page in pages:
        for index, (kind, value) in enumerate(page):
            if kind != 'p': continue
            match = next((r for doi,r in RECORDS.items() if doi in value.casefold()), None)
            if match:
                page[index] = (kind, value + ' | ' + annotation(match, lang, short=True))
                found += 1
    if found:
        # Append to an existing source note to minimize layout growth.
        for index, (kind, value) in enumerate(pages[1]):
            if kind == 'small' and 'publications.html' in value:
                pages[1][index] = (kind, value + ' ' + LABELS[lang]['cv'])
                break
        else:
            pages[1].append(('small',LABELS[lang]['cv']))
    return found
