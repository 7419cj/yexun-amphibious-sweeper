"""PDO decoding and hard-fault contract tests with no connected hardware."""
import struct
import unittest
from ethercat_run import analog_layout,positions,pack,bits

class FakeTerminal:
    def sdo_read(self,index,sub):
        if index==0x1c13:return (4 if not sub else 0x1a00+sub-1).to_bytes(2,'little')
        n=index-0x1a00
        entries=[(1,1),(2,1),(0,4),(7,1),(0,7),(15,1),(0,1),(17,16)]
        if sub==0:return bytes([len(entries)])
        key,size=entries[sub-1]
        return (((0x6000+n*16 if key else 0)<<16)+(key<<8)+size).to_bytes(4,'little')

class ProcessImage(unittest.TestCase):
    def test_lost_feedback(self):
        from math import isnan
        layout=analog_layout(FakeTerminal())
        raw=struct.pack('<8H',0,0,0,16384,64,21840,0x4000,32760)
        a,b,c,d=positions(raw,layout)
        self.assertEqual(a,0);self.assertAlmostEqual(b,22,places=2)
        self.assertTrue(isnan(c) and isnan(d))
    def test_channel_order(self):
        for n in range(8):
            self.assertEqual(pack(bits(1<<n)),bytes([1<<n]))

if __name__=='__main__':unittest.main()
