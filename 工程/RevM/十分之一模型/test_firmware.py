import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'firmware'))
from logic import Boat,Dock,drive

class Bench(unittest.TestCase):
    def test_mecanum(self):
        self.assertEqual(drive(80,0,0),(80,80,80,80))
        self.assertEqual(drive(0,80,0),(-80,80,80,-80))
        self.assertEqual(max(map(abs,drive(100,100,100))),100)
    def test_boat(self):
        b=Boat()
        self.assertFalse(b.command('L 25 0 0 0',True,False))
        self.assertTrue(b.command('ARM',True,False))
        self.assertTrue(b.command('L 25 0 0 30',True,False))
        self.assertFalse(b.command('W 99 99',True,False))
        self.assertFalse(b.armed)
        self.assertTrue(b.command('ARM',True,True))
        self.assertTrue(b.command('W 30 40',True,True))
        self.assertFalse(b.command('W 30 40',False,True))
        self.assertEqual(b.pumps,(0,0))
    def test_invalid_command(self):
        for cmd in ('L bad 0 0 0','W 101 0','STOP','W 0',''):
            b=Boat();b.command('ARM',True,True)
            self.assertFalse(b.command(cmd,True,True));self.assertFalse(b.armed)
    def test_dock(self):
        d=Dock()
        d.step(False,True,False,True,False,True)
        self.assertEqual(d.step(True,True,False,True,False,True),(1,0))
        self.assertEqual(d.step(False,False,True,True,False,True),(0,120))
        for _ in range(52):d.step(False,False,True,False,True,True)
        self.assertEqual(d.phase,'return_level')
        self.assertEqual(d.step(False,False,True,True,False,True),(-1,0))
        self.assertEqual(d.step(False,True,False,True,False,True),(0,0))
    def test_dock_fault(self):
        for bad in ((False,True,True,True,False,True),(False,True,False,True,False,False)):
            d=Dock();self.assertEqual(d.step(*bad),(0,None))
            self.assertEqual(d.step(False,True,False,True,False,True),(0,None))

if __name__=='__main__':unittest.main()
