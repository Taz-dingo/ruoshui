import unittest,copy,tempfile
from pathlib import Path
import numpy as np,cv2
from solve_case import solve
from reconstruct import manifest,write
import test_fit
class Contract(unittest.TestCase):
    def case(self):
        cams,obs,_=test_fit.Tests().fixture()
        return {'frame':'synthetic','source':'synthetic camera fixture','fit_views':['0','1'],'holdout_view':'2','max_holdout_px':5,'cameras':{v:{'R':R.tolist(),'t':t.tolist(),'K':K.tolist(),'D':D.tolist(),'size':[1280,960]} for v,(R,t,K,D) in cams.items()},'groups':[{'name':'roof','ids':list(range(len(obs))),'observations':obs}]}
    def test_fit_gate(self):
        c=self.case();r=solve(c);self.assertEqual(r['groups'][0]['shared']['status'],'candidate_only')
        c['groups'][0]['observations'][0]['2'][0]+=40;r=solve(c)
        self.assertEqual(r['groups'][0]['status'],'rejected')
    def test_no_holdout_leak(self):
        c=self.case();c['fit_views'].append('2')
        with self.assertRaisesRegex(ValueError,'distinct'):solve(c)
    def test_invalid_pixel(self):
        c=self.case();c['groups'][0]['observations'][0]['2']=[-1,0]
        with self.assertRaisesRegex(ValueError,'pixel'):solve(c)
    def test_manifest_scope_and_write_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'x.JPG').touch();(p/'x.RW2').touch()
            rows,missing=manifest([p,p/'missing']);self.assertEqual(len(rows),1);self.assertEqual(len(missing),1)
            f=p/'result.json';write(f,rows)
            with self.assertRaises(FileExistsError):write(f,[])
if __name__=='__main__':unittest.main()
