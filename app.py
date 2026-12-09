from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import httpx, re, html, os, io, json, asyncio
from datetime import timedelta
from datetime import datetime, timezone

app=FastAPI(title='Worldwide AI Job Agent', version='2.0')
BASE=os.path.dirname(__file__)
app.mount('/static',StaticFiles(directory=BASE),name='static')

class SearchRequest(BaseModel):
    keywords: str=''
    countries: str=''
    work_mode: str='any' # remote, hybrid, onsite, any
    employment: str='any' # full-time, part-time, contract, freelance, internship
    date_days: int=30
    ats_boards: str=''
    max_results: int=500

class TailorRequest(BaseModel):
    master_resume: str
    job_description: str
    job_title: str=''
    company: str=''
    candidate_name: str=''
    api_key: str=''
    model: str='gpt-4.1-mini'
    api_base: str='https://api.openai.com/v1'

async def get_json(client,url,params=None):
    try:
        r=await client.get(url,params=params,timeout=18,headers={'User-Agent':'WorldwideAIJobAgent/2.0 (personal job search)','Accept':'application/json'})
        r.raise_for_status(); return r.json()
    except Exception: return None

def clean(s):
    return re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',html.unescape(str(s or '')))).strip()

def normalize(title,company,url,location='',description='',employment='',workplace='',source='',posted='',salary=''):
    if not title or not url: return None
    return {'id':re.sub(r'[^a-z0-9]','',str(url).lower())[-70:],'title':clean(title),'company':clean(company),'url':url,'location':clean(location),'description':clean(description)[:18000],'employment':clean(employment),'workplace':clean(workplace),'source':source,'posted':str(posted or ''),'salary':clean(salary)}

async def remote_feeds(client):
    out=[]; status={}
    async def add(name,url,params=None,parser=None):
        d=await get_json(client,url,params); rows=parser(d) if d is not None and parser else []
        status[name]={'ok':d is not None,'count':len(rows)};out.extend([x for x in rows if x])
    def jobicy(d):
        return [normalize(x.get('jobTitle'),x.get('companyName'),x.get('url'),x.get('jobGeo','Remote'),x.get('jobDescription'),x.get('jobType'),'remote','Jobicy',x.get('pubDate'),x.get('annualSalary')) for x in (d or {}).get('jobs',[])]
    def remoteok(d):
        return [normalize(x.get('position'),x.get('company'),x.get('url') or ('https://remoteok.com/remote-jobs/'+str(x.get('id'))),x.get('location','Remote'),x.get('description'),x.get('type'),'remote','Remote OK',x.get('date'),x.get('salary')) for x in (d or []) if isinstance(x,dict) and x.get('position')]
    def arbeit(d):
        return [normalize(x.get('title'),x.get('company_name'),x.get('url'),x.get('location','Remote'),x.get('description'),x.get('job_types'),'remote','Arbeitnow',x.get('created_at'),x.get('salary')) for x in (d or {}).get('data',[]) if x.get('remote')]
    def remotive(d):
        return [normalize(x.get('title'),x.get('company_name'),x.get('url'),x.get('candidate_required_location','Remote'),x.get('description'),x.get('job_type'),'remote','Remotive',x.get('publication_date'),x.get('salary')) for x in (d or {}).get('jobs',[])]
    def himalayas(d):
        rows=d.get('jobs',[]) if isinstance(d,dict) else d if isinstance(d,list) else []
        return [normalize(x.get('title'),x.get('companyName') or x.get('company'),x.get('applicationLink') or x.get('url'),x.get('location','Worldwide'),x.get('description'),x.get('employmentType'),'remote','Himalayas',x.get('pubDate') or x.get('publishedAt'),x.get('salary')) for x in rows]
    def working(d):
        rows=d if isinstance(d,list) else (d or {}).get('jobs',[])
        return [normalize(x.get('title'),x.get('company'),x.get('url'),x.get('location','Remote'),x.get('description'),x.get('type'),'remote','Working Nomads',x.get('pub_date') or x.get('created_at'),x.get('salary')) for x in rows]
    await asyncio.gather(
        add('Jobicy','https://jobicy.com/api/v2/remote-jobs',{'count':100},jobicy),
        add('Remote OK','https://remoteok.com/api',None,remoteok),
        add('Arbeitnow','https://www.arbeitnow.com/api/job-board-api',{'page':1},arbeit),
        add('Remotive','https://remotive.com/api/remote-jobs',{'limit':100},remotive),
        add('Himalayas','https://himalayas.app/jobs/api',{'limit':100},himalayas),
        add('Working Nomads','https://www.workingnomads.com/api/exposed_jobs/',None,working),
    )
    return out,status

async def ats_fetch(client,line):
    line=line.strip();
    if not line or line.startswith('#'): return [],None
    if ':' not in line: return [],'Use provider:board-slug, e.g. greenhouse:stripe'
    provider,slug=line.split(':',1); provider=provider.lower().strip(); slug=slug.strip().strip('/')
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,100}',slug): return [],'Invalid board slug'
    jobs=[]
    if provider=='greenhouse':
        d=await get_json(client,f'https://boards-api.greenhouse.io/v1/boards/{slug}/jobs',{'content':'true'})
        for x in (d or {}).get('jobs',[]): jobs.append(normalize(x.get('title'),slug,x.get('absolute_url'),(x.get('location') or {}).get('name'),x.get('content'),'','',f'Greenhouse:{slug}',x.get('updated_at')))
    elif provider in ('lever','lever-eu'):
        host='api.eu.lever.co' if provider=='lever-eu' else 'api.lever.co'
        d=await get_json(client,f'https://{host}/v0/postings/{slug}',{'mode':'json'})
        for x in (d or []) if isinstance(d,list) else []:
            cats=x.get('categories') or {}; jobs.append(normalize(x.get('text'),slug,x.get('hostedUrl') or x.get('applyUrl'),cats.get('location'),x.get('descriptionPlain'),cats.get('commitment'),x.get('workplaceType'),f'Lever:{slug}',x.get('createdAt'),x.get('salaryRange')))
    elif provider=='ashby':
        d=await get_json(client,f'https://api.ashbyhq.com/posting-api/job-board/{slug}',{'includeCompensation':'true'})
        for x in (d or {}).get('jobs',[]): jobs.append(normalize(x.get('title'),slug,x.get('jobUrl'),x.get('location'),x.get('descriptionPlain'),x.get('employmentType'),x.get('workplaceType'),f'Ashby:{slug}',x.get('publishedAt'),x.get('compensation')))
    elif provider=='workable':
        d=await get_json(client,f'https://apply.workable.com/api/v1/widget/accounts/{slug}',{'details':'true'})
        rows=(d or {}).get('jobs',[])
        for x in rows: jobs.append(normalize(x.get('title'),slug,'https://apply.workable.com/'+slug+'/j/'+str(x.get('shortcode','')),x.get('location'),x.get('description'),x.get('employment_type'),x.get('telecommuting') and 'remote' or '',f'Workable:{slug}',x.get('created_at'),x.get('salary')))
    else: return [],f'Unsupported provider: {provider}'
    return [x for x in jobs if x],None

@app.get('/',response_class=HTMLResponse)
async def home():
    return open(os.path.join(BASE,'index.html'),encoding='utf8').read()

@app.post('/api/search')
async def search(req:SearchRequest):
    async with httpx.AsyncClient(follow_redirects=True) as client:
        feeds,status=await remote_feeds(client)
        lines=[x for x in req.ats_boards.splitlines() if x.strip()]
        ats_results=await asyncio.gather(*[ats_fetch(client,x) for x in lines]) if lines else []
    ats_errors=[]
    for rows,err in ats_results:
        feeds.extend(rows)
        if err: ats_errors.append(err)
    # deduplicate using canonical URL then title/company
    seen=set(); unique=[]
    for j in feeds:
        key=(j['url'].split('?')[0].rstrip('/').lower() or (j['title']+'|'+j['company']).lower())
        if key not in seen: seen.add(key);unique.append(j)
    q=[x.strip().lower() for x in req.keywords.split(',') if x.strip()]
    terms=[x for x in re.split(r'\W+',req.keywords.lower()) if len(x)>2]
    filtered=[]
    for j in unique:
        text=(j['title']+' '+j['company']+' '+j['location']+' '+j['description']+' '+j['employment']).lower()
        if q and not any(x in text for x in q): continue
        if not q and terms and not any(x in text for x in terms): continue
        mode=(j['workplace']+' '+j['location']).lower()
        if req.work_mode=='remote' and not ('remote' in mode or 'worldwide' in mode or 'anywhere' in mode): continue
        if req.work_mode=='hybrid' and 'hybrid' not in mode: continue
        if req.work_mode=='onsite' and not any(x in mode for x in ('on-site','onsite','office-based','in person')): continue
        if req.employment!='any' and req.employment.replace('-',' ').lower() not in (j['employment']+' '+j['description'][:500]).lower(): continue
        if req.countries and not any(c.strip().lower() in (j['location']+' '+j['description'][:1000]).lower() for c in req.countries.split(',')): continue
        if req.date_days and j['posted']:
            try:
                raw=str(j['posted']).replace('Z','+00:00')
                dt=datetime.fromisoformat(raw)
                if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
                if (datetime.now(timezone.utc)-dt).days>req.date_days: continue
            except Exception: pass
        filtered.append(j)
    # Prioritize matching, not exclude any profession
    priority=['executive assistant','administrative assistant','virtual assistant','personal assistant']
    filtered.sort(key=lambda j:(-sum(1 for p in priority if p in j['title'].lower()),j['title'].lower()))
    return {'total_sources':len(unique),'total_matches':len(filtered[:req.max_results]),'jobs':filtered[:req.max_results],'feed_status':status,'ats_errors':ats_errors,'coverage_note':'Public feeds and employer ATS boards supplied by you. No single free public source indexes every employer vacancy.'}

@app.post('/api/parse-resume')
async def parse_resume(file:UploadFile=File(...)):
    raw=await file.read()
    if len(raw)>12*1024*1024: raise HTTPException(413,'Resume file exceeds 12 MB')
    name=(file.filename or '').lower()
    try:
        if name.endswith('.pdf'):
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(raw)); text='\n'.join(p.extract_text() or '' for p in reader.pages)
        elif name.endswith('.docx'):
            from docx import Document
            doc=Document(io.BytesIO(raw)); text='\n'.join(p.text for p in doc.paragraphs)
            for table in doc.tables:
                for row in table.rows: text+='\n'+' | '.join(c.text for c in row.cells)
        elif name.endswith(('.txt','.md')): text=raw.decode('utf8',errors='ignore')
        else: raise HTTPException(415,'Upload PDF, DOCX, TXT or MD master resume')
    except HTTPException: raise
    except Exception as e: raise HTTPException(400,'Could not read this file. Try a text-based PDF or DOCX.')
    if not text.strip(): raise HTTPException(400,'No readable text found in the uploaded resume')
    return {'text':text[:60000],'filename':file.filename}

@app.post('/api/tailor')
async def tailor(req:TailorRequest):
    if not req.master_resume.strip() or not req.job_description.strip(): raise HTTPException(400,'Master resume and job description are required')
    if not req.api_key.strip(): raise HTTPException(400,'Add your AI API key in Settings to generate a truly AI-tailored resume. The key is used only for this request and is not saved.')
    prompt=f'''You are a senior in-house recruiter and ATS resume strategist. Create a recruiter-ready, ATS-compatible application for this exact vacancy. Never fabricate facts, employers, dates, qualifications, tools, metrics or achievements. Use only evidence in the master resume. If a JD requirement is not supported, mark it as a gap and do not claim it. Preserve factual chronology. Do not keyword-stuff. Use clear standard headings, simple one-column layout, concise accomplishment bullets, strong verbs, and natural JD terminology. Prioritize the most relevant genuine experience. Include a tailored professional summary, skills supported by evidence, rewritten experience bullets, education/certifications, a tailored cover letter, keyword match table, missing requirements, and factual verification checklist. Be persuasive but truthful. Return Markdown with sections clearly separated.\n\nJOB TITLE: {req.job_title}\nCOMPANY: {req.company}\n\nJOB DESCRIPTION:\n{req.job_description}\n\nMASTER RESUME:\n{req.master_resume}'''
    base=req.api_base.rstrip('/')
    async with httpx.AsyncClient(timeout=90) as c:
        try:
            r=await c.post(base+'/chat/completions',headers={'Authorization':'Bearer '+req.api_key,'Content-Type':'application/json'},json={'model':req.model,'temperature':0.25,'messages':[{'role':'system','content':'You are a precise recruiter and ATS resume specialist. Never invent candidate facts.'},{'role':'user','content':prompt}]})
            r.raise_for_status(); data=r.json(); output=data['choices'][0]['message']['content']
        except Exception as e: raise HTTPException(502,'AI provider request failed. Check API base, model, key and provider quota.')
    return {'document':output,'model':req.model}

@app.get('/api/health')
async def health(): return {'status':'ok','version':'2.0'}
