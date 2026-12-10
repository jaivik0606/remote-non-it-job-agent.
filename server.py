from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse, PlainTextResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import json, csv, io, asyncio, re
from agent import profile, save_profile, infer_roles, discover, list_jobs, db, set_job, tailor, cv_content, create_cv_docx, application_email, CV_TEMPLATES

ROOT=Path(__file__).resolve().parent
app=FastAPI(title="Worldwide Job Agent",version="1.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET","POST","OPTIONS"], allow_headers=["*"])
app.mount("/ui",StaticFiles(directory=ROOT/"ui"),name="ui")
class ProfileUpdate(BaseModel):
    target_roles:str|None=None
    preferences:str|None=None
class TrackUpdate(BaseModel):
    status:str|None=None
    reference:str|None=None
    notes:str|None=None
class SearchFilter(BaseModel):
    q:str=""
    workplace:str="any"
    employment:str="any"
    minimum_score:int=0
    source:str="any"
@app.get("/",response_class=HTMLResponse)
def home(): return (ROOT/"ui"/"index.html").read_text(encoding="utf-8")
@app.get("/api/profile")
def get_profile():
    p=profile()
    return {"has_resume":bool(p.get("resume_text")),"filename":p.get("filename",""),
            "target_roles":p.get("target_roles",""),"suggested_roles":infer_roles(p.get("resume_text","")) if p.get("resume_text") else [],
            "resume_chars":len(p.get("resume_text",""))}
@app.post("/api/upload-resume")
async def upload_resume(file:UploadFile=File(...)):
    name=file.filename or "resume"
    data=await file.read()
    if len(data)>8*1024*1024: raise HTTPException(413,"Resume must be under 8 MB.")
    suffix=Path(name).suffix.lower()
    try:
        if suffix in (".txt",".md"): text=data.decode("utf-8",errors="ignore")
        elif suffix==".pdf":
            from pypdf import PdfReader
            import io
            text="\\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
        elif suffix==".docx":
            from docx import Document
            import io
            text="\\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
        else: raise HTTPException(400,"Upload PDF, DOCX, TXT or MD.")
    except HTTPException: raise
    except Exception as e: raise HTTPException(400,f"Could not read resume: {e}")
    if len(text.strip())<40: raise HTTPException(400,"Not enough readable text. Try a text-based PDF or DOCX.")
    roles=", ".join(infer_roles(text))
    save_profile(resume_text=text,filename=name,target_roles=roles)
    return {"ok":True,"filename":name,"suggested_roles":infer_roles(text),"target_roles":roles}
@app.post("/api/profile")
def update_profile(x:ProfileUpdate):
    save_profile(target_roles=x.target_roles,preferences=x.preferences)
    return {"ok":True}
@app.post("/api/search")
def search():
    return discover()
@app.post("/api/jobs")
def jobs(x:SearchFilter):
    return {"jobs":list_jobs(x.q,x.workplace,x.employment,x.minimum_score,x.source)}
@app.get("/api/jobs")
def jobs_get(q:str="",workplace:str="any",employment:str="any",minimum_score:int=0,source:str="any"):
    return {"jobs":list_jobs(q,workplace,employment,minimum_score,source)}
@app.get("/api/job/{job_id}")
def job_detail(job_id:str):
    r=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not r: raise HTTPException(404,"Job not found")
    return dict(r)
@app.post("/api/job/{job_id}/track")
def track(job_id:str,x:TrackUpdate):
    if not db().execute("SELECT 1 FROM jobs WHERE id=?",(job_id,)).fetchone(): raise HTTPException(404,"Job not found")
    set_job(job_id,**x.model_dump(exclude_none=True)); return {"ok":True}
@app.get("/api/job/{job_id}/tailor")
def tailor_job(job_id:str):
    r=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not r: raise HTTPException(404,"Job not found")
    try:return tailor(dict(r))
    except ValueError as e: raise HTTPException(400,str(e))
@app.get("/api/export.csv")
def export():
    rows=list_jobs(limit=1000); out=io.StringIO()
    if rows:
        w=csv.DictWriter(out,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return PlainTextResponse(out.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=jobs.csv"})
@app.get("/api/stream")
async def stream(request:Request):
    async def events():
        yield "event: ready\\ndata: Connected\\n\\n"
        while not await request.is_disconnected():
            yield "event: heartbeat\\ndata: ok\\n\\n"; await asyncio.sleep(15)
    return StreamingResponse(events(),media_type="text/event-stream")
@app.get("/api/health")
def health(): return {"ok":True,"resume_loaded":bool(profile().get("resume_text")),"jobs":len(list_jobs(limit=1000))}


class ContactUpdate(BaseModel):
    contact_name:str|None=None
    contact_email:str|None=None
    contact_role:str|None=None
    contact_source:str|None=None
    followup_due:str|None=None
    notes:str|None=None

@app.get('/api/cv/templates')
def cv_templates(): return {"templates":CV_TEMPLATES}
@app.get('/api/job/{job_id}/cv')
def cv_preview(job_id:str, template:str='professional'):
    r=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not r: raise HTTPException(404,'Job not found')
    try: return cv_content(dict(r),template)
    except ValueError as e: raise HTTPException(400,str(e))
@app.get('/api/job/{job_id}/cv.docx')
def cv_download(job_id:str, template:str='professional'):
    r=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not r: raise HTTPException(404,'Job not found')
    try: data=create_cv_docx(dict(r),template)
    except ValueError as e: raise HTTPException(400,str(e))
    filename=re.sub(r'[^A-Za-z0-9_-]+','_',r['company']+'_'+r['title'])[:80]+'.docx'
    return Response(data,media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename="{filename}"'})
@app.get('/api/job/{job_id}/application-email')
def email_draft(job_id:str, contact_name:str='', style:str='professional'):
    r=db().execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not r: raise HTTPException(404,'Job not found')
    return application_email(dict(r),contact_name,style)
@app.post('/api/job/{job_id}/contact')
def save_contact(job_id:str,x:ContactUpdate):
    if not db().execute("SELECT 1 FROM jobs WHERE id=?",(job_id,)).fetchone(): raise HTTPException(404,'Job not found')
    c=db(); old=c.execute('SELECT id FROM applications WHERE job_id=? ORDER BY id DESC LIMIT 1',(job_id,)).fetchone()
    vals=x.model_dump(exclude_none=True)
    if old:
        c.execute('UPDATE applications SET '+','.join(k+'=?' for k in vals)+' WHERE id=?',list(vals.values())+[old['id']])
    else:
        c.execute('INSERT INTO applications(job_id,contact_name,contact_email,contact_role,contact_source,followup_due,notes) VALUES(?,?,?,?,?,?,?)',
          (job_id,vals.get('contact_name',''),vals.get('contact_email',''),vals.get('contact_role',''),vals.get('contact_source',''),vals.get('followup_due',''),vals.get('notes','')))
    c.commit(); return {'ok':True}
@app.get('/api/followups')
def followups():
    rows=db().execute("SELECT a.*,j.title,j.company,j.url FROM applications a LEFT JOIN jobs j ON a.job_id=j.id WHERE a.followup_due!='' ORDER BY a.followup_due").fetchall()
    return {'followups':[dict(x) for x in rows]}
@app.post('/api/batch-drafts')
def batch_drafts(payload:dict):
    ids=payload.get('job_ids',[])
    if not isinstance(ids,list) or len(ids)>20: raise HTTPException(400,'Select up to 20 jobs per batch.')
    out=[]
    for jid in ids:
        r=db().execute('SELECT * FROM jobs WHERE id=?',(str(jid),)).fetchone()
        if r:
            j=dict(r); out.append({'job_id':jid,'title':j['title'],'company':j['company'],'cv':cv_content(j,payload.get('template','professional')),'email':application_email(j)})
    return {'prepared':len(out),'items':out,'notice':'Drafts only. Review each application and submit manually through the employer site.'}

@app.get('/api/autofill-profile')
def autofill_profile():
    text=profile().get('resume_text','')
    email=re.search(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}',text,re.I)
    phone=re.search(r'(?:\+?\d[\d ()-]{7,}\d)',text)
    first=next((x.strip() for x in text.splitlines() if x.strip()),'')
    name=first if len(first)<70 and not re.search(r'@|https?://|\d{4}',first) else ''
    return {'name':name,'email':email.group(0) if email else '', 'phone':phone.group(0).strip() if phone else ''}
