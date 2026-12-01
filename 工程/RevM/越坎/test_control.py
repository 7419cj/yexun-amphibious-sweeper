import unittest
from control import Crossing

class BenchTest(unittest.TestCase):
    def test_sequence_and_obstacle(self):
        machine = Crossing()
        def tick(mm, **inputs):
            signals = dict(stopped=True, brush_stopped=True, path_clear=True)
            return machine.tick([mm]*4, **(signals | inputs))
        self.assertEqual(tick(0, request=True).phase,'stop')
        self.assertEqual(tick(0, brush_stopped=False).phase,'stop')
        self.assertEqual(tick(0).phase,'raise')
        self.assertEqual(tick(21).wheels_rad_s,(0,)*4)
        self.assertGreater(min(tick(40).wheels_rad_s),0)
        self.assertEqual(tick(40,path_clear=False).wheels_rad_s,(0,)*4)
        self.assertEqual(tick(40,rear_clear=True).phase,'brake')
        self.assertEqual(tick(40,stopped=False,rear_clear=True).phase,'brake')
        self.assertEqual(tick(40,rear_clear=True).phase,'lower')
        self.assertFalse(tick(0,rear_clear=True).sweep_enabled)
        self.assertTrue(tick(0).sweep_enabled)

    def test_timeout_and_skew(self):
        t = [0]
        machine = Crossing(lambda: t[0])
        machine.tick([0]*4,request=True)
        machine.tick([0]*4,stopped=True,brush_stopped=True)
        t[0] = 9
        self.assertEqual(machine.tick([10]*4).phase,'fault')
        self.assertEqual(machine.tick([40]*4).phase,'fault')
        self.assertEqual(Crossing().tick([5,5,3,0]).phase,'fault')

if __name__=='__main__':
    unittest.main()
