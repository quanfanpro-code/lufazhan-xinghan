async function (动作,{批号,索引,单号,站点}) {
    const s=window.__集团星瀚取件, doc=s?.items[索引];
    if(location.origin+"/ierp/"!==站点||!doc||s.批号!==批号||doc.info.单号!==单号)
        return {错误:"单据已切换"};
    const {z,a}=doc;
    if(动作==="审批"){
        const groups=a.filter(x=>x.a==="SHOW_APPROVALRECORD").flatMap(x=>x.p.map(v=>v.approvalRecordItems));
        if(!groups.length||groups.some(g=>!Array.isArray(g)))return {节点:null};
        const nodes=[];
        for(const group of groups.flat()){
            if(!Array.isArray(group.children))return {节点:null};
            for(const x of group.children)nodes.push({
                编号:x.taskId?String(x.taskId):String(x.activityId||"节点")+"_"+nodes.length,
                节点:x.activityName||group.activityName||"",人员:x.assignee||"",
                时间:x.time||"",结果:x.result||"",意见:x.message||""
            });
        }
        return {节点:nodes};
    }
    if(动作!=="预览")return {错误:"未知动作"};
    try{
        // 仅使用本站已核对的预览操作，绝不调用打印机或打印设置。
        const tools=new Map([["gl_voucher","tbsave"],["er_publicreimbursebill","tbmain"]]);
        let bar=tools.get(z.formId),key="bar_print";
        if(!bar){
            function visit(m,parent){
                if(!m||typeof m!=="object")return;
                if(parent?.type==="toolbar"&&m.opk==="printpreview"&&m.id){bar=parent.id;key=m.id}
                for(const v of Object.values(m))visit(v,Array.isArray(m)?parent:m);
            }
            for(const f of window.store.getState().get("forms").values())
                if(f.getIn(["config","formId"])===z.formId)visit(f.get("meta")?.toJS());
        }
        if(!bar)return {原因:"未核实该表单的打印预览入口"};
        let acts=await s.call(z,bar,"itemClick",[key,"printpreview"]);
        if(acts.some(x=>x.a==="ShowNotificationMsg"&&x.p?.some(v=>/无.{0,60}打印.{0,5}权限/.test(v.content))))
            return {原因:"系统明确提示当前账号无打印权限"};
        const sub=acts.filter(x=>x.a==="showForm").map(x=>x.p[0]).filter(x=>x.formId==="bos_printpreview"&&x.parentPageId===z.pageId);
        if(sub.length!==1||!sub[0].pageId)return {原因:"没有唯一匹配当前单据的预览表单"};
        acts=await s.call(sub[0],"","loadData",[],[]);
        const urls=new Set(),covered=[];
        let conflict=false,coverage=false;
        function find(x){
            if(!x||typeof x!=="object")return;
            if(x.billPkId!=null&&String(x.billPkId)!==doc.info.主键)conflict=true;
            for(const [k,v] of Object.entries(x)){
                if(typeof v==="string"&&/^(?:pdfurl|previewpdfurl)$/i.test(k))urls.add(v);
                if(k==="approvalRecordItems"&&Array.isArray(v)){
                    coverage=true;
                    for(const g of v)for(const n of g.children||[])if(n.taskId)covered.push(String(n.taskId));
                }
                if(!/attachment/i.test(k))find(v);
            }
        }
        find(acts);
        if(conflict||urls.size!==1)return {原因:"预览没有返回唯一可验证的 PDF"};
        const u=new URL([...urls][0],location.href);
        if(u.origin!==location.origin||!u.pathname.startsWith("/ierp/")||u.pathname.includes("/attachment/")||u.username||u.password)return {原因:"未核实打印件地址"};
        const r=await fetch(u,{credentials:"same-origin",redirect:"error",signal:AbortSignal.timeout(45000)});
        if(!r.ok||window.__集团星瀚取件!==s)return {原因:"预览服务异常"};
        const b=await r.blob();
        if(await b.slice(0,5).text()!=="%PDF-")return {原因:"预览未取得 PDF"};
        s.当前=索引;s.blob=b;
        return {大小:b.size,已覆盖节点:coverage?covered:null};
    }catch{return {原因:"系统未提供可用的打印预览"}}
}
