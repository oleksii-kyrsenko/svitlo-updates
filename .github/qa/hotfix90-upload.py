"""Upload only the accepted hotfix to its existing draft; never publish a channel."""
import hashlib,itertools,json,os,pathlib,shutil,subprocess

REPO='oleksii-kyrsenko/svitlo-updates'
HEAD='1c7ea8ca8c384fd2bc154cdb30b9abaccd893308'
SHA='07a137180d064780ec266b816a5994619f13b0dabcb66ce200d5b803b6bcd7d4'
SOURCE='a8dce95ec094b03d815380b01e7d52c8cf2758dc'
TAG='android-test-90'
RELEASE_ID=463463959

def gh(*args):return subprocess.check_output(['gh',*args],text=True)
def api(path):return json.loads(gh('api',path))
def require(condition,message):
 if not condition:raise ValueError(message)

def check_run(run_id,wanted):
 run=api(f'repos/{REPO}/actions/runs/{run_id}')
 require(run['head_sha']==HEAD and run['workflow_id']==406194624 and run['head_branch']=='qa/cherkasy-hotfix-90','Acceptance run identity changed')
 require(run['status']=='completed' and run['conclusion']=='success','Required Android acceptance run did not pass')
 jobs=api(f'repos/{REPO}/actions/runs/{run_id}/jobs?per_page=100')['jobs']
 actual=[j for j in jobs if j['name'] in wanted]
 require(len(actual)==len(wanted) and {j['name'] for j in actual}==wanted,'Missing or duplicated required Android case')
 require(all(j['status']=='completed' and j['conclusion']=='success' for j in actual),'An actual Android case did not pass')
 return [{'id':j['id'],'name':j['name'],'conclusion':j['conclusion']} for j in actual]

def main():
 require(os.environ.get('GH_REPO')==REPO,'Wrong release repository')
 meta=json.loads(pathlib.Path('.github/qa/native90/meta.json').read_text())
 require(meta['sha256']==SHA and meta['size']==82323457 and meta['versionCode']==90 and meta['version']=='0.1.54' and meta['sourceCommit']==SOURCE,'Hotfix metadata changed')
 require(meta['packageName']=='ua.svitlo.app.testing' and meta['coverageRelease'] is False and meta['nativeBuild'] is False,'Wrong release scope')
 accepted=[]
 accepted+=check_run(46435439165,{f'Retention API{a} saved{t} 89to90' for a,t in itertools.product([30,35,36],['aurora','moss'])})
 accepted+=check_run(46435447155,{f'Popivka live graph API{a} 89to90' for a in [30,35,36]})
 path=pathlib.Path('candidate')/meta['fileName'];raw=path.read_bytes()
 require(len(raw)==meta['size'] and hashlib.sha256(raw).hexdigest()==SHA,'APK differs from accepted bytes')
 release=api(f'repos/{REPO}/releases/{RELEASE_ID}')
 require(release['draft'] is True and release['tag_name']==TAG,'Only the existing draft can receive these assets')
 for asset in release['assets']:
  if asset['name']=='svitlo-test-90.apk':require(asset['digest']=='sha256:'+SHA and asset['size']==meta['size'],'An unexpected APK already occupies this release')
 out=pathlib.Path(os.environ['RUNNER_TEMP'])/'hotfix90-release';out.mkdir()
 shutil.copyfile(path,out/'svitlo-test-90.apk')
 (out/'SHA256SUMS.txt').write_text(SHA+'  svitlo-test-90.apk\n')
 names=['signature.txt','verification.json','THIRD_PARTY_NOTICES.txt']
 for name in names:shutil.copyfile(pathlib.Path('.github/qa/hotfix90-release')/name,out/name)
 proof=json.loads((out/'verification.json').read_text())
 require(proof['sha256']==SHA and proof['sourceHead']==SOURCE and proof['changedZipEntries']==['assets/index.android.bundle'] and proof['unchangedNonBundleEntries']==1052,'Build provenance changed')
 files=['svitlo-test-90.apk','SHA256SUMS.txt',*names]
 subprocess.run(['gh','release','upload',TAG,*[str(out/name) for name in files],'--repo',REPO,'--clobber'],check=True)
 current=api(f'repos/{REPO}/releases/{RELEASE_ID}');apk=next(a for a in current['assets'] if a['name']=='svitlo-test-90.apk')
 require(current['draft'] is True and apk['digest']=='sha256:'+SHA and apk['size']==meta['size'],'Uploaded draft APK integrity failed')
 receipt={'releaseId':current['id'],'tag':TAG,'apkSha256':SHA,'apkSize':meta['size'],'acceptedAndroidJobs':accepted,'draftOnly':True,'channelChanged':False}
 (out/'upload-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))

if __name__=='__main__':main()
