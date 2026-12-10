import os, tempfile, unittest
from pathlib import Path
import agent, server
from fastapi.testclient import TestClient

class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.old_db=agent.DB
        agent.DB=Path(tempfile.mktemp(suffix='.sqlite'))
        self.client=TestClient(server.app)
        self.client.post('/api/upload-resume',files={'file':('resume.txt',b'Jane Example\njane@example.com\nOperations Manager\nManaged facilities and vendor contracts.\nSkills: budgeting, scheduling, team leadership.','text/plain')})
        row={'id':'feature-job','title':'Operations Manager','company':'Example Co','location':'Mumbai','url':'https://example.com','source':'test','description':'Manage facilities and vendor contracts','employment':'Full-time','workplace':'onsite','posted':'today','discovered':'2026-12-10','score':70,'verdict':'apply','matched':'facilities, operations'}
        c=agent.db(); c.execute('''INSERT INTO jobs(id,title,company,location,url,source,description,employment,workplace,posted,discovered,score,verdict,matched) VALUES(:id,:title,:company,:location,:url,:source,:description,:employment,:workplace,:posted,:discovered,:score,:verdict,:matched)''',row); c.commit()
    def tearDown(self):
        try: os.remove(agent.DB)
        except OSError: pass
        agent.DB=self.old_db
    def test_cv_preview_and_download(self):
        self.assertEqual(self.client.get('/api/job/feature-job/cv?template=modern').status_code,200)
        r=self.client.get('/api/job/feature-job/cv.docx?template=classic')
        self.assertEqual(r.status_code,200); self.assertGreater(len(r.content),500)
    def test_contact_followup_and_batch(self):
        r=self.client.post('/api/job/feature-job/contact',json={'contact_name':'Recruiter','contact_email':'r@example.com','followup_due':'2026-12-15'})
        self.assertEqual(r.status_code,200)
        self.assertEqual(len(self.client.get('/api/followups').json()['followups']),1)
        batch=self.client.post('/api/batch-drafts',json={'job_ids':['feature-job'],'template':'minimal'})
        self.assertEqual(batch.json()['prepared'],1)
    def test_autofill_profile(self):
        d=self.client.get('/api/autofill-profile').json()
        self.assertEqual(d['email'],'jane@example.com')
        self.assertEqual(d['name'],'Jane Example')

if __name__=='__main__': unittest.main()
