import unittest
from 关联附件 import 原格式
from 单据资料 import 发票原件
from test_关联附件 import 打包
from 批量取件 import 重试,账
from base64 import b64encode

class 异常(unittest.TestCase):
    def test_票面(self):
        class B:
            def 等待辅助(self,*a,**kw):return dict(模式='rim',票号=['111'],数量=1,大小=len(self.b))
            def 辅助动作(self,*a,**kw):return dict(内容=b64encode(self.b))
            def 存原件(self,*a):return a
        s=B()
        for b in [b"\xef\xbb\xbf<html/>",b'<?xml version="1.0"?><html/>',b"<error>server</error>",b"<EInvoice><InvoiceNumber>112</InvoiceNumber></EInvoice>"]:
            s.b=b
            self.assertTrue(self.rejected(s))
    def rejected(self,s):
        try:return not 发票原件(s,None)
        except ValueError:return True
    def test_加密包(self):
        x=bytearray(打包({"资料":b"abc"}))
        x[6]|=1
        x[x.index(b"PK\x01\x02")+8]|=1
        self.assertEqual(原格式("资料.zip",bytes(x))[0],".zip")
    def test_短暂中断(self):
        calls=[]
        def f():
            calls.append(1)
            if len(calls)<4:raise 账.批次中断("查询接口返回异常状态 503")
            return len(calls)
        self.assertEqual(重试(f,0),4)
