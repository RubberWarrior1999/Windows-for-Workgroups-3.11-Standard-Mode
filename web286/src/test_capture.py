import unittest
from check_http import reassemble

class Acknowledgements(unittest.TestCase):
    def setUp(self):
        self.flow = [
            (0,10,0,2,b''), (1,20,11,18,b''), (0,11,21,16,b''),
            (1,21,11,24,b'ab'), (1,23,11,24,b'cd'),
            (0,11,23,16,b''), (0,11,25,16,b''),
            (1,25,11,17,b''), (0,11,26,17,b''), (1,26,12,16,b'')]

    def test_two_outstanding(self):
        self.assertEqual(reassemble(self.flow), (b'', b'abcd'))

    def test_invalid_ack(self):
        for index, bad in [(5,26), (6,21), (9,11), (8,25)]:
            changed = self.flow.copy()
            s,n,a,f,b = changed[index]
            changed[index] = s,n,bad,f,b
            with self.assertRaises(AssertionError):
                reassemble(changed)
