import unittest
from io import BytesIO
from openpyxl import Workbook
from datetime import datetime
from 星瀚原生序时账 import 校验原生工作簿


class 原生核对(unittest.TestCase):
    def test_账簿及数量(self):
        w=Workbook()
        w.active.append(["核算组织","账簿类型","期间","记账日期","凭证类型","凭证号","状态","借方金额","贷方金额","制单人","来源系统","是否过账"])
        w.active.append(["甲","主","2026年3期",datetime(2026,3,1),"记","00005","已审核",123,0,"示例","总账","是"])
        buf=BytesIO()
        w.save(buf)
        b=buf.getvalue()
        t=dict(组织="甲",账簿="主",起日="2026-03-01",止日="2026-04-30")
        校验原生工作簿(b,t,1)
        for task,n in [(t,2),(dict(t,组织="乙"),1),(dict(t,账簿="副"),1),(dict(t,起日="2026-04-01"),1)]:
            with self.assertRaises(ValueError):
                校验原生工作簿(b,task,n)
