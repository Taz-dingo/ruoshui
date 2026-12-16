import unittest
import numpy as np,cv2
from fit_plane import fit
class Tests(unittest.TestCase):
 def fixture(self):
  K=np.array([[900.,0,640],[0,900,480],[0,0,1]])
  X=np.array([[-1.,-.5,8],[1,-.5,8],[1,.5,8],[-1,.5,8]])
  cams={str(i):(np.eye(3),np.array(t,float),K,np.zeros(4)) for i,t in enumerate([[-2,0,0],[2,0,0],[0,-2,0]])}
  pix={n:cv2.projectPoints(X,np.zeros(3),t,K,D)[0].reshape(-1,2) for n,(R,t,K,D) in cams.items()}
  obs=[{n:a[i].tolist() for n,a in pix.items()} for i in range(len(X))]
  return cams,obs,X
 def test_exact(self):
  c,o,X=self.fixture()
  for shared in [True,False]:
   P,err,_=fit(c,o,['0','1'],shared)
   np.testing.assert_allclose(P,X,atol=1e-7)
   self.assertLess(max(err(['2'])),1e-6)
 def test_bad_heldout(self):
  c,o,X=self.fixture();o[0]['2'][0]+=40
  P,err,_=fit(c,o,['0','1'],True)
  self.assertGreater(max(err(['2'])),39)
  np.testing.assert_allclose(P,X,atol=1e-7)
 def test_degenerate(self):
  c,o,X=self.fixture();c['1']=c['0']
  for x in o:x['1']=x['0']
  with self.assertRaisesRegex(ValueError,'ill-conditioned'):fit(c,o,['0','1'],True)
if __name__=='__main__':unittest.main(verbosity=2)
