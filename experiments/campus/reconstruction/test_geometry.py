import copy,json,unittest
from pathlib import Path
import numpy as np
from geometry import fit_pose,triangulate,project
p=Path(__file__).resolve().parent
K={"K":[[800,0,640],[0,800,480],[0,0,1]],"D":[0,0,0,0],"size":[1280,960]}
def synthetic_pose():
 rng=np.random.default_rng(42);X=rng.uniform([-2,-1.6,4],[2,1.6,8],(40,3));R=np.eye(3);t=np.array([.15,-.1,.3]);uv,_=project(X,R,t,np.array(K["K"],float),np.zeros(4))
 return {"frame":"synthetic","source":"synthetic controls","camera":K,"observations":[{"id":str(i),"role":"fit" if i<28 else "holdout","xyz":x.tolist(),"uv":u.tolist()} for i,(x,u) in enumerate(zip(X,uv))]}
def synthetic_tri():
 X=np.array([.1,.15,5.]);rows=[]
 for i,t in enumerate([[-1,0,0],[1,0,0],[0,.8,0]]):
  uv,_=project(X,np.eye(3),np.array(t),np.array(K["K"],float),np.zeros(4))
  rows.append({"id":str(i),"role":"fit" if i<2 else "holdout","camera":{**K,"R":np.eye(3).tolist(),"t":t},"uv":uv[0].tolist()})
 return {"frame":"synthetic","source":"synthetic cameras","observations":rows}
class Tests(unittest.TestCase):
 def test_pose_exact(self):
  r=fit_pose(synthetic_pose());self.assertEqual(r["status"],"projection_gate_pass");self.assertLess(r["holdout"]["rms_px"],1e-5);np.testing.assert_allclose(r["t"],[.15,-.1,.3],atol=1e-6)
 def test_pose_holdout_error(self):
  c=synthetic_pose()
  for o in c["observations"]:
   if o["role"]=="holdout":o["uv"][0]+=35
  r=fit_pose(c);self.assertEqual(r["status"],"review_required");self.assertIn("holdout_p90_exceeded",r["flags"])
 def test_pose_missing_holdout(self):
  c=synthetic_pose();c["observations"]=[x for x in c["observations"] if x["role"]=="fit"]
  with self.assertRaisesRegex(ValueError,"held-out"):fit_pose(c)
 def test_pose_duplicate(self):
  c=synthetic_pose();c["observations"][1]["id"]=c["observations"][0]["id"]
  with self.assertRaisesRegex(ValueError,"duplicate"):fit_pose(c)
 def test_tri_exact(self):
  r=triangulate(synthetic_tri());self.assertEqual(r["status"],"projection_gate_pass");np.testing.assert_allclose(r["xyz"],[.1,.15,5],atol=1e-8)
 def test_tri_weak_baseline(self):
  c=synthetic_tri();c["observations"][1]["camera"]=copy.deepcopy(c["observations"][0]["camera"]);c["observations"][1]["uv"]=c["observations"][0]["uv"]
  with self.assertRaisesRegex(ValueError,"weak ray"):triangulate(c)
 def test_tri_holdout_bad(self):
  c=synthetic_tri();c["observations"][-1]["uv"][0]+=40
  self.assertEqual(triangulate(c)["status"],"review_required")

if __name__=="__main__":unittest.main(verbosity=2)
