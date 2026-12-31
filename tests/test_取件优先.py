import unittest,os
from 批量取件 import 一张,账
from 凭证进度 import 原件库
from test_原件复核 import 桥
from pathlib import Path
from uuid import uuid4

@unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需要单独测试目录")
class 原件优先(unittest.TestCase):
    def test_预览中断不影响早先原件(self):
        d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        t=dict(组织="甲",账簿="主",期间="2026年3期",凭证类型="记",凭证号="00005",附件="关联附件",下载原件=True,起日="2026-03-05",止日="2026-03-05")
        def 读():return 原件库(d,t,"http://example.invalid/ierp/")
        s=桥()
        s.data={"示例.txt":b"hello"}
        ori=s.辅助动作
        def act(k,m,**kw):
            if m=="预览":
                raise 账.批次中断("SESSION_BUSY")
            return ori(k,m,**kw)
        s.辅助动作=act
        with self.assertRaises(账.批次中断):
            一张(s,读())
        self.assertEqual(len(读().文件),1)
