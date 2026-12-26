import unittest
from dispatcher import dispatch
class Tests(unittest.TestCase):
 def test_fallback_and_no_gold(self):
  def f(t,p):return {'finish_reason':'stop','raw':'invalid' if t=='small' else '#### 999'}
  result=dispatch({'kind':'fixed','index':0,'fallback':True},'math','test',f);self.assertEqual(result['attempts'],['small','mid']);self.assertEqual(result['outcome'],'accepted_format_only')
 def test_no_transport_replay(self):
  result=dispatch({'kind':'fixed','index':0,'fallback':True},'math','test',lambda t,p:{'transport_error':'timeout'});self.assertEqual(result['attempts'],['small']);self.assertEqual(result['outcome'],'transport_or_protocol_failure')
 def test_invalid_choice_rejected(self):
  result=dispatch({'kind':'fixed','index':0,'fallback':True},'code','test',lambda t,p:{'finish_reason':'stop','raw':'FINAL: E'});self.assertEqual(result['attempts'],['small','mid']);self.assertEqual(result['outcome'],'format_rejected')
if __name__=='__main__':unittest.main()
