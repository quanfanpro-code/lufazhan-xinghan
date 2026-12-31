"""检验下载包边界、数量和凭证归属。"""
import sys, unittest
from pathlib import Path
from io import BytesIO
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from test_关联附件 import 打包
from 关联附件 import 解包, 核对文件组


class 取件测试(unittest.TestCase):
    def setUp(self):
        b=BytesIO()
        Image.new("RGB",(2,2)).save(b,"PNG")
        self.png=b.getvalue()

    def test_同名不同目录及顺序(self):
        包=打包({"资料/扫描件.png":self.png,"资料二/扫描件.png":self.png})
        self.assertEqual([e[0] for e in 解包(包)],["资料/扫描件.png","资料二/扫描件.png"])

    def test_拒绝错误文件(self):
        for b in [b"<html>login</html>",打包({"../错.png":self.png}),打包({"x.png":b"bad"}),打包({})]:
            with self.assertRaises(ValueError):
                解包(b)

    def test_附件计数独立(self):
        a=[("甲.pdf",9),("乙.docx",8)]
        self.assertTrue(核对文件组(a,a[::-1]))
        self.assertFalse(核对文件组(a,[a[0],a[0]]))
        self.assertFalse(核对文件组(a,[("甲.pdf",8),a[1]]))
        self.assertFalse(核对文件组(None,[]))
