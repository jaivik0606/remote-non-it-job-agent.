"""Free, lightweight job discovery and resume-matching engine. No paid API required."""
from __future__ import annotations
import re, json, time, hashlib, sqlite3, os
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
DB = DATA / "jobs.sqlite3"
CONFIG = json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent":"Mozilla/5.0 (compatible; WorldwideJobAgent/1.0; +local-user-agent)"}
STOP = set("""about above after again against all also and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not of off on once only or other our ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours yourself yourselves""".split())
def terms(s:str):
    return {x.lower() for x in re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{1,}", s or "") if x.lower() not in STOP and len(x)>2}
def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(
      id TEXT PRIMARY KEY,title TEXT,company TEXT,location TEXT,url TEXT,source TEXT,
      description TEXT,employment TEXT,workplace TEXT,posted TEXT,discovered TEXT,
      score INTEGER DEFAULT 0, verdict TEXT DEFAULT 'review', matched TEXT DEFAULT '',
      status TEXT DEFAULT 'saved', reference TEXT DEFAULT '', notes TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS profile(
      id INTEGER PRIMARY KEY CHECK(id=1), resume_text TEXT DEFAULT '', filename TEXT DEFAULT '',
      target_roles TEXT DEFAULT '', preferences TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS applications(
      id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, contact_name TEXT DEFAULT '',
      contact_email TEXT DEFAULT '', contact_role TEXT DEFAULT '', contact_source TEXT DEFAULT '',
      applied_at TEXT DEFAULT '', followup_due TEXT DEFAULT '', followup_count INTEGER DEFAULT 0,
      email_subject TEXT DEFAULT '', email_body TEXT DEFAULT '', notes TEXT DEFAULT '')""")
    c.execute("INSERT OR IGNORE INTO profile(id) VALUES(1)")
    c.commit(); return c
def profile():
    r=db().execute("SELECT * FROM profile WHERE id=1").fetchone()
    return dict(r) if r else {}
def save_profile(resume_text=None, filename=None, target_roles=None, preferences=None):
    c=db()
    for k,v in dict(resume_text=resume_text,filename=filename,target_roles=target_roles,preferences=preferences).items():
        if v is not None: c.execute(f"UPDATE profile SET {k}=? WHERE id=1",(v,))
    c.commit()
def infer_roles(text):
    # Infer title phrases from resume; intentionally not restricted to a single industry.
    lines=[re.sub(r"^[•*\\-\\d. ]+","",x).strip() for x in text.splitlines()]
    candidates=[]
    title_words=("manager","assistant","engineer","developer","analyst","specialist","coordinator","director","executive","administrator","consultant","designer","accountant","technician","sales","marketing","teacher","nurse","operator","architect","lead","officer","representative","writer","editor","researcher","recruiter","supervisor","chef","mechanic","planner","scientist","support","associate","president","founder","product","project","program","customer","finance","human resources","facility","operations","procurement","logistics","legal","quality")
    for line in lines[:100]:
        low=line.lower()
        if len(line)<4 or len(line)>95: continue
        if any(w in low for w in title_words) and len(terms(line))>=2:
            candidates.append(line)
    # Pull likely headline from first 15 lines and experience headings.
    for line in lines[:15]:
        if 5 <= len(line) <= 90 and len(terms(line))>=2 and not re.search(r"@|https?://|\\d{4}",line):
            if any(w in line.lower() for w in title_words): candidates.insert(0,line)
    unique=[]
    for x in candidates:
        if x.lower() not in [y.lower() for y in unique]: unique.append(x)
    return unique[:12]
def score_job(job, resume, roles="", prefs=None):
    prefs=prefs or {}
    rt=terms(resume); jt=terms((job.get("title","")+" ")*3 + job.get("description",""))
    overlap=rt & jt
    skill=round(55*len(overlap)/max(1,min(len(rt),45)))
    title_bonus=20 if any(t.lower() in job.get("title","").lower() or job.get("title","").lower() in t.lower() for t in re.split(r"[,;\\n]",roles) if len(t.strip())>3) else 0
    seniority=10 if any(x in (job.get("title","")+" "+job.get("description","")).lower() for x in ("senior","lead","manager","director","head")) and any(x in resume.lower() for x in ("senior","lead","manager","director","head")) else 0
    workplace=prefs.get("workplace","any")
    wbonus=10 if workplace=="any" or workplace.lower() in (job.get("workplace","")+" "+job.get("location","")).lower() else 0
    score=min(100,skill+title_bonus+seniority+wbonus+5)
    matched=", ".join(sorted(overlap)[:30])
    return score, matched
def normalize(raw, source):
    title=str(raw.get("title") or raw.get("position") or raw.get("name") or "Untitled role")
    company=str(raw.get("company_name") or raw.get("company") or raw.get("organization") or "Company not listed")
    loc=str(raw.get("location") or raw.get("candidate_required_location") or raw.get("locations") or "Not specified")
    url=str(raw.get("url") or raw.get("apply_url") or raw.get("application_url") or raw.get("jobUrl") or "")
    desc=raw.get("description") or raw.get("description_text") or raw.get("job_description") or ""
    if isinstance(desc,dict): desc=json.dumps(desc)
    desc=BeautifulSoup(str(desc),"html.parser").get_text(" ",strip=True)[:18000]
    posted=str(raw.get("publication_date") or raw.get("date") or raw.get("created_at") or raw.get("publishedAt") or "")
    employment=str(raw.get("job_type") or raw.get("employment_type") or raw.get("employmentType") or "Not specified")
    workplace="remote" if any(x in (loc+" "+title+" "+desc[:500]).lower() for x in ("remote","work from home","distributed")) else "onsite/hybrid/unspecified"
    ident=hashlib.sha1((title+"|"+company+"|"+url).encode()).hexdigest()[:20]
    return dict(id=ident,title=title,company=company,location=loc,url=url,source=source,description=desc,
                employment=employment,workplace=workplace,posted=posted,discovered=datetime.now(timezone.utc).isoformat())
def fetch_json(url, params=None):
    r=requests.get(url,params=params,headers=HEADERS,timeout=22); r.raise_for_status(); return r.json()
def discover():
    cfg=CONFIG["sources"]; found=[]; errors=[]
    tasks=[
      ("arbeitnow",lambda: fetch_json("https://www.arbeitnow.com/api/job-board-api")),
      ("remotive",lambda: fetch_json("https://remotive.com/api/remote-jobs",{"limit":100})),
      ("remoteok",lambda: fetch_json("https://remoteok.com/api")),
      ("jobicy",lambda: fetch_json("https://jobicy.com/api/v2/remote-jobs",{"count":100})),
      ("himalayas",lambda: fetch_json("https://himalayas.app/jobs/api",{"limit":100}))
    ]
    for source,fn in tasks:
        if not cfg.get(source): continue
        try:
            data=fn()
            if isinstance(data,dict):
                rows=data.get("data") or data.get("jobs") or data.get("results") or []
            else: rows=data
            for raw in rows[:CONFIG.get("max_results_per_source",100)]:
                if isinstance(raw,dict): found.append(normalize(raw,source))
        except Exception as e: errors.append(f"{source}: {str(e)[:180]}")
    # Public ATS board endpoints. Add company board slugs in config.json.
    ats=CONFIG.get("ats_companies",{})
    for slug in ats.get("greenhouse",[]) if cfg.get("greenhouse") else []:
        try:
            for x in fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",{"content":"true"}).get("jobs",[]):
                found.append(normalize({"title":x.get("title"),"company":slug,"location":(x.get("location") or {}).get("name"),"url":x.get("absolute_url"),"description":x.get("content"),"id":x.get("id")},"greenhouse"))
        except Exception as e: errors.append(f"greenhouse/{slug}: {str(e)[:120]}")
    for slug in ats.get("lever",[]) if cfg.get("lever") else []:
        try:
            for x in fetch_json(f"https://api.lever.co/v0/postings/{slug}",{"mode":"json"}):
                cats=x.get("categories") or {}
                found.append(normalize({"title":x.get("text"),"company":slug,"location":cats.get("location"),"url":x.get("hostedUrl"),"description":x.get("descriptionPlain"),"employmentType":cats.get("commitment")},"lever"))
        except Exception as e: errors.append(f"lever/{slug}: {str(e)[:120]}")
    for slug in ats.get("ashby",[]) if cfg.get("ashby") else []:
        try:
            for x in fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}").get("jobs",[]):
                found.append(normalize({"title":x.get("title"),"company":slug,"location":x.get("location"),"url":x.get("jobUrl"),"description":x.get("descriptionPlain"),"employmentType":x.get("employmentType")},"ashby"))
        except Exception as e: errors.append(f"ashby/{slug}: {str(e)[:120]}")
    p=profile(); resume=p.get("resume_text",""); roles=p.get("target_roles","")
    c=db(); added=0
    for j in found:
        j["score"],j["matched"]=score_job(j,resume,roles)
        j["verdict"]="apply" if j["score"]>=65 else "review" if j["score"]>=30 else "skip"
        try:
            c.execute("""INSERT OR IGNORE INTO jobs(id,title,company,location,url,source,description,employment,workplace,posted,discovered,score,verdict,matched)
            VALUES(:id,:title,:company,:location,:url,:source,:description,:employment,:workplace,:posted,:discovered,:score,:verdict,:matched)""",j)
            if c.execute("SELECT changes()").fetchone()[0]: added+=1
        except Exception: pass
    c.commit()
    return {"found":len(found),"added":added,"errors":errors}
def list_jobs(q="",workplace="any",employment="any",minimum_score=0,source="any",limit=500):
    c=db(); sql="SELECT * FROM jobs WHERE score>=?"; args=[int(minimum_score)]
    if q:
        sql+=" AND (title LIKE ? OR company LIKE ? OR description LIKE ? OR location LIKE ?)"
        args += [f"%{q}%"]*4
    if workplace!="any": sql+=" AND (lower(workplace) LIKE ? OR lower(location) LIKE ?)"; args += [f"%{workplace.lower()}%"]*2
    if employment!="any": sql+=" AND lower(employment) LIKE ?"; args += [f"%{employment.lower()}%"]
    if source!="any": sql+=" AND source=?"; args.append(source)
    sql+=" ORDER BY score DESC, discovered DESC LIMIT ?"; args.append(min(int(limit),1000))
    return [dict(x) for x in c.execute(sql,args).fetchall()]
def set_job(job_id, **fields):
    allowed={"status","reference","notes","verdict"}
    fields={k:v for k,v in fields.items() if k in allowed}
    if not fields:return
    c=db(); c.execute("UPDATE jobs SET "+",".join(k+"=?" for k in fields)+" WHERE id=?",list(fields.values())+[job_id]); c.commit()
def tailor(job):
    p=profile(); resume=p.get("resume_text","").strip()
    if not resume: raise ValueError("Upload a resume first.")
    # Truth-preserving tailoring: reorder existing resume content; never invent achievements.
    desc=job.get("description",""); rt=resume.splitlines()
    scored=sorted(enumerate(rt),key=lambda pair:len(terms(pair[1]) & terms(job.get("title","")+" "+desc)),reverse=True)
    selected=[line for _,line in scored if line.strip()][:]
    title=job.get("title","the role")
    letter=(f"Dear Hiring Team,\\n\\nI am writing to express my interest in the {title} position at {job.get('company','your organization')}. "
            f"My background and experience, as described in my resume, may be relevant to the requirements of this role. "
            f"I would welcome the opportunity to discuss how my skills and experience could contribute to your team.\\n\\n"
            f"Thank you for your time and consideration.\\n\\nKind regards,\\n[Your name]")
    return {"resume":"\\n".join(selected),"cover_letter":letter,"matched_skills":job.get("matched",""),
            "notice":"Draft uses only information in your uploaded resume. Review every line and replace [Your name] before applying."}


CV_TEMPLATES = {
 "professional":"Clean & corporate", "modern":"Modern", "minimal":"Minimal",
 "classic":"Classic", "creative":"Creative", "sidebar":"Sidebar"
}
def cv_content(job, template="professional"):
    p=profile(); resume=p.get("resume_text","").strip()
    if not resume: raise ValueError("Upload a resume first.")
    if template not in CV_TEMPLATES: template="professional"
    jd=job.get("title","")+" "+job.get("description","")
    lines=[x.strip() for x in resume.splitlines() if x.strip()]
    ranked=sorted(enumerate(lines),key=lambda z:len(terms(z[1]) & terms(jd)),reverse=True)
    # Keep all source facts, with relevant lines moved upward. No invented details.
    ordered=[x for _,x in ranked]
    return {"template":template,"template_name":CV_TEMPLATES[template],"lines":ordered,
      "keywords":sorted(terms(jd)&terms(resume)),"changes":"Relevant existing resume lines are prioritized; no new experience, metrics or credentials are added.",
      "gaps":sorted(terms(jd)-terms(resume))[:30]}
def create_cv_docx(job, template="professional"):
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from io import BytesIO
    data=cv_content(job,template); p=profile(); doc=Document(); sec=doc.sections[0]
    sec.top_margin=Inches(.55); sec.bottom_margin=Inches(.55); sec.left_margin=Inches(.7); sec.right_margin=Inches(.7)
    styles=doc.styles
    styles['Normal'].font.name='Arial'; styles['Normal'].font.size=Pt(9)
    palette={"professional":(31,55,85),"modern":(25,115,125),"minimal":(65,65,65),"classic":(80,50,35),"creative":(105,65,135),"sidebar":(35,75,115)}
    rgb=palette.get(template,palette['professional'])
    heading=doc.add_paragraph(); heading.alignment=WD_ALIGN_PARAGRAPH.CENTER
    display_name=next((x.strip() for x in p.get('resume_text','').splitlines() if x.strip()),'Resume')
    if len(display_name)>70 or '@' in display_name: display_name='Resume'
    run=heading.add_run(display_name); run.bold=True; run.font.size=Pt(19); run.font.color.rgb=RGBColor(*rgb)
    sub=doc.add_paragraph(); sub.alignment=WD_ALIGN_PARAGRAPH.CENTER
    sr=sub.add_run(job.get('title','Target role')+' | Tailored CV'); sr.italic=True; sr.font.color.rgb=RGBColor(*rgb)
    if template=='sidebar':
        intro=doc.add_paragraph('PROFILE & CONTACT DETAILS'); intro.runs[0].bold=True; intro.runs[0].font.color.rgb=RGBColor(*rgb)
    elif template=='creative':
        doc.add_paragraph('✦  '+job.get('title','Target role')+'  ✦')
    elif template=='classic':
        doc.add_paragraph('________________________________________________________________')
    for line in data['lines']:
        if len(line)<70 and (line.isupper() or line.lower() in ('experience','education','skills','certifications','projects','summary','profile')):
            h=doc.add_heading(line.title(),level=2); h.runs[0].font.color.rgb=RGBColor(*rgb)
        else:
            doc.add_paragraph(line,style='Normal')
    doc.add_paragraph('Tailoring note: '+data['changes']).italic=True
    out=BytesIO(); doc.save(out); return out.getvalue()
def application_email(job, contact_name='', style='professional'):
    p=profile(); text=p.get('resume_text',''); name='[Your name]'
    # Extract a plausible name from the first resume line only when clearly available.
    first=next((x.strip() for x in text.splitlines() if x.strip()),'')
    if first and len(first)<60 and not any(c in first for c in '@|:'): name=first
    opener={"professional":"I am writing to express my interest in","concise":"I would like to apply for","warm":"I was pleased to see the opening for"}.get(style,"I am writing to express my interest in")
    title=job.get('title','the role'); company=job.get('company','your organization')
    body=f"Dear {contact_name or 'Hiring Team'},\n\n{opener} {title} at {company}. My resume outlines my relevant experience and skills. I would welcome the opportunity to discuss how my background aligns with the role.\n\nThank you for your time and consideration.\n\nKind regards,\n{name}"
    return {"subject":f"Application: {title} - {name}","body":body}
