import unittest, tempfile
from pathlib import Path
import agent
class AgentTests(unittest.TestCase):
    def test_terms(self):
        self.assertIn("python",agent.terms("Python and project management"))
    def test_normalize(self):
        j=agent.normalize({"title":"Operations Manager","company":"Example","url":"https://example.com","description":"Manage teams"},"test")
        self.assertEqual(j["title"],"Operations Manager")
        self.assertEqual(j["source"],"test")
    def test_role_inference(self):
        roles=agent.infer_roles("Operations Manager\nManaged vendor contracts and facilities.")
        self.assertTrue(any("Manager" in x for x in roles))
    def test_score_range(self):
        score,matched=agent.score_job({"title":"Operations Manager","description":"vendor management operations"}, "Operations Manager vendor management")
        self.assertGreaterEqual(score,0); self.assertLessEqual(score,100)
if __name__=="__main__": unittest.main()
