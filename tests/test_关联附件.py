"""检查文件校验、清单匹配和已有成果保护。"""
import sys
from io import BytesIO
from pathlib import Path
import unittest
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from 星瀚查账 import 校验任务, 验证影像原件


def 打包(内容):
    b=BytesIO()
    with ZipFile(b,"w") as z:
        for k,v in 内容.items():
            z.writestr(k,v)
    return b.getvalue()


class 原件测试(unittest.TestCase):
    def test_保留OFD(self):
        原件=打包({"OFD.xml":"<OFD><DocBody><DocRoot>Doc_0/Document.xml</DocRoot></DocBody></OFD>",
                 "Doc_0/Document.xml":'<Document><Pages><Page BaseLoc="Pages/Page_0/Content.xml"/></Pages></Document>',
                 "Doc_0/Pages/Page_0/Content.xml":"<Page/>"})
        self.assertEqual(验证影像原件(原件,允许办公文档=True),(".ofd",1))

    def test_拒绝伪文件(self):
        for 内容 in (b"<html>login</html>",打包({"OFD.xml":"<OFD/>"}),b""):
            with self.assertRaises(ValueError):
                验证影像原件(内容,允许办公文档=True)

    def test_关联附件按凭证定位(self):
        任务=dict(功能="凭证",组织="示例公司",账簿="主账簿",期间="2025年第03期",起日="2025-03-15",止日="2025-03-15",
                凭证类型="记",凭证号="00005",附件="关联附件",下载原件=True)
        self.assertEqual(校验任务(任务)["凭证号"],"00005")
        for k in ("账簿","组织","凭证类型","凭证号","期间"):
            with self.assertRaises(ValueError):
                校验任务({**任务,k:""})
