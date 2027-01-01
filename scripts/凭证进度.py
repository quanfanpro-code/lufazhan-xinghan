"""按凭证保存原件和不可变事件。重跑不覆盖历史版本。"""
from hashlib import sha256
from pathlib import Path
from time import time_ns
from uuid import uuid4
import json
import re
from 关联附件 import 账


def 原件键(身份,内容):
    return tuple(身份),sha256(内容).hexdigest()


def 记录原件(进度,项):
    进度.mkdir(parents=True,exist_ok=True)
    p=进度/f"{time_ns()}_{uuid4().hex[:8]}.json"
    with p.open("x",encoding="utf8") as f:
        json.dump(项,f,ensure_ascii=False)
    if json.loads(p.read_text(encoding="utf8"))!=项:
        raise OSError("进度记录复核失败")


def 文件有效(p,摘要):
    try:
        return p.is_file() and sha256(p.read_bytes()).hexdigest()==摘要
    except OSError:
        return False


class 原件库:
    def __init__(self,根,任务,入口):
        self.根=Path(根).resolve()
        self.身份=账.凭证身份(入口,任务)
        self.任务=任务
        self.目录=self.根/".星瀚进度"/sha256(json.dumps(self.身份).encode()).hexdigest()
        if not self.目录.resolve().is_relative_to(self.根):
            raise ValueError("进度目录异常")
        self.文件={}
        self.损坏=set()
        self.缺件={}
        self.警告=[]
        self.上次={}
        self.来源={}
        self.整票={}
        for p in sorted(self.目录.glob("*.json")):
            try:
                e=json.loads(p.read_text(encoding="utf8"))
            except (ValueError,UnicodeError):
                self.警告.append("进度记录不完整 "+p.name)
                continue
            if self.身份!=e["身份"]:
                raise ValueError("进度与当前凭证不一致")
            if e["事件"]=="原件":
                x=e["记录"]
                path=self.根/x["文件"]
                h=x["摘要"]
                if path.resolve().parent!=self.目录 or not 文件有效(path,h):
                    self.损坏.add(h)
                    self.缺件[h]=x
                else:
                    self.文件[h]=x
                    self.损坏.discard(h)
            elif e["事件"]=="整票":
                x=e["记录"]
                self.整票[x["票号"]]=x
            elif e["事件"]=="结果":
                self.上次=e["记录"]
            elif e["事件"]=="核实":
                self.来源=e["记录"]
                if self.来源.get("新一轮"):
                    self.警告.clear()
                    self.缺件.clear()
                    self.文件.clear()
                    self.损坏.clear()
                    self.上次={}
            elif e["事件"]=="完成入库":
                keep=set(e["记录"])
                self.文件={h:x for h,x in self.文件.items() if h in keep}
                self.损坏.intersection_update(keep)

    def 登记整票(self,号,清单,文件):
        if not 文件 or len(清单)!=len(文件):
            return
        记录=dict(票号=号,清单=清单,主键=self.来源["主键"],日期=self.来源["日期"],
                文件=[{k:x[k] for k in ("文件","摘要")} for x in 文件])
        self.记("整票",记录)
        self.整票[号]=记录

    def 复用整票(self,号,清单):
        x=self.整票.get(号)
        if not x or not 清单 or x["清单"]!=清单 or len(x["文件"])!=len(清单):
            return []
        if any(x[k]!=self.来源.get(k) for k in ("主键","日期")):
            return []
        for f in x["文件"]:
            p=self.根/f["文件"]
            if p.resolve().parent!=self.目录 or not 文件有效(p,f["摘要"]):
                return []
        return [self.复用(dict(f,类别="发票",来源=号,原名=名 or 号+"_"+str(i)+Path(f["文件"]).suffix))
                for i,(名,f) in enumerate(zip(清单,x["文件"]),1)]

    def 从包恢复(self):
        from zipfile import ZipFile
        r=self.上次
        name=r.get("原件包")
        if not self.损坏 or not name or not self.来源:
            return
        p=self.根/name
        if not p.resolve().is_relative_to(self.根) or not 文件有效(p,r.get("成果",{}).get(name)):
            return
        try:
            with ZipFile(p) as z:
                for h in list(self.损坏):
                    x=self.缺件[h]
                    b=z.read(r["对应"][h])
                    if sha256(b).hexdigest()!=h:
                        continue
                    for a in x["来源组"]:
                        self.存(a["类别"],a["来源"],a["原名"],b,Path(x["文件"]).suffix,a.get("附件组"))
        except Exception:
            self.警告.append("未能从已取得的原件包恢复全部文件")

    def 开始(self,信息):
        if self.来源 and any(self.来源[k]!=信息[k] for k in ("主键","日期")):
            raise 账.批次中断("凭证主键或记账日期变化，旧资料保留，请使用独立输出位置")
        if not self.来源 and self.文件:
            raise 账.批次中断("历史资料缺少凭证主键，请另用新的输出目录")
        self.来源=dict(主键=信息["主键"],日期=信息["日期"],新一轮=True)
        self.记("核实",self.来源)
        self.文件={}

    def 复用(self,项):
        b=(self.根/项["文件"]).read_bytes()
        if sha256(b).hexdigest()!=项["摘要"]:
            raise ValueError("历史原件已变动")
        return self.存(项["类别"],项["来源"],项["原名"],b,Path(项["文件"]).suffix,项.get("附件组"))

    def 记(self,类型,记录):
        记录原件(self.目录,dict(事件=类型,身份=self.身份,范围=self.任务,记录=记录))

    def 存(self,类别,来源,名,b,后缀,附件组=None):
        if not b or not re.fullmatch(r"\.[a-zA-Z0-9]{1,12}",后缀):
            raise ValueError("原件内容或后缀异常")
        _,h=原件键(self.身份,b)
        a=dict(类别=类别,来源=str(来源),原名=名)
        if 附件组:
            a["附件组"]=附件组
        x=self.文件.get(h)
        if x is None:
            self.目录.mkdir(parents=True,exist_ok=True)
            p=self.目录/(h+后缀)
            if not 文件有效(p,h):
                if p.exists():
                    p=self.目录/(h+"_"+uuid4().hex[:8]+后缀)
                with p.open("xb") as f:
                    f.write(b)
                if not 文件有效(p,h):
                    raise OSError("保存后校验失败")
            x=dict(**a,文件=p.relative_to(self.根).as_posix(),大小=len(b),摘要=h,来源组=[])
            self.文件[h]=x
            self.损坏.discard(h)
        if a not in x["来源组"]:
            x["来源组"].append(a)
            self.记("原件",x)
        return x
