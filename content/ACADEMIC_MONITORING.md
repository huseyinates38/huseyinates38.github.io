# Academic record maintenance

## Scope and authority

The owner requested daily academic-record monitoring at 06:00 Europe/Istanbul
and publication of verified updates to this repository's existing GitHub Pages
site, in English, Turkish and German. This authorizes routine content updates,
source commits and publication through the existing validated workflow. It does
not authorize messages to collaborators, application submissions or changes to
private source documents. A ChatGPT automation manages the schedule; this file
is execution guidance, not a GitHub scheduled crawler.

Site: https://huseyinates38.github.io/  
Repository: `huseyinates38/huseyinates38.github.io`, branch `main`.

## Identity and sources

- Hüseyin Ateş, Kırşehir Ahi Evran University, Science Education.
- ORCID: https://orcid.org/0000-0003-0031-8994
- Web of Science: https://www.webofscience.com/wos/author/record/AAV-6927-2021
- Scopus: https://www.scopus.com/authid/detail.uri?authorId=57208034648
- Institutional profile: https://unis.ahievran.edu.tr/akademisyen-detay/huseyin.ates
- Publisher pages and their Crossref DOI deposits establish publication metadata.
- COST and TÜBİTAK official pages establish programme/action descriptions.
- Owner-authorized current Google Drive research records establish personal
  application progress and proposed collaborations; read only what is relevant.

**Do not use Google Scholar for searching, metadata, metrics or validation.**
Existing profile navigation is not a monitoring source. Match names using the
identifiers, affiliation and actual author records. Do not add namesakes' work.

Keep acceptance, online publication and issue dates distinct. Deduplicate DOI
records case-insensitively. Only update citations, h-index or indexing statements
from the relevant database actually read, with a measurement date. An inaccessible
Scopus or Web of Science profile is an access limit, not evidence of no change.
Do not bypass access controls or imply a blocked source was checked.

## Current baseline — 27 November 2026

The final, authoritative delta registries are:

- `content/academic-updates.json`: new publication and CA25177 membership.
- `content/visiting-2221.json`: four submitted visiting-scientist applications in the 2026/4 call.
- `content/conference-biltek-2027.json`: accepted BİLTEK 16 oral presentation.

These override older values for the same records in historical input templates,
translation catalogs, proposal JSON and CV source arrays. The final pass is
`scripts/apply_academic_updates.py`, after `scripts/add_1002_team.py`. Never publish
the repository-root HTML files; only the validated `_site` output is deployed.

### Publication

DOI `10.1016/j.compedu.2026.105805`, ScienceDirect PII `S0360131526002459`:
sole author Hüseyin Ateş, *Computers & Education*, volume 258, article 105805.
Crossref identifies the March 2027 issue, so the reference year is 2027.
The DOI deposit does not give a published-online date; do not infer it from the
acceptance date. The public scope summary follows the title, without unverified
sample sizes, effect estimates or superiority claims.

Metadata: https://api.crossref.org/works/10.1016/j.compedu.2026.105805

Retain previously added publications on subsequent updates. A new publication
must be appended to the reviewed record set and integrated without overwriting
this record or resetting the selected bibliography to the historical 23 entries.
Keep the original article titles in all languages. Include new years in filters,
and synchronize count labels, BibTeX, RIS, JSON exports and assistant facts.

29 November 2026: the publisher-deposited Crossref record identifies Kırşehir
Ahi Evran University and BAP award EGT.A3.25.001 as the funding source of this
article. The record matches ORCID 0000-0003-0031-8994 and PII S0360131526002459.
The issue date remains March 2027; there is still no separate online-publication
date. The `publication.funding` registry links the existing completed project
`project-vr-circulatory-system.html` to the article. Display this as reported
funding, not a new award or new evidence of project outcomes. The funding review
date is independent of the unchanged COST and 2221 review dates.

### COST

https://www.cost.eu/actions/CA25177/ — ENDUeAI, European Network for Developing
and Evaluating the Use of GenAI in Education. Action period 5 October 2026 to
4 October 2030. The owner's CV and supplied announcement establish membership
since November 2026 in WG1 (GenAI Evaluation and Metrics) and WG6 (Pedagogy and
Critical GenAI Literacy). This is working-group membership. Do not infer a
Management Committee appointment or repeat a transient network-wide member count.

Keep ENDUeAI under `facts.projects.endueai`. The separate SciEpi-Feedback proposal
remains under `facts.projects.cost`. Generic COST assistant answers identify both
activities; explicit SciEpi or CA25177 questions select the appropriate record.

### TÜBİTAK 2221

The owner explicitly confirmed on 27 November 2026 that all four applications
were submitted in the 2026/4 call: Juan Fernando Garzón Álvarez, Mohammadreza
Farrokhnia, Omid Noroozi and Seyyed Kazem Banihashem. The four owner-supplied
application forms establish the person/title/period mapping. This supersedes the
25 November preparation baseline. Use submitted / decision pending in EN/TR/DE,
proposal filters, profiles, search, assistant data and the public CVs.

The forms' 27 November footer dates are document-generation dates, not a verified
submission timestamp. Use 27 November as the record-review date. Funding approval
and completed visits are not established. Activity periods remain proposed and
funding-dependent: Garzón 31 May–4 July 2027, Farrokhnia 23 April–2 May 2027,
Noroozi 23 April–9 May 2027, and Banihashem 15–25 March 2027. Banihashem's
22–25 March activities are led by the host; label the full interval as an activity
period rather than his confirmed physical visit. The current forms resolve the
previous ambiguous March schedule. Raw PDFs and submission identifiers remain
private and are not website assets.

Moritz Krell and Elena Novak are not active members of these four 2027 visit
plans. Preserve their unrelated research profiles and collaborations.

### BİLTEK 16 conference contribution

The owner-supplied acceptance/invitation letter confirms that the abstract
"What can students do when AI support is removed? A comparison of three
experiments in mathematics and science education" was accepted for oral
presentation at the BİLTEK 16th International Congress on Scientific Research
and Current Developments, 23–28 January 2027, Sharm El-Sheikh, Egypt.
The letter is addressed to Hüseyin Ateş. Do not infer a complete author list,
paper number, proceedings publication, travel funding or completed presentation.
Passing the event date alone does not establish attendance or delivery.

Preserve `conference-biltek-2027.html` in EN/TR/DE and
`facts.conferences['biltek-2027']`. Keep accepted contributions separate from
journal articles and their DOI exports. The original signed acceptance letter
remains outside the public repository. Existing ICCAI 2027 records and their
separate 2224-A application remain unchanged.

## Update and verify

1. Read the current remote HEAD before editing. Compare the latest evidence with
   the registries and prior successful run. If there is no meaningful change,
   do not commit, republish, advance review dates or send a routine notification.
2. Edit public summaries and statuses only when the evidence supports them. Keep
   application preparation, submission, support decisions and completed visits
   distinct. Do not publish Drive links, raw source documents, private emails,
   signatures, identity data, submission-system IDs, budgets or candidate notes.
3. Use the exact build order in `.github/workflows/pages.yml`. Historical checks
   validate their earlier stage. The final `tests/academic_updates.py --browser`
   gate validates the final multilingual content, exports and assistant behavior.
4. For any newly affected field, update all related public surfaces: main page,
   listing/home highlights, people/proposal relationships, metadata, selected
   citation exports, public CV if affected, search, assistant facts, narrative
   corpus and the EN/TR server context. Keep the inactive cloud service inactive.
5. Run applicable checks, then create a source commit. Use the observed parent
   HEAD and a conditional fast-forward ref update; preserve concurrent edits.
   GitHub's connector supports create_tree, create_commit and update_ref with
   expected_sha. Never force unrelated changes or publish generated input templates.
6. Confirm workflow success and the live-release verification result. Report the
   actual commit and deployment outcome; a saved source change is not yet a live
   release. If blocked, retain safe completed work and state the specific limit.

Preserve the four-member 1002 roster and the removal of the redundant funding
decision section. Preserve Tuğçe Ünsal's established discovery exclusion and
Naomi Winstone's 2219 proposed-host relationship, without adding a manuscript
collaboration. Do not alter unrelated research status dates merely because a
daily check ran.

Public results should be concise and source-linked. Identify unresolved factual
conflicts, access failures and failed publication checks without converting them
into positive or negative academic outcomes.

## Owner-confirmed removal — 1 December 2026

The Türkiye–UAE AÜB STEM proposal will not proceed. Remove it from every public language edition, proposal list, team, profiles, CV, search, sitemap and assistant context. `scripts/public_retirements.py` is the authoritative final pass; historical input templates must not restore this record. Preserve Konca’s published coauthorship and Yeşim’s 3501 membership. Remove project-only profiles from the public directory; retain unrelated publications. Do not infer an official rejection or withdrawal letter. Do not reintroduce this project from older Drive documents or CVs without explicit new owner authorization.

## Journal metrics — 1 December 2026

`content/publication-metrics.json` records the exact DOI-keyed journal classifications and impact-factor values supplied by the owner for 24 selected articles (22 Q1, 2 Q4; 24 SSCI, following the owner's subsequent explicit index correction). This is a supplied metrics record, not a new independent Clarivate verification. JCR reference year and subject category are unspecified; do not assign one common year or imply that these are publication-year quartiles or article-level metrics. Keep the 1.763/Q4 Ecology of Food and Nutrition and 1.232/Q4 Journal of Baltic Science Education values distinct. Both are labelled SSCI under the owner's corrected public catalogue; the original SCIE classification and subsequent correction are documented in the registry provenance, not independently verified. `scripts/publication_metrics.py` applies the record in EN/TR/DE, JSON exports, assistant data and the existing short CV selection. Future DOI records without verified or explicitly supplied metrics receive no guessed values. A verified update must identify the JCR edition/year, category and source, retain the original supplied precision where appropriate, and must not use Google Scholar or Scimago quartiles as JCR substitutes.

The owner corrected the career-wide **published SSCI article count to 24** on 1 December 2026, and then explicitly corrected the selected-list summary to **24 SSCI · 22 Q1 · 2 Q4**, requesting removal of SCIE. Preserve the same 24 DOI records, their supplied impact factors and Q classifications. Both the count and the corrected index label for Ecology of Food and Nutrition are owner-reported, not independently verified against Web of Science. If reliable database evidence conflicts with the supplied classification, report the discrepancy rather than silently overriding it. Keep career and catalogue scopes separate even when the values coincide.


## Ongoing research collaboration — 5 December 2026

Owner-authorized record: Caiyan Liu (Beijing Normal University, China),
ongoing manuscript development since November 2026 on science teachers’
evaluation of AI-generated lessons and independent pedagogical judgement.
Conceptual framing, literature review and joint discussion development are the
public research contribution. The affiliation is supported by the publisher’s
separate author record https://doi.org/10.1186/s41239-026-00645-2; this is not a
joint publication with Hüseyin Ateş. Do not infer an academic rank, degree,
accepted manuscript, funded project or institutional partnership.

The localized public registry is `content/collaboration-caiyan-liu.json`;
`scripts/collaboration_caiyan_liu.py` applies it after historical build stages
and before final search and assistant rebuilding. The separate network-poster
snapshot counts remain unchanged. Include the ongoing collaboration in the
public CV development section, not the publication catalogue. Preserve this
record unless updated evidence warrants a status change. No private messages,
contact details, unpublished results or attachments are published.
