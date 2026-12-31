"""只保存验证过的系统 PDF。审批信息由系统结构化数据生成。"""
from 关联附件 import 账, 收包


def 待补节点(节点号,已覆盖):
    return None if 已覆盖 is None else [x for x in 节点号 if x not in 已覆盖]


def 打印和审批(浏览,批号,单,信息):
    from 附件转换 import 文字页
    来源=单["类型"]+"_"+单["单号"]
    参数=dict(批号=批号,索引=单["索引"],单号=单["单号"])
    类别="凭证" if 单["凭证"] else "单据"
    def 发出(动作):
        from 批量取件 import 重试
        return 重试(lambda:浏览.辅助动作("单据打印",动作,超时=65,**参数))
    def 留痕(类,状态,原因=""):
        信息["分项"].append(dict(来源=来源,类别=类,状态=状态,原因=原因))
    覆盖=set()
    try:
        key=[单.get("表单"),单.get("主键"),单["单号"]]
        已存=[x for x in getattr(浏览,"历史打印",[]) if x["来源"]==来源 and x.get("附件组",{}).get("单据")==key]
        if len(已存)==1 and all(key):
            浏览.复用(已存[0])
            覆盖=已存[0]["附件组"].get("覆盖")
            留痕(类别,"已取得")
            r=None
        else:
            r=发出("预览")
        if r and r.get("大小"):
            b=收包(浏览,批号,单["索引"],r["大小"])
            账.校验归档PDF(b)
            覆盖=r.get("已覆盖节点")
            浏览.存原件(类别,来源,来源+".pdf",b,".pdf",dict(单据=key,覆盖=覆盖))
            留痕(类别,"已取得")
        elif r:
            留痕(类别,"待核实",r["原因"])
    except (OSError,ValueError,KeyError) as e:
        if isinstance(e,账.批次中断):
            raise
        留痕(类别,"未下载完整",账.脱敏文本(str(e))[:100])
    try:
        节点=发出("审批")["节点"]
        if 节点 is None:
            留痕("审批","待核实","没有返回可核实的审批记录")
            return
        待补=待补节点([x["编号"] for x in 节点],覆盖)
        行=["由系统审批记录整理生成，来源为 "+来源]
        if 待补 is None:
            行.append("打印件的审批覆盖范围待核实，本页列出系统返回的全部节点。")
        for i,x in enumerate(节点,1):
            if 待补 is None or x["编号"] in 待补:
                行.extend(["",str(i)+"  "+x["节点"],"经办人  "+x["人员"]+"   "+x["时间"],
                           "结果  "+x["结果"],"意见  "+x["意见"]])
        if 节点 and (待补 or 待补 is None):
            浏览.存原件("审批",来源,来源+"_审批记录.pdf",文字页("审批记录",行),".pdf")
        疑问=节点 and (待补 is None or any(not (x["节点"] and x["人员"] and x["时间"]) for x in 节点))
        留痕("审批","待核实" if 疑问 else "已取得" if 节点 else "明确不存在",
             "审批字段或覆盖范围待核实" if 疑问 else "")
    except (OSError,ValueError,KeyError,TypeError) as e:
        if isinstance(e,账.批次中断):
            raise
        留痕("审批","待核实",账.脱敏文本(str(e))[:100])
