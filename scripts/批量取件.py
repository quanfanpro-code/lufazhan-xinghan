"""首张先归档，后续按组织和账簿集中取件。"""
import json,re,shutil,time
from pathlib import Path
from 关联附件 import 账
from 单据资料 import 独立资料
from 凭证进度 import 原件库
from 取件状态 import 统计
from 归档凭证附件 import 归档凭证


def 执行顺序(已定位编号):
    a=已定位编号
    return ([("取",a[0]),("整",a[0])]+[(动作,x) for 动作 in ("取","整") for x in a[1:]]) if a else []


def 重试(f,等待=1):
    for i in range(4):
        try:
            return f()
        except (ValueError,OSError) as e:
            if re.search(r"登录|失效|SESSION_BUSY|断开|未授权|无权限",str(e)):
                raise 账.批次中断(str(e)) from e
            if i==3 or not (isinstance(e,(TimeoutError,ConnectionError)) or re.search(r"超时|timeout|502|503|504|连接重置",str(e),re.I)):
                raise
            time.sleep(等待*(i+1))


def 一张(浏览,库):
    浏览.存原件=库.存
    浏览.登记整票=库.登记整票
    浏览.复用整票=库.复用整票
    浏览.核实入库=库.开始
    浏览.复用=库.复用
    缓存=list(库.文件.values())
    浏览.历史打印=[{**f,**a} for f in 缓存 for a in f["来源组"] if a["类别"] in ("凭证","单据")]
    from 断点恢复 import 固定标识
    浏览.历史网页={}
    if not getattr(浏览,"指定补查",False):
        for x in 库.上次.get("明细",{}).get("分项",[]):
            if x["类别"] in ("凭证","单据") and 固定标识(x) in ("无打印权限","无预览入口"):
                浏览.历史网页[x["来源"]]=x
    浏览.已定位=None
    旧={}
    for f in 缓存:
        for a in f["来源组"]:
            if a["类别"]=="附件":
                旧.setdefault(a["来源"],[]).append({**f,**a})
    t=库.任务
    r=重试(lambda:账.执行一项(浏览,t,库.目录,旧))
    if not r.get("关联信息"):
        raise ValueError("未核实凭证和关联清单")
    info=r["关联信息"]
    if r.get("定位日期"):
        t=dict(t,起日=r["定位日期"],止日=r["定位日期"])
    if 库.来源 and (库.来源["主键"]!=info["主键"] or 库.来源["日期"]!=info["日期"]):
        raise 账.批次中断("凭证主键或记账日期发生变化，旧资料保留，请使用独立输出位置")
    if any("归属、权限" in x for x in info["缺口"]):
        info["分项"].append(dict(类别="附件",状态="未下载完整",原因="附件归属、权限或状态未确认"))

    for 类 in ["回单","发票"]:
        try:
            old=库.上次.get("明细",{}).get("分项",[])
            已核=next((x for x in old if x["类别"]==类 and x["状态"] in ("已取得","明确不存在")),None)
            if 类=="回单" and not getattr(浏览,"指定补查",False):
                已核=已核 or next((x for x in old if x["类别"]==类 and 固定标识(x)=="无归档"),None)
            if 类=="发票" and 已核:
                单组=[info["凭证"],*info["源单组"]]
                预期={no for d in 单组 for no in d.get("发票号码",[])}
                if 预期-set(已核.get("实收票号",[])):
                    已核=None
            if 已核 and not 库.损坏:
                候选=[{**f,**a} for f in 缓存 for a in f["来源组"] if a["类别"]==类]
                if len(候选)==已核.get("已取",0):
                    for f in 候选:
                        库.复用(f)
                    项=已核
                else:
                    项=重试(lambda:独立资料(浏览,t,库.目录,类))
            else:
                项=重试(lambda:独立资料(浏览,t,库.目录,类))
        except 账.批次中断:
            raise
        except (ValueError,OSError,KeyError) as e:
            项=dict(类别=类,状态="待核实",原因=账.脱敏文本(str(e))[:150])
        if 类=="发票":
            项=dict(项,实收票号=list({a["来源"] for x in 库.文件.values() for a in x["来源组"] if a["类别"]=="发票"}))
        info["分项"].append(项)
    库.记("完成入库",list(库.文件))
    return 统计(info)


def 调度(队列,取,整):
    待整=[]
    未取=list(队列)
    首张=True
    try:
        while 未取:
            k=未取.pop(0)
            if not 取(k):
                continue
            if 首张:
                整(k)
                首张=False
                未取.sort(key=lambda x:(x.get("组织"),x.get("账簿")))
            else:
                待整.append(k)
    finally:
        for k in 待整:
            整(k)


def 核对目录(根,队列):
    已有={}
    for folder in (根/".星瀚进度").glob("*"):
        if not folder.is_dir():
            continue
        for p in sorted(folder.glob("*.json")):
            try:
                t=json.loads(p.read_text(encoding="utf8"))["范围"]
                已有[账.凭证归档目录(根,t)]=t["账簿"]
                break
            except (ValueError,KeyError):
                continue
    多账簿=len({t["账簿"] for t in 队列})>1
    for t in 队列:
        路径=账.凭证归档目录(根,t)
        if 多账簿 or (路径 in 已有 and 已有[路径]!=t["账簿"]):
            t["文件名含账簿"]=True


def 运行批次(a,队列,映射):
    根=a.输出目录.resolve()
    if not a.仅整理:
        核对目录(根,队列)
    def key(t):
        return tuple(账.凭证身份(a.入口,t))
    唯一={}
    for x in 队列:
        k=key(x)
        if k in 唯一 and 唯一[k]!=x:
            raise ValueError("同一凭证给出了不同的日期或状态，请核对")
        唯一[k]=x
    队列=list(唯一.values())
    编号=set(getattr(a,"补查凭证",None) or [])
    for 号 in 编号:
        if sum(t["凭证号"]==号 for t in 队列)!=1:
            raise ValueError("补查凭证号不存在或跨组织、账簿、期间、凭证字重号，请提供可唯一识别的清单")
    指定={key(t) for t in 队列 if t["凭证号"] in 编号}
    for n in getattr(a,"补查行",None) or []:
        命中=[key(t) for t in (映射 or {}).values() if n in t["行号"]]
        if len(命中)!=1 or 命中[0] not in 唯一:
            raise ValueError(f"原工作表第{n}行不能唯一对应当前任务")
        指定.add(命中[0])
    if a.抽凭清单 and not getattr(a,"仅核验",False):
        from hashlib import sha256
        digest=sha256(a.抽凭清单.read_bytes()).hexdigest()
        if getattr(a,"原清单摘要",digest)!=digest:
            raise ValueError("清单内容已变化，停止处理")
        a.原清单摘要=digest
    if getattr(a,"仅打包",False):
        from 交付打包 import 打包
        print("交付包 "+str(打包(a,唯一,映射)))
        return 0
    if getattr(a,"仅核验",False):
        from 断点恢复 import 本地核验
        失败=False
        for t in 队列:
            if 指定 and key(t) not in 指定:
                continue
            库=原件库(根,t,a.入口)
            状态=本地核验(库)
            print(json.dumps(dict(凭证=库.身份[1:],本地核验=状态,文件数=len(库.文件),
                下载状态=库.上次.get("下载状态"),合并状态=库.上次.get("合并状态")),ensure_ascii=False))
            失败|=not 状态.startswith("校验通过")
        return int(失败)
    结果={k:dict(范围=t,下载状态="未执行",合并状态="未执行",异常=[]) for k,t in 唯一.items()}
    if not a.仅整理:
        from time import time_ns
        位置=根/".星瀚进度"
        位置.mkdir(exist_ok=True)
        if not 位置.resolve().is_relative_to(根):
            raise ValueError("进度目录归属不符")
        with (位置/f"批次{time_ns()}.json").open("x",encoding="utf8") as f:
            json.dump(dict(入口=a.入口,任务=队列,行映射=映射,原清单=str(a.抽凭清单.resolve()) if a.抽凭清单 else "",原清单摘要=getattr(a,"原清单摘要",None),补查凭证=sorted(编号),补查行=getattr(a,"补查行",None)),f,ensure_ascii=False)
    if 指定:
        from 断点恢复 import 核验归档
        # 未点名的凭证只回显旧结果，不打开页面、不改动它的进度或归档。
        for t in 队列:
            if key(t) not in 指定:
                库=原件库(根,t,a.入口)
                if 库.上次.get("范围")==t and not (库.损坏 or 库.警告):
                    结果[key(t)].update(库.上次)
                    if not 核验归档(库):
                        结果[key(t)].update(合并状态="待核实",异常=[*库.上次["异常"],"本次未选中，本地归档未通过校验"])
                        for field in ("阅读件","目录","原件包"):
                            结果[key(t)].pop(field,None)
                else:
                    结果[key(t)]["异常"]=["本次未选中，未找到可沿用的本地结果"]
        队列=[t for t in 队列 if key(t) in 指定]
    库组={}
    浏览=None
    def 报告(t):
        r=结果[key(t)]
        库组[key(t)].记("结果",r)
        print(json.dumps({k:v for k,v in r.items() if k not in ("明细","成果","对应","覆盖")},ensure_ascii=False),flush=True)
    def 取(t):
        nonlocal 浏览
        k=key(t)
        库=库组[k]=原件库(根,t,a.入口)
        if shutil.disk_usage(根).free<16*1024**2:
            raise 账.批次中断("剩余磁盘空间不足")
        try:
            from 断点恢复 import 恢复
            动作=恢复(库,a.仅整理,补查=bool(指定) and not getattr(a,"续跑",False))
            if 动作=="缺失":
                结果[k].update(下载状态="未下载完整",异常=["本地缺少已核验原件，需联网补取"])
                print("本地原件缺失 "+t["凭证号"],flush=True)
                return False
            if 动作!="补取":
                结果[k].update(库.上次 or dict(下载状态="待核实",异常=["中断前仅取得部分原件"]))
                if 动作=="跳过":
                    print("校验通过，跳过 "+t["凭证号"],flush=True)
                    return False
                for field in ("阅读件","目录","原件包","成果","覆盖","对应","页数","未合并"):
                    结果[k].pop(field,None)
                return True
            if 浏览 is None:
                浏览=账.会话(a.入口,a.配置)
                if a.借用会话:
                    浏览.借用(a.借用会话,a.借用标签)
                else:
                    浏览.批量=True
                    浏览.固定批量配置()
            浏览.指定补查=bool(指定) and not getattr(a,"续跑",False)
            结果[k].update(一张(浏览,库))
            报告(t)
            return True
        except (账.批次中断,账.浏览器通信异常) as e:
            # 当前凭证已经开始处理。只标记回填状态，保留断点记录供下次核对。
            说明=账.脱敏文本(str(e))[:220]
            if 库.文件:
                说明+=f"。本地已核验 {len(库.文件)} 份不同文件，可继续取件"
            结果[k].update(下载状态="未下载完整",异常=[说明])
            raise
        except (ValueError,OSError,KeyError) as e:
            结果[k].update(下载状态="未找到凭证" if "未找到凭证" in str(e) else "待核实",异常=[账.脱敏文本(str(e))[:160]])
            报告(t)
            return False
    def 整(t):
        k=key(t)
        库=库组[k]
        r=结果[k]
        try:
            if 库.文件:
                r.update(归档凭证(t,list(库.文件.values()),根,库.目录,r["异常"]))
            else:
                r["合并状态"]="未合并"
        except (OSError,ValueError) as e:
            r.update(合并状态="不完整")
            r["异常"].append(账.脱敏文本(str(e))[:160])
        报告(t)
    中断=""
    try:
        调度(队列,取,整)
    except (OSError,ValueError) as e:
        中断=账.脱敏文本(str(e))[:220]
    finally:
        if 浏览:
            try:
                浏览.关闭()
            except (OSError,ValueError) as e:
                中断+=" "+账.脱敏文本(str(e))[:200]
    if 中断:
        print("暂停或清理异常 "+中断,flush=True)
        for r in 结果.values():
            if r["下载状态"]=="未执行":
                r["异常"]=[中断]
    from 星瀚抽凭清单 import 需要清单,回填抽凭清单
    if 需要清单(a.抽凭清单,len(结果)):
        if a.抽凭清单 and sha256(a.抽凭清单.read_bytes()).hexdigest()!=a.原清单摘要:
            raise ValueError("取件期间原清单变化，保留进度，拒绝错行回填")
        p=回填抽凭清单(a.抽凭清单,映射,根,入口=a.入口,结果=结果)
        print("下载清单 "+str(p),flush=True)
    return 1 if 中断 or any(r["下载状态"] not in ("已下载完整","无关联资料") or r["合并状态"]!="完整" for r in 结果.values()) else 0
