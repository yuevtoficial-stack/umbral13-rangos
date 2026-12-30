import json, pathlib, tempfile, unittest, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from bridge import snapshot, write_atomic
from validate import validate, validate_file, Invalid

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.rows=[{"user":{"id":str(100000+i),"username":"Ficticio"+str(i)},"roles":[]} for i in range(1010)]
        self.rows[0]["roles"]=["P"];self.rows[1001]["roles"]=["H"];self.rows[1002]["roles"]=["P","H","V"]
        self.rows[1002]["nick"]="Eco [demo]"
        self.rows[1003]["roles"]=["P"];self.rows[1003]["user"]["bot"]=True
        self.rows[1004]["roles"]=["H"];self.rows[1004]["pending"]=True
        self.calls=[]
    def fetch(self,path):
        self.calls.append(path)
        if path.endswith("/roles"):return [{"id":"P"},{"id":"H"},{"id":"V"}]
        after=int(path.split("after=")[1]);return [r for r in self.rows if int(r["user"]["id"])>after][:1000]
    def test_roles(self):
        a=snapshot(self.fetch,"G","P","H","V")
        self.assertEqual(list(map(len,a.values())),[2,2,1])
        self.assertEqual(len(self.calls),3)
        self.assertEqual(validate(a),a)
        self.rows[0]["roles"]=[];self.rows[1001]["roles"]=["P"];self.rows[1002]["roles"]=[]
        b=snapshot(self.fetch,"G","P","H","V")
        self.assertEqual(b,{"partners":["Ficticio1001"],"helpers":[],"voiceActors":[]})
    def test_failure_preserves_prior_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"rangos.json"
            old=snapshot(self.fetch,"G","P","H","V");write_atomic(p,old)
            def fail(_):raise RuntimeError("mock network")
            with self.assertRaises(RuntimeError):write_atomic(p,snapshot(fail,"G","P","H","V"))
            self.assertEqual(validate_file(p),old)
    def test_reject_extra_id_secret_and_invalid_names(self):
        trusted={"partners":[],"helpers":[],"voiceActors":[]}
        cases=[dict(trusted,id="123"),dict(trusted,partners=["1788888888888888888"]),dict(trusted,helpers=["private-token-fake"]),dict(trusted,voiceActors=[{"name":"X","id":"Y"}]),dict(trusted,voiceActors=["X\u202e"]),dict(trusted,partners=["x"]*501)]
        for c in cases:
            with self.assertRaises(Invalid):validate(c,("private-token-fake",))
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"rangos.json";p.write_text('{"partners":[],"partners":[],"helpers":[],"voiceActors":[]}')
            with self.assertRaises(Invalid):validate_file(p)
    def test_workflow_yaml_json_subset(self):
        w=json.loads((pathlib.Path(__file__).resolve().parents[1]/".github/workflows/rangos.yml").read_text(encoding="utf-8-sig"))
        self.assertEqual(w["on"]["schedule"],[{"cron":"3,13,23,33,43,53 * * * *"}])
        self.assertFalse(w["concurrency"]["cancel-in-progress"])
        snap=w["jobs"]["snapshot"];deploy=w["jobs"]["deploy"]
        self.assertEqual(snap["permissions"],{"contents":"read","pages":"read"})
        self.assertEqual(deploy["permissions"],{"pages":"write","id-token":"write"})
        self.assertEqual(deploy["needs"],"snapshot");self.assertEqual(deploy["if"],"${{ success() }}")
        tokenSteps=[s for s in snap["steps"] if "env" in s]
        self.assertEqual(len(tokenSteps),1);self.assertTrue(all(v.startswith("${{ secrets.") for v in tokenSteps[0]["env"].values()))
        self.assertIn("bridge.py --una-vez",tokenSteps[0]["run"]);self.assertIn("validate.py",tokenSteps[0]["run"])
        self.assertEqual(snap["steps"][-1]["with"],{"path":"_site","retention-days":1})
        self.assertNotIn("contents",deploy["permissions"])
if __name__=="__main__":unittest.main()
