async function (动作, 参数) {
    const fail = m => {throw new Error(m)};
    const url = new URL(location.href);
    if (url.origin+"/ierp/"!==参数.站点 || !["/ierp/","/ierp/index.html"].includes(url.pathname))
        return {错误:"页面身份不符"};
    const key="__集团星瀚取件";
    const {批号,索引,任务:t}=参数;
    let state=window[key];
    if (!批号) return {错误:"缺少本次任务标识"};
    if (动作==="释放") {
        if(state?.批号===批号) delete window[key];
        return {完成:true};
    }
    if (动作!=="读取" && state?.批号!==批号) return {错误:"任务已切换"};
    try {
        if(动作==="分片"){
            const n=参数.起点;
            if(索引!==state.当前 || !state.blob || !Number.isInteger(n)||n<0||n>=state.blob.size)fail("分片身份不符");
            const b=new Uint8Array(await state.blob.slice(n,n+262144).arrayBuffer());
            let s="";
            for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));
            return {内容:btoa(s)};
        }
        if (动作==="下载") {
            const a=state.items[索引];
            if(!a?.files.length)fail("没有本次可下载的附件");
            const z=a.z, files=a.files;
            // 单个附件先取单据自身列出的原件，核对实际长度。批量接口保留为备用。
            if(files.length===1){
                const u=new URL(files[0].url,url);
                if(u.origin!==url.origin||u.username||u.password||u.pathname!=="/ierp/attachment/download.do")
                    fail("附件取件地址未验证");
                try{
                    const res=await fetch(u.href,{credentials:"same-origin",redirect:"error",signal:AbortSignal.timeout(45000)});
                    if(res.ok && !/text\/html/i.test(res.headers.get("content-type")||"")){
                        const blob=await res.blob();
                        if(window[key]===state && blob.size===Number(files[0].size)){
                            state.blob=blob;state.当前=索引;
                            return {完成:true,大小:blob.size,单件:true};
                        }
                    }
                }catch{}
                if(window[key]!==state)fail("取件任务已变化");
            }
            const body=new URLSearchParams({params:JSON.stringify({url:files.map(x=>x.url)}),
                fileName:"附件.zip",contentType:"application/x-www-form-urlencoded",
                fileInfo:JSON.stringify(files.map(({uid,name,url})=>({uid,name,url}))),
                appId:z.appId,fId:z.formId,pageId:z.pageId});
            if(z.ctsynonce)body.set("ctsynonce",z.ctsynonce);
            const r=await fetch("/ierp/attachment/downloadAll.do",{method:"POST",body,
                credentials:"same-origin",redirect:"error",signal:AbortSignal.timeout(65000)});
            if(!r.ok || window[key]!==state)fail("下载失败 "+r.status);
            const blob=await r.blob();
            state.blob=blob;
            state.当前=索引;
            return {完成:true,大小:blob.size};
        }
        if(动作!=="读取")fail("未知操作");
        const forms=window.store?.getState().get("forms");
        if(!forms) fail("登录或表单已失效");
        const matches=[...forms.values()].filter(x=>x.getIn(["config","billFormId"])==="gl_voucher" &&
            x.getIn(["config","formId"])==="bos_list" && x.getIn(["data","billlistap","value"]));
        if(matches.length!==1)fail("凭证列表不唯一或未加载");
        const lp=matches[0], list=lp.getIn(["data","billlistap","value"]);
        const data=list.toJS?.()||list,D=data.dataindex;
        const norm=x=>String(x).replace("第","").replace(/年0+/,"年");
        const date=x=>String(Array.isArray(x)?x[0]:x).slice(0,10);
        const rs=data.rows.filter(r=>r[D.gl_voucher_id]&&r[D.org_name]===t.组织&&r[D.booktype_name]===t.账簿&&
            norm(r[D.period_name])===norm(t.期间)&&r[D.vouchertype_name]===t.凭证类型&&String(r[D.billno])===t.凭证号);
        if(!rs.length&&!参数.现有)return {等待目标页:true};
        if(!rs.length||new Set(rs.map(r=>r[D.gl_voucher_id])).size!==1)fail("当前页未唯一匹配凭证");
        const r=rs[0], id=r[D.gl_voucher_id],row=r[D.rk],day=date(r[D.bookeddate]);
        const allowed={A:"暂存",B:"已提交",C:"已审核",D:"已作废"};
        if(row==null || !/^\d{4}-\d\d-\d\d$/.test(day)||rs.some(x=>date(x[D.bookeddate])!==day)||
          (t.起日&&(day<t.起日||day>t.止日))||(t.状态&&t.状态!=="全部"&&!t.状态.includes(allowed[r[D.billstatus]])))fail("记账日期或状态不符");
        if(!参数.现有&&String(window.__星瀚取数?.附件?.目标?.id)!==String(id))fail("定位主键不符");
        let sdk,join;
        window["webpackJsonp_bos-platform"].push([["xhRead"+Date.now()],{},rq=>{
            const loaded=Object.values(rq.c||{}).map(x=>x.exports).filter(Boolean);
            const apis=loaded.filter(x=>typeof x.postApi==="function"),joins=loaded.filter(x=>typeof x.joinUrl==="function");
            if(apis.length===1&&joins.length===1){sdk=apis[0];join=joins[0]}
        }]);
        if(!sdk?.postApi||!join?.joinUrl) fail("星瀚请求组件版本变化");
        const call=async(z,k,m,args=[],postData=[{},[]])=>{
            if(!z?.pageId||!z.appId||!z.formId)fail("缺少表单信息");
            const {pageId,appId}=z;
            const params=[{key:k,methodName:m,args,postData}];
            if(k==="billlistap"&&m==="hyperLinkClick"){
                // 与列表组件一致，先提交本凭证各分录的选行数据，再在同一请求中打开凭证。
                const fields=["gl_voucher_id","entries_id","org_id","billstatus","billno"];
                const keys=rs.map(x=>x[D.rk]), rows=rs.map(x=>fields.map(f=>x[D[f]]));
                if(keys.some(x=>x==null)||new Set(keys.map(String)).size!==keys.length||
                    rows.some(row=>row.some(x=>x==null||x===""))||new Set(rows.map(x=>x[2])).size!==1)
                    fail("凭证行键或组织未核实");
                params[0].postData=[{},[]];
                params.unshift({key:k,methodName:"addRowSelection",args:[keys,rows,"billno"],postData});
            }
            const u=join.joinUrl("form/batchInvokeAction.do",{appId,f:z.formId,ac:params[0].methodName});
            const a=await sdk.postApi(u,{pageId,appId,params});
            if(!Array.isArray(a))fail("表单未返回数据");
            const walk=xs=>xs.flatMap(x=>x.a==="sendDynamicFormAction"?x.p.flatMap(y=>walk(y.actions)):[x]);
            const out=walk(a);
            if(out.some(x=>x.a==="showErrMsg"))fail("表单返回业务错误");
            return out;
        };
        const open=async(parent,form,k,m,args,P)=>{
            const acts=await call(parent,k,m,args,P);
            const zs=acts.filter(x=>x.a==="showForm").map(x=>x.p[0]).filter(x=>x.parentPageId===parent.pageId&&
                (x.formId===form||(form==="cas_paybill"&&x.formId==="cas_paybill_synonym")));
            if(zs.length!==1)fail("关联表单身份未核实");
            const z=zs[0],a=await call(z,"","loadData",[],[]);
            const q=Object.fromEntries(a.filter(x=>x.a==="u").flatMap(x=>x.p).filter(x=>x.k&&("v" in x||x.data||x.text)).map(x=>[x.k,x.data??x.v??x.text]));
            return {z,q,a};
        };
        const root={pageId:lp.getIn(["config","pageId"]),appId:lp.getIn(["config","appId"]),formId:"gl_voucher"};
        const V=await open(root,"gl_voucher","billlistap","hyperLinkClick",["billno",row],
            [{billlistap:{fieldKey:"billno",row,isClientNewRow:false,clientNewRows:""}},[]]);
        const v=V.q;
        if(v.org?.[1]!==t.组织||v.booktype?.[1]!==t.账簿||norm(v.period?.[1])!==norm(t.期间)||
          v.vouchertype?.[1]!==t.凭证类型||String(v.billno)!==t.凭证号||date(v.bookeddate)!==day)fail("凭证明细与清单不符");
        const 缺口=[],items=[],源单组=[],seen=new Map();
        state=window[key]={批号,items,V,call};
        const register=async(doc,类型,单号,主键,凭证=false)=>{
            const {z,q}=doc,files=[],ids=new Set();
            const panels=Object.keys(q).filter(k=>/attach.*panel/i.test(k)&&Array.isArray(q[k]));
            const info={索引:items.length,类型,单号,主键:String(主键),表单:z.formId,附件:[],面板数:panels.length,凭证};
            const inv=q.invoiceentry;
            if(Array.isArray(inv?.rows)){
                const ix=inv.dataindex?.invoiceno;
                const total=Number(inv.datacount),count=Number(inv.pagecount||1);
                const numbers=rows=>rows.map(r=>String(r[ix]??"").trim()).filter(Boolean);
                const got=new Set(numbers(inv.rows));
                for(let page=2;page<=count&&got.size<total;page++){
                    try{
                        const more=await call(z,"invoiceentry","setPageIndex",[page]);
                        const matches=more.filter(x=>x.a==="u").flatMap(x=>x.p).filter(x=>x.k==="invoiceentry");
                        if(matches.length!==1)break;
                        const next=matches[0].data??matches[0].v;
                        if(Number(next?.pageindex)!==page||Number(next.datacount)!==total||
                            next.dataindex?.invoiceno!==ix||!Array.isArray(next.rows))break;
                        const group=numbers(next.rows);
                        if(!group.length||group.some(x=>got.has(x)))break;
                        (doc.发票页??={})[page]=next;
                        for(const no of group)got.add(no);
                    }catch(e){if(/登录|会话失效|SESSION_BUSY/.test(e.message))throw e;break}
                }
                info.发票号码=[...got];
                info.发票待核实=total!==got.size;
            }
            if(Number(q.invoiceattachinfo?.datacount)>0)info.发票附件待核实=true;
            for(const p of panels)for(const x of q[p]){
                if(!x||!主键||String(x.billPkId)!==String(主键)||!x.uid||!x.name||!x.url||x.status!=="success"||
                    (x.visible&&x.visible[1]!=="1")||!Number.isSafeInteger(Number(x.size))||Number(x.size)<=0){
                    缺口.push(单号+" 存在归属、权限或状态未通过的附件");continue;
                }
                const u=new URL(x.url,url);
                if(u.origin!==url.origin||u.username||u.password||u.pathname!=="/ierp/attachment/download.do"){
                    缺口.push(单号+" 附件取件地址未验证");continue;
                }
                if(ids.has(x.uid))continue;
                ids.add(x.uid); files.push(x);
                info.附件.push({原名:x.name,大小:Number(x.size),标识:String(x.uid)});
            }
            items.push({...doc,files,info});
            if(!凭证)源单组.push(info);
            return info;
        };
        try {
            const R=await open(V.z,"gl_vchralt_form","itemtabap","selectTab",["relationtab"]);
            const q=R.q;
            const groups=Object.keys(q).filter(k=>/^entityid\d*$/.test(k)&&q[k]);
            if(!groups.length)缺口.push("未确认直接关联清单");
            for(const k of groups){
                const n=k.slice(8),g="entryentity"+n,tag=q["billtype"+n]||q[k],grid=q[g];
                if(!Array.isArray(grid?.rows)){缺口.push(tag+" 缺少明细");continue}
                const D=grid.dataindex;
                const visited=new Set();
                let rows=grid.rows;
                for(let page=1;page<=Math.max(1,Number(grid.pagecount)||1);page++){
                    const before=visited.size;
                    for(const data of rows){
                        const i=data[D.rk],no=data[D["billno"+n]],pk=data[D["billid"+n]];
                        if(i==null||!pk||!no){缺口.push(tag+" 单据标识缺失");continue}
                        const mark=q[k]+"/"+pk;
                        visited.add(mark);
                        if(seen.has(mark)){
                            const first=seen.get(mark);
                            if(first.单号!==no)缺口.push(tag+" 同一主键返回不同单号");
                            else first.关联来源.push(tag);
                            continue;
                        }
                        try{
                            const bill=await open(R.z,q[k],g,"hyperLinkClick",["billno"+n,i],
                                [{[g]:{row:i,selRows:[i],selDatas:[],fieldKey:"0",isClientNewRow:false,clientNewRows:""}},[]]);
                            if((bill.q.billno??bill.q.number)!==no)fail("源单号不符");
                            const info=await register(bill,tag,no,pk);
                            info.关联来源=[tag];seen.set(mark,info);
                        }catch(e){
                            if(/登录|会话失效|SESSION_BUSY/.test(e.message))throw e;
                            缺口.push(tag+" "+no+" 未核实源单")
                        }
                    }
                    if(visited.size===before||visited.size>=Number(grid.datacount)||page>=Number(grid.pagecount||1))break;
                    try{
                        const a=await call(R.z,g,"setPageIndex",[page+1]);
                        const more=a.filter(x=>x.a==="u").flatMap(x=>x.p).find(x=>x.k===g)?.data;
                        if(!more?.rows?.length||JSON.stringify(more.dataindex)!==JSON.stringify(D))break;
                        rows=more.rows;
                    }catch(e){if(/登录|会话失效|SESSION_BUSY/.test(e.message))throw e;break}
                }
                if(visited.size!==Number(grid.datacount))缺口.push(tag+" 明细未齐");
            }
        }catch(e){if(/登录|会话失效|SESSION_BUSY/.test(e.message))throw e;缺口.push("关联信息未完整读取")}
        const 凭证=await register(V,"记账凭证",t.凭证号,id,true);
        return {完成:true,凭证,源单组,缺口,主键:String(id),日期:day};
    } catch(e){return {错误:String(e.message||"接口异常").split("?")[0].slice(0,90)}}
}
