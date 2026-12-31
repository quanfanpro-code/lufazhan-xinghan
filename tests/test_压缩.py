import unittest
from 展开压缩 import 展开附件
class 测试(unittest.TestCase):
    def test_计划(self):
        from io import BytesIO
        from zipfile import ZipFile
        b = BytesIO()
        with ZipFile(b,"w") as z: z.writestr("../越界.pdf", b"x")
        成员,异常 = 展开附件("原始.zip", b.getvalue())
        assert not 成员 and 异常
    def test_嵌套(self):
        from test_关联附件 import 打包
        b=打包({"内.zip":打包({"文档.pdf":b"abc"}),"a.txt":b"d"})
        项,错=展开附件("外.zip",b)
        self.assertFalse(错)
        self.assertEqual(len(项),2)
