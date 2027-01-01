"""分别核实发票、银行回单。失败原因和成功件同时保留。"""
from pathlib import Path
from uuid import uuid4
from 关联附件 import 账, 原格式


def 资料状态(应取,已取,受限=False):
    if 应取 is not None and 已取<应取:
        return "未下载完整"
    if 受限 or 应取!=已取:
        return "待核实"
    return "已取得" if 已取 else "明确不存在"


def 发票原件(浏览,目录,失败=None):
    info=浏览.等待辅助("发票票面","读取发票清单")
    记录=[]
    for 号 in info["票号"]:
        清单=info.get("文件清单",{}).get(号)
        if 清单 and hasattr(浏览,"复用整票"):
            旧=浏览.复用整票(号,清单)
            if 旧:
                记录.extend(旧)
                continue
        本票开始=len(记录)
        失败前=len(失败 or [])
        try:
            if info.get("模式")=="rim":
                i=0
                while True:
                    f=浏览.等待辅助("发票票面","下载报账票面",票号=号,文件序号=i,超时=65)
                    b=b"".join(账.读取票面分片(浏览,f["大小"]))
                    if len(b)!=f["大小"] or not 0<=i<f["数量"]<=500:
                        raise ValueError("票面数量或长度不符")
                    if b.lstrip(b"\xef\xbb\xbf \r\n\t").startswith(b"<"):
                        from xml.etree.ElementTree import fromstring
                        root=fromstring(b)
                        if root.tag.split("}")[-1].casefold() in {"html","error","errors","exception","fault"}:
                            raise ValueError("发票返回错误页面")
                        号码=[str(e.text).strip() for e in root.iter() if e.tag.split("}")[-1].casefold() in
                              {"invoicenumber","invoiceno","einvoicenumber","fphm","发票号码","数电票号码"} and e.text]
                        if 号码 and set(号码)!={str(号)}:
                            raise ValueError("XML 发票号不符")
                        if not 号码 and 失败 is not None:
                            失败.append(str(号)+" XML 票号待核实")
                        ext=".xml"
                        原格式("票面.xml",b)
                    else:
                        ext,_=账.验证影像原件(b,允许办公文档=True)
                        if ext not in {".pdf",".ofd",".png",".jpg",".tif",".bmp",".gif",".webp"}:
                            raise ValueError("未核实的票面格式")
                    i+=1
                    记录.append(浏览.存原件("发票",号,f.get("原名") or f"{号}_{i}{ext}",b,ext))
                    if i==f["数量"]:
                        if 清单 and len(失败 or [])==失败前 and hasattr(浏览,"登记整票"):
                            浏览.登记整票(号,清单,记录[本票开始:])
                        break
            else:
                url=浏览.等待辅助("发票票面","打开票面",票号=号)["地址"]
                dest=目录/uuid4().hex
                dest.mkdir(parents=True)
                p=账.读取票面文件(浏览,url,dest)
                b=p.read_bytes()
                ext,_=原格式(p.name,b)
                记录.append(浏览.存原件("发票",号,号+ext,b,ext))
        except (ValueError,OSError,SyntaxError,KeyError) as e:
            if isinstance(e,账.批次中断) or 失败 is None:
                raise
            失败.append(str(号)+" "+账.脱敏文本(str(e))[:140])
        finally:
            浏览.等待辅助("发票票面","关闭票面")
    return 记录


def 独立资料(浏览,任务,目录,类别):
    if getattr(浏览,"现有",False):
        return dict(类别=类别,状态="待核实",原因="只读借用页未打开独立窗口")
    t=dict(任务,附件=类别)
    失败=[]
    if 类别=="发票":
        浏览.等待("附件选中",任务=t,标识="gl_voucher",类别="列表")
        文件=发票原件(浏览,目录,失败)
    else:
        r=账.执行一项(浏览,t,目录/uuid4().hex,{})
        文件=[]
        if r.get("停批"):
            raise 账.批次中断(r["停批"])
        for item in r.get("原件清单",[]):
            if not item.get("文件"):
                失败.append(item.get("失败","回单原件未取到"))
                continue
            p=Path(item["文件"])
            文件.append(浏览.存原件("回单",item.get("条目") or item["编号"],item.get("原名") or p.name,p.read_bytes(),".pdf"))
        if not 文件 and not 失败 and "清单没有银行回单" not in r.get("专用结果",""):
            return dict(类别=类别,状态="待核实",原因=r.get("专用结果","回单清单未核实"),固定标识=r.get("固定标识",""))
    if 失败 and all("XML 票号待核实" in x for x in 失败):
        return dict(类别=类别,状态="待核实",已取=len(文件),原因="、".join(失败))
    n=len(文件)+len(失败)
    return dict(类别=类别,状态=资料状态(n,len(文件)),已取=len(文件),失败数=len(失败),原因="、".join(失败))
