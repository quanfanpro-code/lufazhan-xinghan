"""把用户提供的站点、凭证字号和清单共同条件转成固定任务。"""
from calendar import monthrange
from datetime import date
import json
import re
from urllib.parse import urlsplit


def 站点根地址(地址):
    u=urlsplit(地址.strip())
    if (u.scheme not in {"http","https"} or not u.hostname or
        not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]{1,5})?",u.netloc) or
        u.path not in ("/ierp","/ierp/","/ierp/index.html") or u.port==0):
        raise ValueError("请提供已确认的星瀚首页或业务根地址")
    端口=f":{u.port}" if u.port and u.port!={"http":80,"https":443}[u.scheme] else ""
    return f"{u.scheme}://{u.hostname}{端口}/ierp/"


def 确认站点(文件,地址,保存=False):
    原=站点根地址(文件.read_text(encoding="utf-8-sig")) if 文件.is_file() else ""
    新=站点根地址(地址) if 地址 else 原
    if not 新 or (原 and 原!=新):
        raise ValueError("未提供站点，或与已确认的本机站点不一致")
    if 保存 and not 原:
        with 文件.open("x",encoding="utf8") as f:
            f.write(新+"\n")
        if 文件.read_text(encoding="utf8").strip()!=新:
            raise ValueError("站点保存核对失败")
    return 新


def 日期范围(期间,记账日):
    if 记账日:
        d=date.fromisoformat(记账日).isoformat()
        return d,d
    match=re.fullmatch(r"([1-9][0-9]{3})年(?:第)?0*([1-9][0-9]?)期",期间 or "")
    if not match or int(match[2])>12:
        raise ValueError("请提供明确记账日期或普通月度会计期间")
    y,m=map(int,match.groups())
    return date(y,m,1).isoformat(),date(y,m,monthrange(y,m)[1]).isoformat()


def 共同条件(a):
    defaults=json.loads(a.默认.read_text(encoding="utf-8-sig")) if a.默认 else {}
    for k in ("组织","账簿","期间","记账日期","凭证类型"):
        v=getattr(a,k,None)
        if v:
            if defaults.get(k) and defaults[k]!=v:
                raise ValueError(k+"与默认文件冲突")
            defaults[k]=v
    return defaults


def 按字号取件(条件,字号组):
    from 星瀚抽凭清单 import 拆分字号
    起,止=日期范围(条件.get("期间"),条件.get("记账日期"))
    期间=条件.get("期间") or f"{起[:4]}年{int(起[5:7])}期"
    任务=[]
    for s in 字号组:
        if s.isdigit() and 条件.get("凭证类型"):
            字,号=条件["凭证类型"],s
        else:
            字,号=拆分字号(s)
        if 条件.get("凭证类型") and 字!=条件["凭证类型"]:
            raise ValueError("指定凭证类型和字号不一致")
        任务.append(dict(组织=条件.get("组织"),账簿=条件.get("账簿"),期间=期间,起日=起,止日=止,
                        功能="凭证",凭证类型=字,凭证号=号,附件="关联附件",下载原件=True))
    return 任务
