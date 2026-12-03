import unittest
from inflate import Inflate

class AirTest(unittest.TestCase):
    def setUp(self):
        self.air=Inflate()
    def run_ticks(self,n=1,wet=True,p=(0,0),d=(0,0),enable=True):
        for _ in range(n):out=self.air.tick(20,enable,wet,p,d)
        return out
    def test_entry(self):
        self.assertEqual(self.run_ticks(74),(0,0,0))
        self.assertEqual(self.run_ticks(wet=False),(0,0,0))
        self.assertEqual(self.run_ticks(75),(1,1,0))
        self.assertEqual(self.run_ticks(p=(1,0),d=(1,0)),(0,1,0))
        self.assertEqual(self.run_ticks(p=(1,1),d=(1,1)),(0,0,1))
        self.assertEqual(self.run_ticks(p=(0,1),d=(1,1)),(0,0,0))
        self.assertEqual(self.run_ticks(p=(1,1),d=(1,1)),(0,0,0))
    def test_blocked_fold(self):
        self.run_ticks(75)
        self.assertEqual(self.run_ticks(2250,p=(1,1),d=(0,1)),(0,0,0))
        self.assertEqual(self.air.phase,'fault')
    def test_dry_and_cutoff(self):
        self.assertEqual(self.run_ticks(100,wet=False),(0,0,0))
        self.run_ticks(75)
        self.assertEqual(self.run_ticks(enable=False),(0,0,0))
        self.assertEqual(self.run_ticks(),(0,0,0))
if __name__=='__main__':unittest.main()
