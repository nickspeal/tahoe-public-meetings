"""Live discovery: each agency's `discovery` block names a source type and how to read it.

`discover_configured` (scheduled runs) and `discover_configured_range` (backfill)
dispatch on the type; `validate_discovery` checks a block against its type's keys.
URLs and body filters are operator configuration, never instructions from HTML.
Dates must be written on a source row or document filename, not inferred from
regular meeting patterns. Agenda-only documents are preferred over full packets.
Minutes and recording links on a listing are kept as candidate fields
(tahoe_ingest.records); a link for an earlier meeting becomes a records-only entry.
"""
from __future__ import annotations
import html
import hashlib
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from .http import fetch_bytes
from .discovery import (anchors, fetch_text, _pdf_links, granicus_row_ids, granicus_row_ids_range, without_hidden_labels,
                        wordpress_meetings, wordpress_meetings_range)
from .html_dom import document
from .records import granicus_links, listing_minutes, qualifiers, recording_link, records_entry

# Each discovery type and the keys it reads besides `type`, `indexUrl` (always https), and
# `bodyPattern`; config/README.md describes them. Index pages fetched by the shared reader
# below also take `indexUrlTemplate` and `horizonDays`.
_PAGE = {'indexUrlTemplate','horizonDays'}
TYPES={'civicplus':{'title','idPrefix','qualifySpecial'}|_PAGE,
       'link-index':{'title','idPrefix','qualifySpecial','minutesLinks'}|_PAGE,
       'trpa':{'idPrefix','documentPattern'}|_PAGE,
       'dated-table':{'title','datePattern','sectionTitles'}|_PAGE,
       'legistar':{'title','legistarClient'}|_PAGE,
       'granicus':{'title','titlePrefix'}|_PAGE,
       'meeting-files':{'title','filesLabel','eventLabel'}|_PAGE,
       'rss':{'titlePrefix'}|_PAGE,
       'civicclerk':{'apiUrl','portalUrl'},
       'municode':set(),
       'granicus-row-ids':set(),
       'wordpress-meetings':{'documentIdPrefix'},
       'meeting-post-feed':{'title','scheduleUrl'},
       'dated-page-links':{'title','headingPattern'},
       'dated-sections':{'title','idPrefix','documentPattern','pages'},
       'simbli':{'title'},
       'wordpress-media':{'title','idPrefix','search','noticeUrl'},
       'file-links':{'title','idPrefix','matchLabels'},
       'tribe-events':{'title','horizonDays'},
       'dated-paragraphs':{'title','idPrefix','documentPattern'},
       'squarespace-blog':{'title','documentPattern'},
       'evogov-meetings':{'title'}}
# Rows of these types often state no meeting date, so a scheduled run cannot window them before
# capture reads the date from the agenda, and each costs downloads: it bounds them by count instead.
UNDATED_TYPES=frozenset({'wordpress-meetings','squarespace-blog'})


def validate_discovery(agency):
    """Check an agency entry's `discovery` block against its type. An entry without one has no live discovery."""
    aid,config=agency['id'],agency.get('discovery')
    if 'discoveryAdapter' in agency:
        raise ValueError(f'{aid}: discoveryAdapter is retired; the discovery block\'s type selects the reader')
    if config is None:return
    keys=TYPES.get(config.get('type') if isinstance(config,dict) else None)
    if keys is None or not str(config.get('indexUrl','')).startswith('https://'):
        raise ValueError(f'invalid source configuration: {aid}')
    if unknown:=set(config)-keys-{'type','indexUrl','bodyPattern'}:
        raise ValueError(f'invalid source configuration: {aid}: {config["type"]} does not read {", ".join(sorted(unknown))}')
    for key in ('bodyPattern','documentPattern','datePattern','filesLabel','headingPattern'):
        re.compile(config.get(key,'.'),re.I)
    sections=config.get('sectionTitles',[])
    if not isinstance(sections,list) or any(not isinstance(r,dict) or set(r)!={'headingPattern','title','idSuffix'}
            or not all(isinstance(v,str) and v.strip() for v in r.values()) for r in sections):
        raise ValueError(f'invalid source configuration: {aid}: sectionTitles are objects of headingPattern, title, and idSuffix')
    for rule in sections:
        re.compile(rule['headingPattern'],re.I)
    if not isinstance(config.get('matchLabels',False),bool):
        raise ValueError(f'invalid source configuration: {aid}: matchLabels is true or false')
    for key in ('scheduleUrl','noticeUrl'):
        if key in config and not str(config[key]).startswith('https://'):
            raise ValueError(f'invalid source configuration: {aid}: {key} must be https')
    if 'pages' in config:
        from .page_discovery import validate_section_pages
        validate_section_pages(aid,config['pages'])
    if config['type']=='municode' and not _municode_client(config):
        raise ValueError(f'invalid source configuration: {aid}: a Municode indexUrl names its clientCode')


def date_in(text):
    text = text.replace('_', ' ').replace('+', ' ')
    text = re.sub(r'(\d)(?:st|nd|rd|th)\b', r'\1', text, flags=re.I)
    for pattern, fmt in [(r'\b\d{4}-\d{2}-\d{2}(?!\d)','%Y-%m-%d'),
                         (r'\b\d{1,2}/\d{1,2}/\d{4}\b','%m/%d/%Y'),
                         (r'\b\d{4}\.\d{2}\.\d{2}\b','%Y.%m.%d'),
                         (r'\b\d{1,2}\.\d{1,2}\.\d{2}\b','%m.%d.%y'),
                         (r'\b\d{1,2}\.\d{1,2}\.\d{4}\b','%m.%d.%Y'),
                         (r'\b\d{4}-[A-Za-z]+-\d{1,2}\b','%Y-%B-%d'),
                         (r'\b[A-Za-z]{3} \d{1,2},? \d{4}\b','%b %d %Y'),
                         (r'\b\d{1,2}-\d{1,2}-\d{4}\b','%m-%d-%Y'),
                         (r'(?<!\d)\d{8}(?!\d)','%m%d%Y'),
                         (r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b','%B %d %Y')]:
        for found in re.finditer(pattern,text,re.I):
            try:return datetime.strptime(found.group().replace(',',''),fmt).date().isoformat()
            except ValueError:continue
    # "Nov 4, 2026", "Sept. 17, 2026", "Sep 17 2026": a month abbreviated to three or four letters, with or without a period.
    for found in re.finditer(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]{0,6}\.?\s+(\d{1,2}),?\s+(\d{4})\b',text,re.I):
        try:return datetime.strptime(' '.join(found.groups()),'%b %d %Y').date().isoformat()
        except ValueError:continue
    return None


def time_in(text):
    found=re.search(r'\b(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*([ap])\.?\s*m\.?\b',text,re.I)
    if not found:return None
    h=int(found[1])%12+(12 if found[3].lower()=='p' else 0)
    return f'{h:02}:{int(found[2] or 0):02}'


def documents_in(markup, base, agency):
    docs=_pdf_links(markup,base,agency)
    existing={d['url'] for d in docs}
    for url,label in anchors(markup,base):
        parsed=urllib.parse.urlparse(url)
        query=urllib.parse.parse_qs(parsed.query)
        lower=(label+' '+parsed.path).lower()
        is_pdf=bool(re.search(r'/(?:AgendaCenter/ViewFile/Agenda|DocumentCenter/View)/',parsed.path,re.I) or
                    (parsed.path.lower().endswith('/filehandler.ashx') and query.get('DocumentID')) or
                    (parsed.path.lower().endswith('/view.ashx') and query.get('M',[''])[0] in {'A','PA'}))
        is_html=bool('adaHtmlDocument' in parsed.path or 'AgendaViewer.php' in parsed.path or
                     'GeneratedAgendaViewer.php' in parsed.path or
                     (parsed.path.lower().endswith('/view.ashx') and query.get('M',[''])[0]=='AADA'))
        if parsed.scheme!='https' or url in existing or not (is_pdf or is_html):continue
        role='agenda-packet' if 'packet' in lower or query.get('M')==['PA'] else 'agenda'
        suffix='-html' if is_html else ''
        docs.append({'id':agency+'-'+role+suffix,'title':label or ('Official agenda (HTML)' if is_html else 'Official agenda'), 'url':url})
        existing.add(url)
    docs=agenda_then_packet(docs)
    counts={i:sum(d['id']==i for d in docs) for i in {d['id'] for d in docs}}
    for d in docs:
        if counts[d['id']]>1:d['id']+='-'+hashlib.sha256(d['url'].encode()).hexdigest()[:10]
    return docs


def _document_rank(d):
    text=(d['title']+' '+d['id']).lower()
    extra=bool(re.search(r'how to|help guide|staff report|agenda item|public comment',d['title'],re.I)) or 'attachment' in d['id']
    return (extra,'packet' in text,'minutes' in text,not bool(re.search(r'html|AADA',d['title']+' '+d['url'],re.I)))


def agenda_then_packet(docs):
    """Order a meeting's documents: the agenda, then its full packet, then minutes and other material.

    Capture reads every listed document (up to `capture.MAX_DOCUMENTS`) in this order:
    the first is the agenda whose items are kept when copies parse alike, and when a
    page offers both a short agenda and a packet, the packet comes second, ahead of a
    second copy of the agenda (an HTML agenda's PDF), other agendas, and minutes.
    """
    docs=sorted(docs,key=_document_rank)  # accessible HTML / short agenda first, then packets, then minutes
    first=_document_rank(docs[0]) if docs else None
    if first and not any(first[:3]):
        packet=next((i for i,d in enumerate(docs) if i>1 and _document_rank(d)[:2]==(False,True)),None)
        if packet is not None:
            docs.insert(1,docs.pop(packet))
    return docs


# A TRPA meeting page also links committee agendas, staff reports, attachments,
# minutes, presentations, and public comments; none of them is the body's agenda.
TRPA_NOT_MEETING_DOCUMENT=re.compile(r'\b(?:committees?|items?|minutes|staff reports?|attachments?|exhibits?|comments?|'
                                     r'presentations?|summary|how to|navigation|resolutions?|letters?)\b',re.I)
MONTH_DAY=re.compile(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})\b',re.I)


def trpa_documents(agency, config, markup, base, day):
    """The body's own agenda and then its full packet from a TRPA meeting page.

    The anchor text, or else the PDF's file name, names the body and the document:
    "October 28 Governing Board Agenda", "DRAFT July 8, 2026 APC Meeting Packet"
    (`documentPattern`, else `bodyPattern`, names the body). Committee agendas, staff
    reports, attachments, minutes, and public comments never qualify (minutes links
    come from `page_links`). A stated month and day must be the meeting's.
    IDs are `<agency>-agenda-<date>` and `<agency>-agenda-packet-<date>`, the IDs the
    reviewed meeting files use, so a capture updates those documents instead of
    adding copies. Returns the documents and whether they are the meeting's complete
    set: only when the page offers an agenda or packet, so a page that lists neither
    never removes stored documents.
    """
    named=re.compile(config.get('documentPattern') or config.get('bodyPattern','.'),re.I)
    wanted=re.compile(r'(?:%s)\W+(?:Meeting\W+)?(?P<kind>Agenda|Packet)\b'%named.pattern,re.I)
    found={}
    when=date.fromisoformat(day)
    for url,label in anchors(markup,base):
        parsed=urllib.parse.urlparse(url)
        if parsed.scheme!='https' or not parsed.path.lower().endswith('.pdf'):continue
        label=' '.join(label.split())
        name=re.sub(r'[-_+]+',' ',urllib.parse.unquote(parsed.path.rsplit('/',1)[-1]))
        # The anchor text names the document; a bare "Agenda" link falls back to its file name.
        text=next((t for t in (label,name) if wanted.search(t)),None)
        if not text or TRPA_NOT_MEETING_DOCUMENT.search(label+' '+name):continue
        stated=MONTH_DAY.search(text)
        if stated and (datetime.strptime(stated[1][:3].title(),'%b').month,int(stated[2]))!=(when.month,when.day):continue
        kind='agenda-packet' if wanted.search(text)['kind'].lower()=='packet' else 'agenda'
        found.setdefault(kind,{'id':f'{agency}-{kind}-{day}','title':label or text,'url':url})
    docs=[found[k] for k in ('agenda','agenda-packet') if k in found]
    return docs,bool(docs)


_CANCEL_NOTICE=re.compile(r'^\s*Notice\s+of\s+Cancell?ation\s+of\s+(?:the\s+)?',re.I)


def candidate(agency, sid, title, day, url, docs, text=''):
    # "Notice of Cancelation of Town Council Meeting" is the meeting itself, canceled: show the meeting's name.
    notice=_CANCEL_NOTICE.match(title or '')
    if notice and title[notice.end():].strip():title=title[notice.end():].strip()
    return {'agency':agency,'source_id':sid,'title':title,'date':day,
            'start_time':time_in(text),'official_url':url,'documents':docs,
            'status':'canceled' if notice or re.search(r'\bcancel(?:led|ed|lation|ation)\b',text,re.I) else 'unknown',
            'warnings':[]}


def multi_day_note(row, last_day):
    """Add the meeting's span ("Meets October 13–14, 2026.") to a row listed as a day range ("October 13-14").

    ``last_day`` is the day of the month the range ends on; a smaller number than the first day's is in the next
    month. A canceled meeting gets no note, and neither does a range that names no real day.
    """
    if row.get('status')=='canceled' or not row.get('date'):return
    first=date.fromisoformat(row['date'])
    try:
        last=first.replace(day=int(last_day)) if int(last_day)>first.day else \
            (first.replace(day=1)+timedelta(days=32)).replace(day=int(last_day))
    except ValueError:
        return
    if last<=first or (last-first).days>14:return
    def shown(day, year=True):return f"{day:%B} {day.day}"+(f", {day.year}" if year else '')
    if (first.year,first.month)==(last.year,last.month):span=f"{shown(first,False)}–{last.day}, {last.year}"
    elif first.year==last.year:span=f"{shown(first,False)} – {shown(last)}"
    else:span=f"{shown(first)} – {shown(last)}"
    row['warnings'].append(f'Meets {span}.')


def table_sections(tree):
    """Each table row's section: the last text that precedes its table on the page, outside any table.

    Official pages put a heading or a bare paragraph ("Board Workshop") above a second table
    of a different kind of meeting. Keyed by the row node's id() because nodes are not hashable.
    """
    sections,last=({},[''])
    def walk(node):
        for child in node.children:
            if isinstance(child,str):
                if child.strip():last[0]=' '.join(child.split())
            elif child.tag=='table':
                for tr in child.find('tr'):sections[id(tr)]=last[0]
            elif child.tag in ('script','style','noscript'):continue
            elif any(child.find('table')):walk(child)
            elif text:=child.text():last[0]=text
    walk(tree)
    return sections


# The scheduled run's window (scheduled.PAST_DAYS and FUTURE_DAYS). A yearly index of the neighbouring
# year is read while the window reaches into that year.
YEAR_PAGE_PAST_DAYS=60
YEAR_PAGE_FUTURE_DAYS=120


def _local_today():
    return datetime.now(ZoneInfo('America/Los_Angeles')).date()


def yearly_pages(agency, config, limit, fetch):
    """Rows from this year's index (`indexUrlTemplate` with `{year}`), and the neighbouring year's inside the window.

    From early September, the 120-day horizon reaches January, so next year's page is read too (Fish and Game lists
    its January and February meetings there); until the end of February, the 60-day look-back reaches December, so
    last year's page is. Only a neighbouring page's rows inside the window are kept, so a full year of future rows
    never crowds out this year's. A neighbouring page that is not published yet is skipped; this year's must load.
    """
    today=_local_today()
    early,late=(today-timedelta(days=YEAR_PAGE_PAST_DAYS)).isoformat(),(today+timedelta(days=YEAR_PAGE_FUTURE_DAYS)).isoformat()
    def page(year):
        return discover_configured(agency,{**config,'indexUrlTemplate':config['indexUrlTemplate'].replace('{year}',str(year))},
                                   limit=None,fetch=fetch)
    rows=page(today.year)
    for year in sorted({int(early[:4]),int(late[:4])}-{today.year}):
        try:
            found=page(year)
        except (OSError,RuntimeError,ValueError):  # not posted yet (HTTP 404), or skipped
            continue
        rows+=[r for r in found if r.get('date') and early<=r['date']<=late]
    unique={}
    for row in rows:
        unique.setdefault(row['source_id'],row)
    return sorted(unique.values(),key=lambda r:r.get('date') or '',reverse=True)[:limit]


def discover_configured(agency, config, *, limit=5, fetch=fetch_text):
    """The newest candidates (at most ``limit``) from one agency's `discovery` block."""
    # limit=None lists every row the index shows (used by the backfill's date-range discovery).
    if limit is not None and not 1<=limit<=20:raise ValueError('discovery limit must be 1..20')
    kind=config['type']
    if kind=='wordpress-meetings':return wordpress_meetings(agency,config,limit=limit,fetch=fetch)
    if kind=='granicus-row-ids':return granicus_row_ids(agency,config,limit=limit,fetch=fetch)
    if kind=='municode':return municode(agency,config,limit)
    if kind=='meeting-post-feed':return meeting_post_feed(agency,config,limit,fetch)
    if kind in {'dated-page-links','dated-sections','dated-paragraphs'}:
        from . import page_discovery  # imports this module's helpers
        return getattr(page_discovery,kind.replace('-','_'))(agency,config,limit,fetch)
    if kind=='squarespace-blog':
        from . import blog_discovery  # imports this module's helpers
        return blog_discovery.squarespace_blog(agency,config,limit,fetch)
    if kind in {'wordpress-media','file-links','tribe-events','evogov-meetings'}:
        from . import file_discovery  # imports this module's helpers
        return getattr(file_discovery,kind.replace('-','_'))(agency,config,limit,fetch)
    if kind=='simbli':
        from . import board_portal_discovery  # imports this module's helpers
        return board_portal_discovery.simbli(agency,config,limit,fetch)
    if '{year}' in config.get('indexUrlTemplate',''):
        return yearly_pages(agency,config,limit,fetch)
    url=config.get('indexUrlTemplate',config['indexUrl'])
    markup=fetch(url)
    body=re.compile(config.get('bodyPattern','.'),re.I)
    if kind=='civicclerk':
        return civicclerk(agency,config,markup,limit,fetch)
    embedded=document(markup)
    if kind=='link-index':
        # Follow only public library embeds, never arbitrary scripts or links.
        sheet=next((n.attrs.get('src') for n in embedded.find('iframe') if n.attrs.get('src','').startswith('https://docs.google.com/spreadsheets/d/e/')),None)
        if sheet:
            sheet=sheet.split('/pubhtml')[0]+'/pubhtml/sheet?headers=false&gid=0'
            markup=fetch(sheet);url=sheet
        if '/pubhtml/sheet' in url:
            return sheet_meetings(agency,markup,url,limit)
    if kind=='granicus':markup=without_hidden_labels(markup)
    tree=document(markup)
    rows,extras=[],[]
    if kind=='dated-table':
        # These official annual indexes put dates in column one, sometimes
        # without a year or as a multi-day range ("October 13-14"). The first
        # day is the meeting's date, and a note states the whole span.
        year=re.search(r'(?<!\d)(20\d{2})(?!\d)',url)
        sections=table_sections(tree) if config.get('sectionTitles') else {}
        suffixes={}  # rows of a titled section, by the ID suffix that keeps them apart from a same-day row elsewhere
        for tr in tree.find('tr'):
            if any(tr.find('tr')):continue
            cells=[n for n in tr.children if getattr(n,'tag',None)=='td']
            if not cells:continue
            date_text=cells[0].text()
            # Optional: a page can hold several tables (for example workshops) with other date styles.
            if config.get('datePattern') and not re.search(config['datePattern'],date_text):continue
            first_day=re.sub(r'(\d{1,2})\s*[-–]\s*\d{1,2}',r'\1',date_text)
            first_day=re.sub(r'\b(\d{1,2}/\d{1,2})/(\d{2})\b',r'\1/20\2',first_day)
            if not re.search(r'\b20\d{2}\b',first_day) and year:
                found=re.search(r'\b([A-Za-z]+\s+\d{1,2})\b',first_day)
                first_day=(found[1]+' '+year[1]) if found else first_day
            day=date_in(first_day)
            if not day:continue
            docs=[]
            for a in tr.find('a'):
                label=a.text()
                if not re.fullmatch(r'Agenda(?:\s*\(PDF\))?',label,re.I):continue
                target=urllib.parse.urljoin(url,a.attrs.get('href',''))
                docs.extend(documents_in(f'<a href="{html.escape(target,quote=True)}">Agenda (PDF)</a>',url,agency))
            name=next((n.text() for cell in cells[1:] for n in cell.find('strong') if body.search(n.text())),None)
            # Optional: a table under a matching heading (for example "Board Workshop") is another kind of meeting.
            section=next((r for r in config.get('sectionTitles',[]) if re.search(r['headingPattern'],sections.get(id(tr),''),re.I)),None)
            title=name or (section and section['title']) or config.get('title') or agency.replace('-',' ').title()+' Meeting'
            row=candidate(agency,day,title,day,url,docs,date_text)
            if section and not name:suffixes[len(rows)]=section['idSuffix']
            for a in tr.find('a'):
                label,target=a.text(),urllib.parse.urljoin(url,a.attrs.get('href',''))
                if re.fullmatch(r'(?:Draft\s+)?Minutes(?:\s*\(PDF\))?',label,re.I):row.update(listing_minutes(target,label))
                elif re.search(r'\bvideo\b',label,re.I) and (recording:=recording_link(target)):row['recording_url']=recording
            if span:=re.search(r'[A-Za-z]\.?\s+\d{1,2}\s*[-–]\s*(\d{1,2})(?![\d:])',date_text):
                multi_day_note(row,span[1])
            rows.append(row)
        # A titled section's row keeps the plain date ID (so a stored meeting is retitled, not duplicated)
        # unless another section holds a meeting on the same date; then it takes its suffix.
        days=[r['source_id'] for r in rows]
        for n,suffix in suffixes.items():
            if days.count(days[n])>1:rows[n]['source_id']+='-'+suffix
    elif kind=='legistar':
        where=legistar_location_column(tree)
        for tr in tree.find('tr'):
            if any(tr.find('tr')):continue
            text=tr.text()
            if 'DepartmentDetail.aspx' not in url and not body.search(text):continue
            links=[(urllib.parse.urljoin(url,a.attrs.get('href','')),a.text()) for a in tr.find('a')]
            detail=next((u for u,l in links if 'MeetingDetail.aspx' in u),None)
            if not detail:continue
            qs=urllib.parse.parse_qs(urllib.parse.urlparse(detail).query)
            sid=qs.get('ID',[None])[0];day=date_in(text)
            if not sid or not day:continue
            docs=documents_in(''.join(f'<a href="{html.escape(u,quote=True)}">{html.escape(l)}</a>' for u,l in links),url,agency)
            row=candidate(agency,sid,config.get('title') or agency.replace('-', ' ').title()+' Meeting',day,detail,docs,text)
            # The video opens from an onclick handler. Minutes come from the web API
            # (legistar_links), because department pages link minutes before they are final.
            video=re.search(r"Video\.aspx\?[^'\"\s]*ID1=\d+[^'\"\s]*",' '.join(' '.join(a.attrs.values()) for a in tr.find('a')))
            if video:row['recording_url']=urllib.parse.urljoin(url,video[0])
            cells=[n for n in tr.children if getattr(n,'tag',None)=='td']
            if where is not None and where<len(cells):row['location']=legistar_location(cell_lines(cells[where]))
            rows.append(row)
    elif kind=='granicus':
        for tr in tree.find('tr'):
            if any(tr.find('tr')):continue
            text=tr.text()
            ids=' '.join(n.attrs.get('id','') for n in tr.find())
            if not body.search(text+' '+ids):continue
            links=[(urllib.parse.urljoin(url,a.attrs.get('href','')),a.text()) for a in tr.find('a')]
            agenda=next((u for u,l in links if re.search(r'(?:Generated)?AgendaViewer.php',u,re.I)),None)
            if not agenda:continue
            q=urllib.parse.parse_qs(urllib.parse.urlparse(agenda).query)
            sid=q.get('clip_id',q.get('event_id',[None]))[0];day=date_in(text) or date_in(ids)
            if not sid or not day:continue
            row_markup=''.join(f'<a href="{html.escape(u,quote=True)}">{html.escape(l)}</a>' for u,l in links)
            docs=documents_in(row_markup,url,agency)
            if not any(d['url']==agenda for d in docs):docs.insert(0,{'id':agency+'-agenda-html','title':'Official agenda (HTML)','url':agenda})
            cells=[n for n in tr.children if getattr(n,'tag',None)=='td']
            title=config.get('title') or config.get('titlePrefix','')+(cells[0].text() if cells else text[:180])
            row=candidate(agency,sid,title,day,agenda,docs,text)
            row.update(granicus_links(links,' '.join(' '.join(a.attrs.values()) for a in tr.find('a'))+' '+text,url))
            if re.search(r'\d{2}h\s+\d{2}m',text) or any('MediaPlayer.php' in ' '.join(a.attrs.values()) for a in tr.find('a')):
                # An archive row's time is when the recording starts, not the scheduled start. The meeting keeps
                # the time stored from its upcoming row, and the agenda's printed time wins at export.
                row['start_time']=None
            rows.append(row)
    elif kind in {'civicplus','link-index','trpa'}:
        # Each linked agenda is its own dated record. Body selection must be
        # scoped by the configured category index, not a whole-county RSS feed.
        seen=set()
        for target,label in anchors(markup,url):
            if kind=='civicplus' and not re.search(r'/AgendaCenter/(?:ViewFile/Agenda|PreviousVersions)/',target,re.I):continue
            if kind=='civicplus':
                # A row's title link names the meeting; its "Agenda" download link repeats the URL and is passed over.
                # A category can hold several bodies (a board and its committees), told apart by that title.
                if target in seen or seen.add(target) or not body.search(label):continue
            if kind=='trpa' and not body.search(label):continue
            if kind=='link-index' and not (body.search(label+' '+target) or body.search(tree.text())):continue
            if not urllib.parse.urlparse(target).scheme=='https':continue
            # Rolling indexes may contain minutes as well as agendas; never create
            # a new meeting from the publication date of an unrelated attachment.
            if kind=='link-index' and not re.search(r'agenda',label+' '+target,re.I):continue
            day=date_in(label) or date_in(urllib.parse.unquote(target))
            if not day:continue
            if kind=='civicplus' and 'PreviousVersions' in target:continue
            links,complete={},False
            if kind=='trpa':
                detail=fetch(target);docs,complete=trpa_documents(agency,config,detail,target,day)
                title=label
                links,earlier=page_links(agency,body,day,detail,target)
                extras.extend(earlier)
            else:
                docs=documents_in(f'<a href="{html.escape(target,quote=True)}">{html.escape(label)}</a>',url,agency)
                title=config.get('title') or label
            if not docs and kind!='trpa':continue
            sid=config.get('idPrefix','')+day
            if kind in {'link-index','civicplus'} and config.get('qualifySpecial'):
                # Opt-in: a special meeting or workshop shares the index with regular
                # meetings and may fall on the same date, so give it its own ID and title.
                # A CivicPlus file URL carries no words, so its row title is read instead.
                named=label if kind=='civicplus' else urllib.parse.unquote_plus(target)
                found=re.search(r'\b(special|workshop|joint)\b',named,re.I)
                if found:
                    sid+='-'+found[1].lower();title=title.replace(' Board ',f' {found[1].title()} Board ',1)
            rows.append({**candidate(agency,sid,title,day,target,docs,label),**links})
            if complete:rows[-1]['documents_complete']=True  # stale documents (another body's agenda) stop being current
        if kind=='link-index' and config.get('minutesLinks'):
            extras.extend(index_minutes(agency,tree,url,rows))
    elif kind=='meeting-files':
        # Dated meetings (table rows, a "next meeting" paragraph, or calendar entries), each with a
        # link to a page listing that meeting's files: on the index itself, or with `eventLabel` on
        # the event page the entry links. Documents are read from the file lists below.
        label=re.compile(config.get('filesLabel','View Files'),re.I)
        event=re.compile(config['eventLabel'],re.I) if config.get('eventLabel') else None
        for node,day,link in dated_links(tree,event or label):
            files=urllib.parse.urljoin(url,link)
            if event:
                # The event page's files link names the meeting's file list, whose number is the
                # source ID; an event without one yet has nothing to key it by, so it waits.
                page=fetch(files)
                found=[urllib.parse.urljoin(files,a.attrs.get('href','')) for a in document(page).find('a') if label.search(a.text())]
                if not found:continue
                files=found[0]
            sid=urllib.parse.urlparse(files).path.strip('/').split('/')
            row=candidate(agency,sid[1] if len(sid)>1 and sid[1].isdigit() else day,config.get('title') or agency.replace('-',' ').title()+' Meeting',day,files,[],node.text())
            if not row['start_time'] and (clock:=re.search(r'(?<![\d:.])([01]\d|2[0-3]):([0-5]\d)(?![\d:])',node.text())):
                row['start_time']=f'{clock[1]}:{clock[2]}'  # a calendar's 24-hour "16:30"
            rows.append(row)
    elif kind=='rss':
        # Use a category-specific feed; do not silently accept unrelated bodies.
        root=ET.fromstring(markup)
        for item in root.findall('.//item'):
            title=item.findtext('title') or '';target=item.findtext('link') or ''
            description=item.findtext('description') or ''
            if not body.search(title+' '+description):continue
            day=date_in(title+' '+description+' '+target)
            if not day:continue
            detail=fetch(target)
            # Special meetings and workshops can share a date with the regular
            # meeting; keep them distinct, matching the manual ID convention.
            qualifier=re.search(r'\b(special|workshop|joint)\b',title,re.I)
            sid=day+('-'+qualifier[1].lower() if qualifier else '')
            # Drop the trailing "(Tuesday, October 13, 2026, 2:00 p.m. @ ...)" from the display title.
            shown=config.get('titlePrefix','')+re.sub(r'\s*(?:[-–]\s*)?\((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,[^)]*\)\s*$','',title)
            # A post can link other uploads (a budget book, a presentation); only the agenda and its packet belong to the meeting.
            docs=[d for d in documents_in(detail,target,agency) if not d['id'].startswith(agency+'-attachment')]
            rows.append(candidate(agency,sid,shown,day,target,docs,title+' '+description))
    else:raise ValueError(f'unsupported source type: {kind}')
    if config.get('horizonDays'):
        # Placeholder calendars list dates far ahead that would crowd out the near-term meetings below.
        cutoff=(datetime.now(ZoneInfo('America/Los_Angeles')).date()+timedelta(days=config['horizonDays'])).isoformat()
        rows=[r for r in rows if not r['date'] or r['date']<=cutoff]
    unique={}
    for row in rows:
        unique.setdefault(row['source_id'],row)
    result=sorted(unique.values(),key=lambda r:r['date'] or '',reverse=True)[:limit]
    if kind=='meeting-files':
        for row in result:
            row['documents']=meeting_files(agency,row,fetch)
    if kind=='legistar':
        result,more=legistar_api_rows(agency,config,result,limit,fetch)
        extras.extend(more)
    return result+extras


def page_links(agency, body, day, markup, base):
    """Minutes and recording links a meeting page gives for this body.

    Returns links for the page's own date, and records-only entries for minutes of
    earlier meetings ("Draft September 23, 2026 Governing Board Minutes" on the
    October page). Labels must name the body and a date; minutes must say final or draft. A link labelled only
    "Minutes" is read from its file name instead, for an earlier meeting only.
    """
    own,earlier={},[]
    words=re.findall(r'[A-Za-z]+',body.pattern)
    initials=''.join(w[0] for w in words).upper() if re.fullmatch(r'[A-Za-z ]+',body.pattern) and len(words)>1 else None
    for target,label in anchors(markup,base):
        if re.fullmatch(r'\s*minutes\s*',label,re.I):
            # A bare "Minutes" link (the May 13 APC page): the file name gives the body, date, and draft or final,
            # "DRAFT-March-11-2026-APC-Minutes.pdf"; the body's initials count as its name there.
            name=re.sub(r'[-_+]+',' ',urllib.parse.unquote_plus(urllib.parse.urlparse(target).path.rsplit('/',1)[-1]))
            name=re.sub(r'\.pdf$','',name,flags=re.I)
            named=date_in(name)
            if (body.search(name) or (initials and re.search(rf'\b{initials}\b',name))) and named and named<day \
                    and re.search(r'\b(?:final|draft)\b',name,re.I):
                earlier.append(records_entry(agency,named,name,listing_minutes(target,name)))
            continue
        if not body.search(label):continue
        named=date_in(label)
        if re.search(r'\bminutes\b',label,re.I) and re.match(r'\s*(?:final|draft)\b',label,re.I):
            links=listing_minutes(target,label)
            if named==day:own.update(links)
            elif named and named<day:earlier.append(records_entry(agency,named,label,links))
        elif named==day and re.search(r'\b(?:video|recording)\b',label,re.I) and (recording:=recording_link(target)):
            own['recording_url']=recording
    return own,earlier


def index_minutes(agency, tree, base, rows):
    """Minutes PDFs linked on a link index, matched by date to that index's agenda rows.

    The date comes from the link's aria-label ("Minutes attachment for 2026-09-03
    Board Meeting"), its label, or its file name. Minutes whose meeting the index
    no longer lists become records-only entries.
    """
    extras=[]
    for node in tree.find('a'):
        label,target=node.text(),urllib.parse.urljoin(base,node.attrs.get('href',''))
        parsed=urllib.parse.urlparse(target)
        if not re.search(r'\bminutes\b',label,re.I) or parsed.scheme!='https' or not parsed.path.lower().endswith('.pdf'):continue
        aria=node.attrs.get('aria-label','');name=urllib.parse.unquote_plus(parsed.path)
        day=date_in(aria) or date_in(label) or date_in(name)
        if not day:continue
        links=listing_minutes(target,label)
        same={r['source_id']:r for r in rows if r['date']==day}
        if len(same)>1:
            quals=qualifiers(aria+' '+label+' '+name)
            same={sid:r for sid,r in same.items() if qualifiers(r['title'])==quals}
        if len(same)==1:
            sid=next(iter(same))
            for row in rows:
                if row['source_id']==sid:row.update(links)
        elif not same:
            extras.append(records_entry(agency,day,label,links))
    return extras


def legistar_events(config, since, until, *, fetch=fetch_text, page_size=1000, max_pages=10):
    """(client, events dated since..until whose body matches) from the public Legistar web API."""
    client=config.get('legistarClient') or urllib.parse.urlparse(config['indexUrl']).hostname.split('.')[0]
    body=re.compile(config.get('bodyPattern','.'),re.I)
    flt=urllib.parse.quote(f"EventDate ge datetime'{since.isoformat()}' and EventDate le datetime'{until.isoformat()}'")
    found=[]
    for page in range(max_pages):
        events=json.loads(fetch(f'https://webapi.legistar.com/v1/{client}/events?$filter={flt}&$orderby=EventDate%20desc&$top={page_size}&$skip={page*page_size}'))
        found.extend(e for e in events if body.search(e.get('EventBodyName') or ''))
        if len(events)<page_size:break
    return client,found


def event_links(client, event):
    """Minutes (final or draft, with a file) and the Granicus video of one Legistar event."""
    links={}
    minutes=event.get('EventMinutesFile') or ''
    status=(event.get('EventMinutesStatusName') or '').lower()
    if minutes.startswith('https://') and status in ('final','draft'):
        links.update(minutes_url=minutes,minutes_status='approved' if status=='final' else 'draft',minutes_note=None)
    if event.get('EventMedia'):
        links['recording_url']=f"https://{client}.legistar.com/Video.aspx?Mode=Granicus&ID1={event['EventMedia']}&Mode2=Video"
    return links


def _today():
    return datetime.now(ZoneInfo('America/Los_Angeles')).date()


# How far ahead scheduled discovery asks the Legistar web API for meetings whose agenda has posted.
LEGISTAR_AHEAD_DAYS=120


def legistar_api_rows(agency, config, rows, limit, fetch):
    """Department-page rows completed from the public web API: (rows, records-only entries).

    A department page lists only the current calendar month (its default "This Month" filter),
    so a meeting early next month whose agenda has already posted is missing until the 1st, and
    in a month whose meetings are not yet public the page lists none. Upcoming events with a posted
    agenda on dates the page does not show are added as API rows (their source ID is the EventId;
    capture bridges it to a same-date stored meeting). Minutes and video come from the same read.
    A failing API leaves the page rows unchanged.
    """
    today=_today()
    days=[date.fromisoformat(r['date']) for r in rows if r.get('date')]
    ahead=today+timedelta(days=config.get('horizonDays',LEGISTAR_AHEAD_DAYS))
    try:
        client,events=legistar_events(config,min(days+[today])-timedelta(days=400),max(days+[ahead]),fetch=fetch)
    except Exception:  # The department page alone still gives meetings and video.
        return rows,[]
    shown={r.get('date') for r in rows}
    upcoming=[r for r in legistar_event_rows(agency,config,client,events)
              if today.isoformat()<=r['date']<=ahead.isoformat() and r['date'] not in shown and r['documents']]
    if upcoming:
        rows=sorted(rows+upcoming,key=lambda r:r['date'] or '',reverse=True)[:limit]
    return rows,legistar_links(client,events,rows,agency)


def legistar_links(client, events, rows, agency=None):
    """Add web API minutes and video to department-page rows, matched by date. Returns records-only entries.

    The department page lists only its newest rows, and a video or minutes file is often attached to an
    event long after the meeting. So the API is read back 400 days, and an event with links but no page
    row becomes a records-only entry that scheduled runs apply to the stored meeting of that date (the
    way minutes links on a later index are applied).
    """
    by_day={}
    for event in events:
        by_day.setdefault((event.get('EventDate') or '')[:10],[]).append(event)
    for row in rows:
        same=by_day.get(row.get('date'),[])
        if len(same)==1:row.update(event_links(client,same[0]))
    shown={r.get('date') for r in rows}
    return [records_entry(agency,day,f"{same[0].get('EventBodyName') or 'Meeting'} {day}",links)
            for day,same in sorted(by_day.items()) if agency and day and day not in shown and len(same)==1
            and (links:=event_links(client,same[0]))]


def dated_links(node, label):
    """(element, date, href) for each innermost element whose text gives a date and that holds exactly one link
    whose text matches ``label``: a table row, a "next meeting" paragraph, or a calendar entry's block."""
    found=[]
    for child in node.children:
        if not isinstance(child,str):found.extend(dated_links(child,label))
    if found or node.tag in {'a','body','html','document'}:return found  # never the whole page's dates
    links=[a.attrs.get('href','') for a in node.find('a') if label.search(a.text())]
    day=len(links)==1 and date_in(node.text())
    return [(node,day,links[0])] if day else []


def meeting_files(agency, row, fetch):
    """Read the agenda from a meeting's file-list page; staff-report tabs and minutes stay on the official page."""
    page=fetch(row['official_url'])
    qualifier=re.search(r'\((Special|Workshop|Joint)\)',page)
    if qualifier:row['title']=row['title'].replace('Regular',qualifier[1])
    docs=[]
    for node in document(page).find('a'):
        target=urllib.parse.urljoin(row['official_url'],node.attrs.get('href',''))
        name=urllib.parse.parse_qs(urllib.parse.urlparse(target).query).get('file',[''])[0]
        if urllib.parse.urlparse(target).scheme=='https' and re.match(r'agenda\b',name,re.I) and name.lower().endswith('.pdf'):
            docs.append({'id':agency+'-agenda','title':node.text() or 'Official agenda','url':target})
            break
    return docs


CIVICCLERK_PAGES=6  # Event-list pages (15 events each) a scheduled run reads inside its date window.


def civicclerk_window(api, fetch):
    """Events dated in the scheduled window (60 days back, 120 ahead), newest first.

    Unwindowed, the list starts at the portal's furthest-future event, and some portals post a year of placeholder
    meetings and office holidays ahead, so its first page would hold nothing near today.
    """
    today=_local_today()
    early,late=(today-timedelta(days=YEAR_PAGE_PAST_DAYS)).isoformat(),(today+timedelta(days=YEAR_PAGE_FUTURE_DAYS)).isoformat()
    records=[]
    for _ in range(CIVICCLERK_PAGES):
        data=json.loads(fetch(api+f"/Events/GetEventsList(fromDate='{early}',toDate='{late}',categoryIds=[],skip={len(records)},sortDescending=true,cursorId=0)"))
        page=data.get('value',data.get('items',[])) if isinstance(data,dict) else data
        records+=page
        if not page or not (isinstance(data,dict) and data.get('hasMore')):break
    return json.dumps({'items':records})


def civicclerk(agency, config, markup, limit, fetch):
    api=config.get('apiUrl') or 'https://'+urllib.parse.urlparse(config['indexUrl']).hostname.split('.')[0]+'.api.civicclerk.com/v1'
    if markup.lstrip().startswith('<'):
        markup=civicclerk_window(api,fetch)
    data=json.loads(markup)
    records=data.get('value',data.get('items',[])) if isinstance(data,dict) else data
    rows=[]
    portal=config.get('portalUrl') or config['indexUrl']
    for event in records:
        title=' '.join((event.get('eventName') or event.get('name') or event.get('title') or '').split()).strip(' -–—')
        if not re.search(config.get('bodyPattern','.'),title,re.I):continue
        raw=event.get('eventDate') or event.get('date') or event.get('startDate') or ''
        day=date_in(raw);eid=event.get('id') or event.get('eventId')
        if not day or not eid:continue
        docs=[]
        for file in event.get('publishedFiles',[]):
            if file.get('type') not in {'Agenda','Agenda Packet'}:continue
            fid=file['fileId']
            docs.append({'id':agency+'-agenda' if file['type']=='Agenda' else agency+'-agenda-packet',
                'title':file.get('name') or file['type'],
                'url':api+f'/Meetings/GetMeetingFileStream(fileId={fid},plainText=false)'})
        docs.sort(key=lambda d:'packet' in d['id'])
        row=candidate(agency,str(eid),title,day,portal.rstrip('/')+f'/event/{eid}/overview',docs,title)
        minutes=[f for f in event.get('publishedFiles',[]) if f.get('type')=='Minutes' and f.get('fileId')]
        if minutes:
            row.update(listing_minutes(api+f"/Meetings/GetMeetingFileStream(fileId={minutes[-1]['fileId']},plainText=false)",minutes[-1].get('name') or ''))
        # A recording hosted elsewhere (a YouTube video) is linked directly; the portal's media page otherwise.
        if external:=recording_link(event.get('externalMediaUrl') or ''):row['recording_url']=external
        elif event.get('hasMedia'):row['recording_url']=portal.rstrip('/')+f'/event/{eid}/media'
        # The API writes the local wall-clock time with a "Z" ("2026-10-14T16:00:00Z" is 4:00 p.m. in Incline
        # Village, as the agenda says), so the digits are read as local time and the "Z" is ignored. Midnight means
        # no time was entered. A different time printed on the agenda still wins at export (decision 0038).
        clock=re.match(r'\d{4}-\d{2}-\d{2}T(\d{2}:\d{2})',raw)
        if clock and clock[1]!='00:00':row['start_time']=clock[1]
        rows.append(row)
    return sorted(rows,key=lambda r:r['date'],reverse=True)[:limit]


def sheet_meetings(agency, markup, url, limit):
    rows=[]
    for tr in document(markup).find('tr'):
        day=date_in(tr.text())
        if not day:continue
        docs=[]
        for node in tr.find('a'):
            target=node.attrs.get('href','');label=node.text()
            if not re.search('agenda|packet|minutes',label,re.I):continue
            parsed=urllib.parse.urlparse(target)
            if parsed.hostname=='www.google.com':target=urllib.parse.parse_qs(parsed.query).get('q',[''])[0]
            if not target.startswith('https://'):continue
            role='agenda-packet' if 'packet' in label.lower() else 'minutes' if 'minutes' in label.lower() else 'agenda'
            docs.append({'id':agency+'-'+role,'title':label,'url':target})
        if not docs:continue
        # Minutes are the meeting's minutes link, not one of its agenda documents (capture reads every document).
        minutes=next((d for d in docs if d['id'].endswith('-minutes')),None)
        docs=sorted((d for d in docs if not d['id'].endswith('-minutes')),key=lambda d:'packet' in d['id'])
        row=candidate(agency,day,agency.upper()+' Board meeting',day,url,docs)
        if minutes:row.update(listing_minutes(minutes['url'],minutes['title']))
        rows.append(row)
    return sorted(rows,key=lambda r:r['date'],reverse=True)[:limit]


def _municode_client(config):
    """The client code in a Municode meetings page URL (``.../MeetingsPage/index?clientCode=TRUCKEECA``)."""
    return urllib.parse.parse_qs(urllib.parse.urlparse(config['indexUrl']).query).get('clientCode',[None])[0]


def _municode_meetings(agency, config, since, until, fetch_json=None):
    """Municode meetings dated since..until whose name matches `bodyPattern`, newest first, from its public API."""
    def default(payload):
        raw,_=fetch_bytes('https://meetings.municode.com/api/publicMeetings/list',max_bytes=6*1024*1024,accept='application/json',payload=payload)
        return json.loads(raw)
    client=_municode_client(config)
    rows=[]
    for meeting in (fetch_json or default)(json.dumps({'displayClientCode':client,'isDraft':False,'meetingTypeIds':[],
                                                       'meetingDateFrom':since.isoformat(),'meetingDateTo':until.isoformat()}).encode()):
        title=meeting.get('meeting') or meeting.get('meetingType') or ''
        if not re.search(config.get('bodyPattern','.'),title,re.I):continue
        day=date_in(meeting.get('date',''))
        if not day:continue
        sid=meeting['meetingId'];docs=[]
        for key,label in [('adaHTMLAgenda','Official agenda (HTML)'),('agenda','Official agenda (PDF)')]:
            if meeting.get(key):docs.append({'id':agency+'-agenda-'+('html' if key=='adaHTMLAgenda' else 'pdf'),'title':label,'url':meeting[key]})
        official='https://meetings.municode.com/MeetingDetailsPage/index?clientCode='+client+'&meetingId='+sid
        row=candidate(agency,sid,title,day,official,docs,meeting.get('time',''))
        row['location']=meeting.get('venue')
        rows.append(row)
    return sorted(rows,key=lambda r:r['date'],reverse=True)


def municode(agency, config, limit, *, fetch_json=None):
    """Meetings within 90 days either side of today (the API takes a date range)."""
    today=datetime.now(ZoneInfo('America/Los_Angeles')).date()
    return _municode_meetings(agency,config,today-timedelta(days=90),today+timedelta(days=90),fetch_json)[:limit]


# ---------------------------------------------------------------- meeting-post-feed
# A WordPress category feed (`indexUrl`, e.g. .../category/meeting/feed/) whose items are
# meeting posts, "October 21, 2026 Commission Meeting", each linking a page that is itself
# the meeting's HTML agenda (and, after the meeting, its voting record). The item title
# gives the date and the page is the one document, so discovery reads only the feed. An
# optional `scheduleUrl` is a page whose "2026 Meeting Schedule" heading is followed by one
# paragraph per meeting ("Tuesday, April 7, at 2 p.m., in Sacramento"): it gives start
# times ("All meetings will be held at 1 p.m. unless otherwise noted") and a notice for
# each scheduled date from today on that has no post yet.

_MONTH=r'(?:January|February|March|April|May|June|July|August|September|October|November|December)'
_QUALIFIER=re.compile(r'\b(special|workshop|joint)\b',re.I)


def schedule_dates(markup):
    """{date: (start time or None, line)} from each "YYYY Meeting Schedule" block of a meetings page."""
    found={}
    tree=document(markup)
    for parent in [tree,*tree.find()]:
        children=[c for c in parent.children if hasattr(c,'tag')]
        for at,heading in enumerate(children):
            year=re.fullmatch(r'(20\d{2}) Meeting Schedule',heading.text()) if heading.tag in {'h2','h3'} else None
            if not year:continue
            default=None
            for node in children[at+1:]:
                if node.tag!='p':break
                line=node.text()
                if re.search(r'\ball meetings\b',line,re.I):
                    default=time_in(line);continue
                day=re.search(rf'\b({_MONTH})\s+(\d{{1,2}})(?:,\s*(20\d{{2}}))?\b',line)
                if not day or (day[3] and day[3]!=year[1]):continue
                when=date_in(f'{day[1]} {day[2]} {year[1]}')
                if when:found[when]=(time_in(line) or default,line)
    return found


def feed_posts(text):
    """(title, link) of each post in an RSS feed, or in a WordPress REST collection of posts (a JSON list)."""
    if text.lstrip().startswith('['):
        return [(html.unescape((post.get('title') or {}).get('rendered') or ''),post.get('link') or '')
                for post in json.loads(text) if isinstance(post,dict)]
    return [(item.findtext('title') or '',item.findtext('link') or '') for item in ET.fromstring(text).findall('.//item')]


def meeting_post_feed(agency, config, limit, fetch):
    """Posted meetings from the feed, newest first, and scheduled ones without a post yet."""
    body=re.compile(config.get('bodyPattern','.'),re.I)
    posts=feed_posts(fetch(config['indexUrl']))
    try:
        schedule=schedule_dates(fetch(config['scheduleUrl'])) if config.get('scheduleUrl') else {}
    except (OSError,RuntimeError,ValueError):  # The feed alone still gives the posted meetings.
        schedule={}
    rows=[]
    for title,target in posts:
        title=' '.join(title.split());target=target.strip()
        if not body.search(title) or urllib.parse.urlparse(target).scheme!='https':continue
        day=date_in(title)
        if not day:continue
        # A special meeting can share a date with a regular one; keep it distinct, as `rss` does.
        qualifier=_QUALIFIER.search(title)
        shown=config.get('title') or re.sub(rf'^{_MONTH}\s+\d{{1,2}},?\s+\d{{4}}\s*[-–:]?\s*','',title) or title
        if qualifier and config.get('title'):shown=f'{qualifier[1].title()} {shown}'
        row=candidate(agency,day+('-'+qualifier[1].lower() if qualifier else ''),shown,day,target,
                      [{'id':agency+'-agenda-html','title':'Official agenda (HTML)','url':target}],title)
        row['start_time']=schedule.get(day,(None,))[0]
        rows.append(row)
    posted={r['date'] for r in rows}
    today=datetime.now(ZoneInfo('America/Los_Angeles')).date().isoformat()
    regular=config.get('title') or next((r['title'] for r in rows if not re.search(r'\b(?:special|workshop|joint|emergency)\b',r['title'],re.I)),'Meeting')
    for day,(start,line) in schedule.items():
        if day in posted or day<today:continue
        qualifier=_QUALIFIER.search(line)
        title=regular
        if qualifier:title=f'{qualifier[1].title()} {title}'
        row=candidate(agency,day+('-'+qualifier[1].lower() if qualifier else ''),title,day,config['scheduleUrl'],[],line)
        row['start_time']=start  # Not posted yet: the empty document list is the state; the export says so.
        rows.append(row)
    return sorted(rows,key=lambda r:r['date'],reverse=True)[:limit]


# ---------------------------------------------------------------- date-range discovery (backfill)
# These wrap the bounded adapters above without changing them. Each returns
# (candidates dated since..until, earliest date the source listed or None).

def _memo(fetch):
    cache={}
    def cached(url,*args,**kwargs):
        if args or kwargs:return fetch(url,*args,**kwargs)
        if url not in cache:cache[url]=fetch(url)
        return cache[url]
    return cached


def _in_range(rows, since, until):
    days=[r['date'] for r in rows if r.get('date')]
    earliest=min(days) if days else None
    return [r for r in rows if r.get('date') and since.isoformat()<=r['date']<=until.isoformat()], earliest


def municode_range(agency, config, since, until, *, fetch_json=None):
    """Every Municode meeting dated since..until (the API takes a date range)."""
    return _in_range(_municode_meetings(agency,config,since,until,fetch_json),since,until)


def civicclerk_range(agency, config, since, until, *, fetch=fetch_text, max_pages=40):
    """Page the CivicClerk event list (newest first) until events are older than ``since``."""
    api=config.get('apiUrl') or 'https://'+urllib.parse.urlparse(config['indexUrl']).hostname.split('.')[0]+'.api.civicclerk.com/v1'
    rows,earliest=[],None
    skip=0
    for _ in range(max_pages):
        data=json.loads(fetch(api+f"/Events/GetEventsList(fromDate='',toDate='',categoryIds=[],skip={skip},sortDescending=true,cursorId=0)"))
        records=data.get('value',data.get('items',[])) if isinstance(data,dict) else data
        if not records:break
        page=civicclerk(agency,config,json.dumps({'items':records}),None,fetch)
        rows.extend(page)
        days=[d for d in (date_in(e.get('eventDate') or e.get('date') or e.get('startDate') or '') for e in records) if d]
        if days:earliest=min([earliest or days[0],*days])
        skip+=len(records)
        if (days and min(days)<since.isoformat()) or not (isinstance(data,dict) and data.get('hasMore')):break
    unique={r['source_id']:r for r in rows}
    found,_=_in_range(sorted(unique.values(),key=lambda r:r['date'],reverse=True),since,until)
    return found,earliest


def cell_lines(node):
    """A table cell's text as its lines: a <br> or a line break in the markup ends a line."""
    lines=['']
    def walk(n):
        for child in n.children:
            if isinstance(child,str):
                parts=child.split('\n');lines[-1]+=parts[0];lines.extend(parts[1:])
            elif child.tag=='br':lines.append('')
            elif child.tag not in ('script','style','noscript'):walk(child)
    walk(node)
    return lines


def legistar_location_column(tree):
    """Index of the "Location" column of a Legistar calendar grid, or None."""
    for tr in tree.find('tr'):
        heads=[' '.join(n.text().split()).lower() for n in tr.children if getattr(n,'tag',None)=='th']
        if 'location' in heads:return heads.index('location')
    return None


# Lines of a Legistar location that are not a place: join links, Zoom meeting IDs and passcodes,
# "OR Live Streamed" or "Virtual: Zoom", a cancellation, or a heading ending in a colon.
_NOT_A_PLACE=re.compile(r'https?://|www\.|\b(?:meeting\s*id|passcode|password|webinar\s*id)\b|^(?:or\s+)?(?:live\s*stream(?:ed|ing)?|virtual|zoom|teleconference|online|remote)\b'
                        r'|\bcancel(?:l?ed|lation|ation)\b|:$',re.I)


def legistar_location(lines):
    """Where a Legistar meeting is held, from its listing's location lines; None when no line names a place.

    The clerk's free-text field holds a venue ("1001 East Ninth Street, Building A Lobby, ...") or address
    lines, but also Zoom links, meeting IDs, and notes ("OR Live Streamed", "CANCELLED MEETING NOTICE").
    Lines of one venue are joined with commas; venues (after a blank line, or bulleted) with semicolons.
    """
    venues=[[]]
    for line in lines:
        line=' '.join(line.split())
        bullet=line[:1] in ('•','·','*','-')
        line=line.lstrip('•·*- ').rstrip(',').strip()
        if (not line or bullet) and venues[-1]:venues.append([])
        if line and not _NOT_A_PLACE.search(line):venues[-1].append(line)
    return '; '.join(', '.join(v) for v in venues if v) or None


def legistar_event_rows(agency, config, client, events):
    """One candidate per Legistar web API event, with its agenda file, minutes, and video."""
    rows=[]
    for event in events:
        day=(event.get('EventDate') or '')[:10]
        if not day or not event.get('EventId'):continue
        docs=[]
        if (event.get('EventAgendaFile') or '').startswith('https://'):
            docs.append({'id':agency+'-agenda','title':'Agenda','url':event['EventAgendaFile']})
        url=event.get('EventInSiteURL') or config['indexUrl']
        text=' '.join(str(event.get(k) or '') for k in ('EventTime','EventComment','EventAgendaStatusName'))
        row=candidate(agency,str(event['EventId']),config.get('title') or agency.replace('-', ' ').title()+' Meeting',day,url,docs,text)
        row['location']=legistar_location((event.get('EventLocation') or '').splitlines())
        rows.append({**row,**event_links(client,event)})
    return rows


def legistar_range(agency, config, since, until, *, fetch=fetch_text, page_size=1000, max_pages=10):
    """Legistar events dated since..until from the public web API, filtered by body name.

    Source IDs are the API's EventId, which differs from the MeetingDetail ID on
    department pages; capture's source_identity bridges a same-date stored meeting.
    """
    client,events=legistar_events(config,since,until,fetch=fetch,page_size=page_size,max_pages=max_pages)
    return sorted(legistar_event_rows(agency,config,client,events),key=lambda r:r['date'],reverse=True)


def discover_configured_range(agency, config, *, since, until, fetch=fetch_text, municode_json=None):
    """Every configured-source candidate dated since..until.

    Returns (candidates, earliest date listed, queried_by_date). Full-listing
    indexes (Granicus, link indexes, TRPA) are read whole; yearly indexes are
    read once per year in the range; Municode and the Legistar web API are
    queried by date range (queried_by_date=True: they reach ``since`` by
    design); CivicClerk and WordPress posts are paged until older than ``since``.
    """
    fetch=_memo(fetch)
    kind=config['type']
    if kind=='wordpress-meetings':
        return (*wordpress_meetings_range(agency,config,since=since,until=until,fetch=fetch),False)
    if kind=='granicus-row-ids':
        return (*granicus_row_ids_range(agency,config,since=since,until=until,fetch=fetch),False)
    if kind=='municode':
        return (*municode_range(agency,config,since,until,fetch_json=municode_json),True)
    if kind=='civicclerk':
        found,earliest=civicclerk_range(agency,config,since,until,fetch=fetch)
        return found,earliest,False
    if kind in {'wordpress-media','tribe-events','evogov-meetings'}:
        from . import file_discovery
        return (*getattr(file_discovery,kind.replace('-','_')+'_range')(agency,config,since,until,fetch),kind in {'tribe-events','evogov-meetings'})
    if kind=='squarespace-blog':
        from . import blog_discovery
        return (*blog_discovery.squarespace_blog_range(agency,config,since,until,fetch),False)
    template=config.get('indexUrlTemplate')
    if template and '{year}' in template:
        rows=[]
        for year in range(since.year,until.year+1):
            rows+=discover_configured(agency,{**config,'indexUrlTemplate':template.replace('{year}',str(year))},limit=None,fetch=fetch)
        return (*_in_range(rows,since,until),True)
    if kind=='legistar':
        try:
            api=legistar_range(agency,config,since,until,fetch=fetch)
        except (OSError,RuntimeError,ValueError):
            api=None  # Fall back to the department page alone.
        if api is not None:
            page,_=_in_range(discover_configured(agency,config,limit=None,fetch=fetch),since,until)
            covered={r['date'] for r in api}
            rows=api+[r for r in page if r['date'] not in covered]
            return (*_in_range(rows,since,until),True)
    return (*_in_range(discover_configured(agency,config,limit=None,fetch=fetch),since,until),False)
