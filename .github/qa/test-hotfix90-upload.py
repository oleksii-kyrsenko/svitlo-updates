import copy,importlib.util,pathlib,unittest
from unittest.mock import patch
s=importlib.util.spec_from_file_location('upload',pathlib.Path(__file__).with_name('hotfix90-upload.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AcceptanceGate(unittest.TestCase):
 def fixture(self):
  run={'head_sha':m.HEAD,'workflow_id':406194624,'head_branch':'qa/cherkasy-hotfix-90','status':'completed','conclusion':'success'}
  jobs=[{'id':1,'name':'required','status':'completed','conclusion':'success'}]
  return run,jobs
 def test_requires_exact_completed_successful_run_and_every_actual_case(self):
  run,jobs=self.fixture()
  with patch.object(m,'api',side_effect=[run,{'jobs':jobs}]):self.assertEqual(m.check_run(1,{'required'})[0]['conclusion'],'success')
  for change in [{'head_sha':'0'*40},{'workflow_id':1},{'head_branch':'another'},{'status':'in_progress'},{'conclusion':'failure'}]:
   with self.subTest(run=change),patch.object(m,'api',side_effect=[{**run,**change},{'jobs':jobs}]),self.assertRaises(ValueError):m.check_run(1,{'required'})
  for values in [[],jobs+jobs,[{**jobs[0],'conclusion':'skipped'}],[{**jobs[0],'status':'in_progress'}]]:
   with self.subTest(jobs=values),patch.object(m,'api',side_effect=[run,{'jobs':values}]),self.assertRaises(ValueError):m.check_run(1,{'required'})
if __name__=='__main__':unittest.main()
