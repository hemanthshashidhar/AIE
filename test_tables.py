import unittest
from unittest.mock import patch, Mock
from tables import query
from engine import solve


CSV = 'City,Team,Pay\nBengaluru,"A, B",100.10\nMysuru,C,200.20\nBengaluru,C,300.30\n'


class Tables(unittest.TestCase):
    def test_filter(self):
        a,detail = query("What is the average pay where city = bengaluru?", CSV)
        self.assertEqual(a,"200.2")
        self.assertIn("2 of 3",detail)
        self.assertEqual(query("count rows where team = A, B", CSV)[0],"1")

    def test_group(self):
        self.assertEqual(query("total pay by city where pay >= 150", CSV)[0],
                         "Bengaluru · 300.3\nMysuru · 200.2")

    def test_decimal(self):
        for op,value in [("min","100.1"),("max","300.3"),("median","200.2"),("sum","600.6")]:
            self.assertEqual(query(op+" Pay",CSV)[0],value)
        self.assertEqual(query("median pay where team = C",CSV)[0],"250.25")
        self.assertEqual(query("average x","x\n0\n0\n1")[0],"0.333333")

    def test_blank(self):
        data='x,y\n,1\n2,3'
        self.assertEqual(query("count x",data)[0],"1")
        self.assertEqual(query("count rows",data)[0],"2")
        with self.assertRaises(ValueError):
            query("sum x",data)

    def test_reject(self):
        for data in ["", "x,X\n1,2", "x\n=1+1", "x\nNaN", "x\n1,2", "x\n"+"1\n"*10001]:
            with self.assertRaises(ValueError):
                query("sum x",data)
        for prompt in ["sum missing","count rows where city == 1","sum pay where pay < 0"]:
            with self.assertRaises(ValueError):
                query(prompt,CSV)

    @patch("engine.research")
    def test_local_even_on_error(self, external):
        s=Mock()
        for data in (CSV,"", "oops"):
            r=solve("sum pay",table=data,session=s,web=True,compare=True,review=True)
            self.assertEqual(r["calls"],0)
        s.ask.assert_not_called()
        external.assert_not_called()
