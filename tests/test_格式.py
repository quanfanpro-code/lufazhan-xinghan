import unittest
from 附件转换 import 转阅读版
class 测试(unittest.TestCase):
    def test_计划(self):
        from io import BytesIO
        from PIL import Image
        from pypdf import PdfReader
        b = BytesIO(); p = Image.new("RGB",(24,24))
        p.save(b,"TIFF",save_all=True,append_images=[p.copy()])
        pdf,原因 = 转阅读版("扫描.tif",b.getvalue())
        assert not 原因 and len(PdfReader(BytesIO(pdf)).pages)==2
    def test_票据(self):
        self.assertTrue(转阅读版("发票.xml",b'<EInvoice><InvoiceNumber>17</InvoiceNumber></EInvoice>')[0])
        for name,b in [("x.xml",b"<other/>"),("x.pdf",b"<html>"),("x.ofd",b"!")]:
            self.assertIsNone(转阅读版(name,b)[0])
