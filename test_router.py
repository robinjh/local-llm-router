import unittest
from router import *
class Tests(unittest.TestCase):
 def test_feature_no_oracle(self):self.assertEqual(features('a 2 b 17'),{'chars':8,'numbers':2})
 def test_wrong_not_observable(self):
  x={'task':'math','features':{'chars':1},'outcomes':{'small':{'status':'wrong'},'mid':{'status':'correct'},'large':{'status':'correct'}}};p={'kind':'fixed','index':0,'fallback':True};self.assertEqual(route(p,x),['small']);x['outcomes']['small']['status']='format_fail';self.assertEqual(route(p,x),['small','mid'])
 def test_split(self):
  rows=[{'task':'math','id':str(i)} for i in range(100)];a,b=split(rows);self.assertEqual((len(a),len(b)),(60,40));self.assertFalse(set(x['id'] for x in a)&set(x['id'] for x in b))
 def test_fallback_bounds(self):
  x={'task':'code','features':{},'outcomes':{'small':{'status':'length'},'mid':{'status':'format_fail'}}};self.assertEqual(route({'kind':'fixed','index':0,'fallback':True},x),['small','mid'])
if __name__=='__main__':unittest.main()
