import unittest,base64
from server import validate
class TestField(unittest.TestCase):
    def data(self): return {"country":"PAN","question":"¿Qué ave es?","jpeg":base64.b64encode(b"\xff\xd8\xff\xd9").decode()}
    def test_panama(self): self.assertEqual(validate(self.data())["country"],"Panamá")
    def test_reject_bad_image(self):
        with self.assertRaises(ValueError): validate({**self.data(),"jpeg":"wrong"})
    def test_reject_bad_country(self):
        with self.assertRaises(ValueError): validate({**self.data(),"country":"US"})

    def test_long_context(self):
        q="a"*1200; territory="b"*1000
        result=validate({**self.data(),"question":q,"territory":territory})
        self.assertEqual(result["question"],q)
        self.assertEqual(result["territory"],territory)

    def test_image_above_old_transport_limit(self):
        raw=b"\xff\xd8\xff"+b"x"*5_000_000+b"\xff\xd9"
        encoded=base64.b64encode(raw).decode()
        self.assertGreater(len(encoded),6_000_000)
        self.assertEqual(validate({**self.data(),"jpeg":encoded})["jpeg"],encoded)
