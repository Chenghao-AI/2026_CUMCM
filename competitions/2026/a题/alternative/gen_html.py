# -*- coding: utf-8 -*-
import json, pathlib
D=json.load(open("fidelity/_dash_data.json",encoding="utf-8"))
J=lambda k: json.dumps(D[k],ensure_ascii=False)
html = r'''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>水活度路线标定仪表盘 · 2026 A</title></head>
<body style="margin:0;background:#F4F3EE;color:#1A1B1C;font-family:'PingFang SC','Segoe UI',Arial,sans-serif;">
<div style="max-width:1180px;margin:0 auto;padding:18px 16px 28px;box-sizing:border-box;">
  <div style="font-size:20px;font-weight:700;">水活度—对流蒸发边界 · 六等温线标定仪表盘（Q2/Q3）</div>
  <div style="font-size:13px;color:#6B7280;margin-top:4px;">附录3物性 · 表面加密N=1601 · BDF rtol=1e-9 · 尺度参数由平衡含水率(Ce,RH∞=0.604)解析反解，形状取文献中值 · 达标判据 max_r C&lt;0.15</div>

  <div style="display:flex;flex-wrap:wrap;gap:12px;margin:16px 0;">
    <div style="flex:1 1 180px;min-width:170px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:14px;">
      <div style="font-size:12px;color:#6B7280;">Q3 烘干时间（主模型 Mod.Halsey）</div>
      <div style="font-size:24px;font-weight:700;color:#2F6DB5;margin-top:4px;">__TD__ h<span style="font-size:13px;color:#6B7280;font-weight:400;"> ≈ 2.86 天</span></div>
      <div style="font-size:11px;color:#6B7280;margin-top:2px;">落在题目 2–3 天区间</div></div>
    <div style="flex:1 1 180px;min-width:170px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:14px;">
      <div style="font-size:12px;color:#6B7280;">内部扩散物理下限（hm→∞）</div>
      <div style="font-size:24px;font-weight:700;color:#4FA982;margin-top:4px;">66.7 h</div>
      <div style="font-size:11px;color:#6B7280;margin-top:2px;">表面传质仅贡献 2.3h，约96%扩散控制</div></div>
    <div style="flex:1 1 180px;min-width:170px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:14px;">
      <div style="font-size:12px;color:#6B7280;">六模型 t_dry 极差</div>
      <div style="font-size:24px;font-weight:700;color:#E89B5C;margin-top:4px;">0.44 h</div>
      <div style="font-size:11px;color:#6B7280;margin-top:2px;">68.14–68.59h，模型选择几乎不改变结论</div></div>
    <div style="flex:1 1 180px;min-width:170px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:14px;">
      <div style="font-size:12px;color:#6B7280;">Q2(3h) 中心/表面</div>
      <div style="font-size:18px;font-weight:700;margin-top:4px;">41.30/41.30℃</div>
      <div style="font-size:11px;color:#6B7280;margin-top:2px;">含水 2.436/2.112 kg·kg⁻¹（湿球平台）</div></div>
  </div>

  <div style="display:flex;flex-wrap:wrap;gap:12px;">
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c1" style="width:100%;height:300px;"></div></div>
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c2" style="width:100%;height:300px;"></div></div>
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c3" style="width:100%;height:300px;"></div></div>
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c4" style="width:100%;height:300px;"></div></div>
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c5" style="width:100%;height:300px;"></div></div>
    <div style="flex:1 1 520px;min-width:300px;background:#fff;border:.5px solid rgba(0,0,0,.08);border-radius:14px;padding:10px;"><div id="c6" style="width:100%;height:300px;"></div></div>
  </div>
  <div style="font-size:11px;color:#9AA5B1;margin-top:12px;line-height:1.6;">说明：本题未给等温线实验数据，参数属"文献形状先验 + 以题目2–3天为物理目标的标定"，非实验拟合；尺度被平衡含水率锚定后，结论由附录3扩散系数唯一锁定，确定性高。尾湿为主导不确定度，已在敏感性图单列。</div>
</div>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<script>
const D=__DATA__;
const PAL=['#2F6DB5','#E89B5C','#4FA982','#C0504D','#8060A0'/*避免大面积紫,仅区分*/,'#3F8F8B'];
const AX={axisLabel:{color:'#555',fontSize:11},axisLine:{lineStyle:{color:'#CCC'}},splitLine:{lineStyle:{color:'#F0EFEA'}}};
function mk(id,opt){const el=document.getElementById(id);if(!el)return;if(typeof echarts==='undefined'){el.innerHTML='<div style="padding:14px;color:#6B7280;font-size:13px;">图表库加载失败，见随附CSV数据。</div>';return;}const c=echarts.init(el);c.setOption(opt);window.addEventListener('resize',()=>c.resize());}
const baseGrid={left:54,right:18,top:42,bottom:38,containLabel:true};
// c1 烘干曲线
mk('c1',{backgroundColor:'transparent',title:{text:'烘干过程含水率历程（Mod.Halsey）',left:8,top:4,textStyle:{fontSize:14}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:11}},grid:baseGrid,
 xAxis:{type:'category',name:'t/h',data:D.hc,...AX},yAxis:{type:'value',name:'干基含水率 kg/kg',...AX},
 series:[
  {name:'中心(=max)',type:'line',data:D.maxC,smooth:true,symbol:'none',lineStyle:{width:2.4,color:PAL[0]},itemStyle:{color:PAL[0]},
   markLine:{symbol:'none',data:[{yAxis:0.15,lineStyle:{color:'#C0504D',type:'dashed'},label:{formatter:'达标线 0.15',color:'#C0504D',fontSize:10}},
     {xAxis:D.hc.length-1,lineStyle:{color:PAL[2],type:'dotted'},label:{formatter:'达标 '+D.td+'h',color:PAL[2],fontSize:10,position:'insideStartTop'}}]}},
  {name:'表面',type:'line',data:D.surfC,smooth:true,symbol:'none',lineStyle:{width:1.8,color:PAL[1]},itemStyle:{color:PAL[1]}}]});
// c2 温度
mk('c2',{backgroundColor:'transparent',title:{text:'物料温度历程（湿球平台→升温到50℃）',left:8,top:4,textStyle:{fontSize:14}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:11}},grid:baseGrid,
 xAxis:{type:'category',name:'t/h',data:D.hc,...AX},yAxis:{type:'value',name:'温度 ℃',min:25,...AX},
 series:[{name:'中心温度',type:'line',data:D.cT,smooth:true,symbol:'none',lineStyle:{width:2.4,color:PAL[0]},itemStyle:{color:PAL[0]}},
  {name:'表面温度',type:'line',data:D.sT,smooth:true,symbol:'none',lineStyle:{width:1.6,color:PAL[1]},itemStyle:{color:PAL[1]}},
  {name:'烘房温度(稳态50.17)',type:'line',data:D.hc.map(t=>t<4?28+(50.17-28)*t/4:50.17),symbol:'none',lineStyle:{width:1.2,type:'dashed',color:'#9AA5B1'}}]});
// c3 六模型柱状
mk('c3',{backgroundColor:'transparent',title:{text:'六等温线模型 Q3 烘干时间（N=801/1601）',left:8,top:4,textStyle:{fontSize:14}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:11}},grid:{...baseGrid,bottom:64},
 xAxis:{type:'category',data:D.mdl,axisLabel:{color:'#555',fontSize:10,interval:0,rotate:24},axisLine:{lineStyle:{color:'#CCC'}}},
 yAxis:{type:'value',name:'h',min:67.5,max:69,...AX},
 series:[{name:'N=801',type:'bar',data:D.td801,itemStyle:{color:'#BBD3EA',borderRadius:[4,4,0,0]},barGap:'10%'},
  {name:'N=1601',type:'bar',data:D.td1601,itemStyle:{color:PAL[0],borderRadius:[4,4,0,0]},
   label:{show:true,position:'top',fontSize:9,color:'#555',formatter:p=>p.value}}]});
// c4 等温线
const isoSeries=Object.keys(D.iso).map((k,i)=>({name:k,type:'line',data:D.iso[k],smooth:true,symbol:'none',lineStyle:{width:i===3?2.6:1.4,color:PAL[i%6]}}));
isoSeries.push({name:'RH∞=0.604',type:'line',data:D.iso_x.map(()=>0.604),symbol:'none',lineStyle:{width:1.4,type:'dashed',color:'#C0504D'}});
mk('c4',{backgroundColor:'transparent',title:{text:'标定后 50.16℃ 解吸等温线 aw(C)（均穿过 Ce=0.092,RH0.604）',left:8,top:4,textStyle:{fontSize:13}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:9},type:'scroll'},grid:baseGrid,
 xAxis:{type:'category',name:'干基含水率 C',data:D.iso_x,...AX},yAxis:{type:'value',name:'水活度 aw',min:0,max:1,...AX},series:isoSeries});
// c5 U型
const uSeries=Object.keys(D.u).map((k,i)=>({name:k,type:'line',data:D.u[k],smooth:true,symbol:'none',lineStyle:{width:1.6,color:PAL[i%6]}}));
mk('c5',{backgroundColor:'transparent',title:{text:'烘干时间 vs 平衡含水率 Ce（U型，底部≈69h平台）',left:8,top:4,textStyle:{fontSize:14}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:9},type:'scroll'},grid:baseGrid,
 xAxis:{type:'category',name:'Ce(干基平衡含水)',data:D.u_x,...AX},yAxis:{type:'value',name:'t_dry /h',...AX},
 series:uSeries.concat([{type:'line',markLine:{symbol:'none',data:[{yAxis:72,lineStyle:{color:'#C0504D',type:'dashed'},label:{formatter:'72h上限',color:'#C0504D',fontSize:10}},{yAxis:48,lineStyle:{color:'#4FA982',type:'dashed'},label:{formatter:'48h下限',color:'#4FA982',fontSize:10}}]}}]});
// c6 tornado
const tk=Object.keys(D.tor);
mk('c6',{backgroundColor:'transparent',title:{text:'Q3 时间不确定度 Tornado（相对基准68.60h，小时）',left:8,top:4,textStyle:{fontSize:14}},
 tooltip:{trigger:'axis',confine:true},legend:{top:4,right:8,textStyle:{fontSize:11}},grid:{left:150,right:24,top:42,bottom:38},
 xAxis:{type:'value',name:'Δh',...AX},yAxis:{type:'category',data:tk,axisLabel:{color:'#555',fontSize:11},axisLine:{lineStyle:{color:'#CCC'}}},
 series:[{name:'提前(-)',type:'bar',stack:'t',data:tk.map(k=>-D.tor[k][0]),itemStyle:{color:PAL[2]},label:{show:true,position:'left',fontSize:10,formatter:p=>p.value}},
  {name:'延后(+)',type:'bar',stack:'t',data:tk.map(k=>D.tor[k][1]),itemStyle:{color:PAL[3]},label:{show:true,position:'right',fontSize:10,formatter:p=>'+'+p.value}}]});
</script></body></html>'''
html=html.replace("__DATA__",json.dumps(D,ensure_ascii=False)).replace("__TD__",f"{D['td']:.3f}")
out=pathlib.Path("output_wa/dashboard_wa.html");out.parent.mkdir(exist_ok=True)
out.write_text(html,encoding="utf-8")
print("written",out.resolve(),len(html),"bytes")
