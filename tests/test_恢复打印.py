import unittest,os
from unittest.mock import patch
from test_原件复核 import 桥
from 批量取件 import 一张
from 附件转换 import 文字页
from 凭证进度 import 原件库
from pathlib import Path
from uuid import uuid4


@unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需要单独测试目录")
class 恢复打印(unittest.TestCase):
    def test_打印不重取(self):
        d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        t=dict(组织="甲",账簿="主",期间="2026年3期",凭证类型="记",凭证号="00005",附件="关联附件",下载原件=True,起日="2026-03-05",止日="2026-03-05")
        def 读():return 原件库(d,t,"http://example.invalid/ierp/")
        s=桥()
        s.data={}
        ori=s.辅助动作
        calls=[]
        def act(k,m,**kw):
            if m=="预览":
                calls.append(1)
                return dict(大小=5,已覆盖节点=[])
            return ori(k,m,**kw)
        s.辅助动作=act
        with patch("审批打印.收包",return_value=文字页("示例",["样本"])):
            k=读()
            r=一张(s,k)
            k.记("结果",dict(r,范围=t))
            一张(s,读())
        self.assertEqual(len(calls),2)
        self.assertEqual(len(读().文件),1)
