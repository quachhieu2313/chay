/* Thông tin giải: so thành tích với kết quả các giải đã diễn ra (du-lieu.json do scripts/quet_ket_qua.py tạo),
   chọn giải dễ vào top 3, xem giải sắp tới (../giai/du-lieu.json) và lưu lịch sử lên Firebase (dong-bo.js, thongtingiai/<uid>). */
(function(){
'use strict';
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const K='thong-tin-giai-v1',KUI=K+'-ui';
const KM={'5':5,'10':10,'21':21.0975,'42':42.195},CL=['5','10','21','42'],TEN={'5':'5K','10':'10K','21':'21K','42':'42K',khac:'cự ly khác',trail:'trail'};
const VUNG={bac:'Miền Bắc',trung:'Miền Trung','tay-nguyen':'Tây Nguyên',nam:'Miền Nam','':'Chưa rõ vùng'};
const NAM=new Date().getFullYear(),HOM_NAY=new Date().toISOString().slice(0,10);

/* ---------- Trạng thái ---------- */
const trong=()=>({hs:{gioi:'M',sinh:'',nam:NAM+1,nhap:'tg',pr:{'5':'','10':'','21':'','42':''},mt:{'5':'','10':'','21':'','42':''},mu:'auto'},
  loc:{cl:'21',tu:0,den:0,vung:'',kieu:'tong',coNhom:false,toiThieu:0,noiBo:false,km:'all'},ls:[],viDu:false});
const viDu=()=>{const x=trong();x.hs.sinh=1990;x.hs.pr['5']='27:00';x.hs.pr['21']='2:10:00';x.hs.mt['21']='1:55:00';x.viDu=true;return x};
const gop=(d)=>{const t=trong();d=d||{};return {...t,...d,hs:{...t.hs,...(d.hs||{}),pr:{...t.hs.pr,...((d.hs||{}).pr||{})},mt:{...t.hs.mt,...((d.hs||{}).mt||{})}},loc:{...t.loc,...(d.loc||{})},ls:Array.isArray(d.ls)?d.ls:[]}};
function tuTap(){   /* Lấy tuổi, thành tích gần đây, mục tiêu dài hạn từ Lịch chạy cá nhân (cùng trang web, cùng máy) */
  try{const T=JSON.parse(localStorage.getItem('lich-ca-nhan-v1'));const h=T&&T.hs;if(!h)return null;
    const cl=km=>{km=+km;return km>=4.9&&km<=5.2?'5':km>=9.9&&km<=10.5?'10':km>=21&&km<=21.3?'21':km>=42&&km<=42.4?'42':''};
    const x=trong();if(+h.tuoi)x.hs.sinh=NAM-(+h.tuoi);
    if(h.tt&&h.tt.tg&&cl(h.tt.km))x.hs.pr[cl(h.tt.km)]=String(h.tt.tg);
    if(h.daiHan&&h.daiHan.tg&&cl(h.daiHan.km))x.hs.mt[cl(h.daiHan.km)]=String(h.daiHan.tg);
    return x.hs.sinh||CL.some(c=>x.hs.pr[c])?x:null}catch(e){return null}}
let S;try{S=JSON.parse(localStorage.getItem(K))}catch(e){}
S=S?gop(S):(tuTap()||viDu());
let UI={tab:'vi-tri',het:false};try{UI={...UI,...JSON.parse(localStorage.getItem(KUI))}}catch(e){}
const luuUI=()=>{try{localStorage.setItem(KUI,JSON.stringify(UI))}catch(e){}};
const SYNC=window.DongBo?DongBo.start({key:'thongtingiai',col:'thongtingiai',rieng:true,btn:$('#sync'),trong,get:()=>S,
  apply:d=>{S=gop(d);try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}dongBo();ve()}}):null;
const luu=()=>{try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}if(SYNC)SYNC.changed()};

/* ---------- Thời gian ---------- */
const p2=n=>String(n).padStart(2,'0');
const fmt=s=>{if(s==null||!isFinite(s))return '–';s=Math.round(s);const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;return h?h+':'+p2(m)+':'+p2(x):m+':'+p2(x)};
const fmtPace=s=>isFinite(s)?fmt(s)+'/km':'–';
const lech=d=>(d<0?'nhanh hơn ':'chậm hơn ')+fmt(Math.abs(d));
function docTG(v,km){v=String(v||'').trim().replace(/[.,h'’]/g,':').replace(/\/k?m?$/,'');if(!v)return null;const p=v.split(':').map(Number);if(p.some(n=>isNaN(n)||n<0))return null;
  if(p.length===3)return p[0]*3600+p[1]*60+p[2];if(p.length===2)return km>=21?p[0]*3600+p[1]*60:p[0]*60+p[1];if(p.length===1)return p[0]*60;return null}
function docPace(v){v=String(v||'').trim().replace(/\/k?m?$/,'').replace(/[.,'’]/g,':');if(!v)return null;const p=v.split(':').map(Number);if(p.some(isNaN))return null;
  return p.length===2?p[0]*60+p[1]:p.length===1?p[0]*60:null}
const giaTri=(v,c)=>{if(S.hs.nhap==='pace'){const p=docPace(v);return p?p*KM[c]:null}return docTG(v,KM[c])};
function heSo(){const co=CL.filter(c=>giaTri(S.hs.pr[c],c));
  if(S.hs.mu!=='auto')return {e:+S.hs.mu,tu:''};
  if(co.length<2)return {e:1.08,tu:''};
  const a=co[0],b=co[co.length-1],e=Math.log(giaTri(S.hs.pr[b],b)/giaTri(S.hs.pr[a],a))/Math.log(KM[b]/KM[a]);
  return {e:Math.min(1.2,Math.max(1.02,e)),tu:TEN[a]+' và '+TEN[b]}}
/* Thời gian của bạn ở cự ly km bất kỳ: đúng cự ly đã nhập thì lấy luôn, không thì ước tính từ cự ly gần nhất (Riegel). */
function tgBan(km,loai='pr'){const co=CL.filter(c=>giaTri(S.hs[loai][c],c));if(!co.length)return null;
  const dung=co.find(c=>Math.abs(KM[c]-km)/km<0.012);if(dung)return {t:giaTri(S.hs[loai][dung],dung),uoc:false};
  if(loai==='mt')return null;
  const g=co.reduce((a,b)=>Math.abs(Math.log(KM[b]/km))<Math.abs(Math.log(KM[a]/km))?b:a);
  return {t:giaTri(S.hs.pr[g],g)*Math.pow(km/KM[g],heSo().e),uoc:true,tu:g}}

/* ---------- Nhóm tuổi, khoá giải ---------- */
function hop(g,a){g=String(g||'').toUpperCase().replace(/\s/g,'');let m;
  if(m=g.match(/^(?:TỪ|TU)?(\d+)(?:[_\-–]|ĐẾN|DEN|TO)(\d+)(?:T|TUỔI|TUOI)?$/))return a>=+m[1]&&a<=+m[2];
  if(m=g.match(/^(?:U|UNDER|DUOI|DƯỚI|<)(\d+)/))return a<+m[1];
  if(m=g.match(/^(?:OVER_?|TREN|TRÊN|UP_|O)(\d+)$/)||g.match(/^(\d+)\+$/))return a>=+m[1];
  return false}
const khongDau=s=>String(s||'').replace(/Đ/g,'D').replace(/đ/g,'d').normalize('NFD').replace(/[̀-ͯ]/g,'').toUpperCase();
const BO_TU=new Set(['GIAI','CHAY','TINH','THANH','PHO','NAM','MO','RONG','LAN','THU','HUYEN','XA','BO','CUP','VA','CUA']);
function chuoi(ten){let s=khongDau(ten);if(s.includes('KPA KLONG'))return 'KPA KLONG PLEIKU';
  s=s.split(/\b20\d\d\b|LAN THU/)[0];const w=x=>(x.match(/[A-Z0-9]+/g)||[]).filter(y=>!BO_TU.has(y));const p=s.split(/\s[-–|:]\s/);
  if(p.length>1&&w(p[0]).length>=3)s=p[0];return [...new Set(w(s))].sort().join(' ')}
const CHUNG=new Set(['HALF','FULL','MARATHON','BAN','RUN','RUNNING','NIGHT','MIDNIGHT','TRAIL','ULTRA','CITY','RACE','KM','INTERNATIONAL','QUOC','TE','VIET','DA','CHALLENGE','FESTIVAL','OPEN','SKY','MOUNTAIN','SPORT','SPORTS','BUOC','CHAN','HANH','TRINH','MUA','SAI']);
const ngan=s=>{s=String(s||'').replace(/\s+/g,' ').trim();const p=s.split(/\s[-–|]\s/);return p[0].length>=12?p[0]:s};
const thang=d=>'tháng '+(+d.slice(5,7))+'/'+d.slice(0,4);
const ngayVN=d=>d?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4):'';
const duoi=(t,x)=>{let lo=0,hi=t.length;while(lo<hi){const m=(lo+hi)>>1;if(t[m]<x)lo=m+1;else hi=m}return lo};
const phanVi=(t,p)=>t[Math.min(t.length-1,Math.floor(t.length*p))];
const kmTen=k=>String(+k.toFixed(2)).replace('.',',')+' km';

/* ---------- Dữ liệu ---------- */
let D=null,M=[],LICH=null,LICH_LOI=false;
function nap(x){D=x;M=x.muc.map(([gi,ten,cl,km,g,t,n])=>({g:x.giai[gi],ten,cl,km,gioi:g,t,n}));
  const ns=[...new Set(x.giai.map(g=>+g.ngay.slice(0,4)))].sort();
  $('#tu').innerHTML=ns.map(n=>`<option value="${n}">${n}</option>`).join('');$('#den').innerHTML=$('#tu').innerHTML;
  const nguoi=M.reduce((s,m)=>s+m.t.length,0);
  $('#src').textContent=`Dữ liệu: ${x.giai.filter(g=>g.loai!=='khac').length} giải, ${nguoi.toLocaleString('vi')} lượt về đích, từ ${(x.nguon||[]).map(n=>n.ten).join(', ')}. Cập nhật ${ngayVN(x.capNhat.slice(0,10))}.`;
  /* Giải mới so với lần trước bạn mở trang (nhớ trên máy này) */
  const ks=x.giai.filter(g=>g.loai==='road'||g.loai==='trail').map(g=>g.k),cu=new Set(UI.daXem||[]),moi=UI.daXem?x.giai.filter(g=>(g.loai==='road'||g.loai==='trail')&&!cu.has(g.k)):[];
  if(moi.length){MOI=moi;UI.moiLuc=Date.now()}
  UI.daXem=ks;luuUI();
  if(MOI.length)$('#moi').innerHTML=`<b>Có ${MOI.length} giải mới</b> từ lần trước bạn xem: ${MOI.slice(-4).reverse().map(g=>esc(ngan(g.ten))+' ('+esc(ngayVN(g.ngay))+')').join(', ')}${MOI.length>4?'…':''}`;
  $('#moi').hidden=!MOI.length;
  dongBo();ve()}
let MOI=[],lanTai=0;
function taiDuLieu(){lanTai=Date.now();
  return fetch('du-lieu.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(x=>{if(!D||x.capNhat!==D.capNhat)nap(x)})}
/* Trang để mở qua đêm: quay lại tab sau 30 phút thì xem có dữ liệu mới không */
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&D&&Date.now()-lanTai>30*60e3)taiDuLieu().catch(()=>{})});
const tuoi=()=>(+S.hs.nam||NAM)-(+S.hs.sinh||0);
let okCache={};
function okNhom(i){const a=tuoi();const k=a+'|'+i;if(!(k in okCache))okCache[k]=+S.hs.sinh?hop(D.nhom[i],a):false;return okCache[k]}
/* Các bảng kết quả hợp bộ lọc (giới tính theo hồ sơ). */
function loc(o={}){const L={...S.loc,...o},ns=Object.keys(L),tu=+L.tu||0,den=+L.den||9999;
  const [k0,k1]=L.km==='all'?[0,1e9]:L.km.split('-').map(Number);
  return M.filter(m=>{const g=m.g,y=+g.ngay.slice(0,4);
    if(m.gioi!==S.hs.gioi||y<tu||y>den)return false;
    if(L.vung&&g.vung!==L.vung)return false;
    if(L.cl==='trail'){if(g.loai!=='trail'||m.km<=k0&&k0>0||m.km>k1)return false}
    else{if(!(g.loai==='road'||L.noiBo&&g.loai==='noi_bo'))return false;if(L.cl==='khac'?!!m.cl||m.km<3||m.km>30:m.cl!==L.cl)return false}
    if(m.t.length<(+L.toiThieu||0))return false;
    if(L.coNhom&&!m.n)return false;
    return true})}
/* Số liệu một bảng kết quả với thời gian T của bạn. */
function so(m,T){const t=m.t,e={m,n:t.length,nhat:t[0],ba:t[Math.min(2,t.length-1)],p10:phanVi(t,.1),tv:phanVi(t,.5)};
  if(T){e.hang=duoi(t,T)+1}
  if(m.n){const a=[],nh=new Set();m.n.forEach((gi,j)=>{if(okNhom(gi)){a.push(t[j]);nh.add(D.nhom[gi])}});
    if(a.length){e.nn=a.length;e.nhom=[...nh].join(', ');e.ba2=a[Math.min(2,a.length-1)];if(T)e.hang2=duoi(a,T)+1}}
  return e}

/* ---------- Khung hồ sơ ---------- */
function dongBo(){$('#sinh').value=S.hs.sinh||'';$('#namThi').value=S.hs.nam||'';$('#mu').value=S.hs.mu;$('#km').value=S.loc.km;
  $('#vung').value=S.loc.vung;$('#toiThieu').value=String(S.loc.toiThieu||0);$('#coNhom').checked=!!S.loc.coNhom;$('#noiBo').checked=!!S.loc.noiBo;
  if($('#tu').options.length){$('#tu').value=String(S.loc.tu||$('#tu').options[0].value);$('#den').value=String(S.loc.den||$('#den').options[$('#den').options.length-1].value)}
  $$('[data-pr]').forEach(i=>i.value=S.hs.pr[i.dataset.pr]||'');$$('[data-mt]').forEach(i=>i.value=S.hs.mt[i.dataset.mt]||'')}
function veHoSo(){
  $$('.seg').forEach(s=>{const [a,b]=s.dataset.k.split('.');s.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(S[a][b])===x.value))});
  const a=tuoi();$('#tuoi').innerHTML=+S.hs.sinh?`<b>${a} tuổi</b> vào năm ${esc(S.hs.nam)}. Tuổi này dùng để xếp nhóm tuổi.`:'Nhập năm sinh để xét podium nhóm tuổi.';
  const pace=S.hs.nhap==='pace';
  $$('[data-pr],[data-mt]').forEach(i=>{const c=i.dataset.pr||i.dataset.mt,loai=i.dataset.pr?'pr':'mt',v=giaTri(S.hs[loai][c],c);
    if(loai==='pr'&&!v){const u=tgBan(KM[c]);i.placeholder=u?'≈ '+(pace?fmt(u.t/KM[c]):fmt(u.t)):(pace?'5:30':c>=21?'1:55:00':'25:00')}else if(!v)i.placeholder='';
    i.title=v?(pace?'Thời gian về đích: '+fmt(v):'Pace: '+fmtPace(v/KM[c])):''});
  const h=heSo(),co=CL.filter(c=>giaTri(S.hs.pr[c],c));
  $('#prGoi').innerHTML=!co.length?'Nhập ít nhất một cự ly. Ô trống sẽ tự ước tính, có dấu ≈.'
    :`${pace?'Pace phút:giây mỗi km':'Thời gian phút:giây cho 5K, 10K và giờ:phút:giây cho 21K, 42K'}. Hệ số sức bền <b>${String(h.e.toFixed(2)).replace('.',',')}</b>${h.tu?' (tính từ '+h.tu+')':''}${h.e>=1.1?': bạn đuối nhiều ở cự ly dài, cần thêm chạy dài.':h.e<=1.06?': sức bền tốt.':'.'}`;
  $('#kmBox').hidden=S.loc.cl!=='trail';
  $('#tomTat').textContent=`${S.hs.gioi==='M'?'Nam':'Nữ'}${+S.hs.sinh?', '+a+' tuổi':''} · ${TEN[S.loc.cl]} · ${S.loc.kieu==='nhom'?'nhóm tuổi':'tổng'}${S.loc.vung?' · '+VUNG[S.loc.vung]:''}`;
  $('#vidu').hidden=!S.viDu;$('#layTapBox').hidden=!tuTap();
  $$('.tabs button').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.tab===UI.tab)))}

/* ---------- Tab 1: Vị trí của tôi ---------- */
function viTri(){
  const cl=S.loc.cl;
  if(!KM[cl])return `<p class="trong">Tổng quan chỉ có cho 5K, 10K, 21K, 42K road. Với ${esc(TEN[cl])}, xem tab Chọn giải podium.</p>`;
  const ds=loc(),gt=S.hs.gioi==='M'?'nam':'nữ';
  if(!ds.length)return `<p class="trong">Không có kết quả ${esc(TEN[cl])} ${gt} nào hợp bộ lọc. Nới bộ lọc năm, vùng hoặc số người tối thiểu.</p>`;
  const t=ds.flatMap(m=>m.t).sort((a,b)=>a-b),N=t.length,B=tgBan(KM[cl]),T=B&&B.t,MT=tgBan(KM[cl],'mt'),Tm=MT&&MT.t;
  const pv=x=>Math.max(0.1,duoi(t,x)/N*100),pvTxt=x=>{const p=pv(x);return 'top '+(p<1?p.toFixed(1).replace('.',','):Math.round(p))+'%'};
  const ss=ds.map(m=>so(m,T)),bas=ss.map(e=>e.ba).sort((a,b)=>a-b),ba2=ss.filter(e=>e.ba2).map(e=>e.ba2).sort((a,b)=>a-b);
  const giaiPod=new Set(ss.filter(e=>T&&(S.loc.kieu==='nhom'?e.hang2<=3:e.hang<=3)).map(e=>e.m.g.k)).size;
  let h=`<div class="figs">${T?`<div class="ban"><b>${fmt(T)}</b><span>${B.uoc?'ước tính từ '+TEN[B.tu]:'thời gian của bạn'}, pace ${fmtPace(T/KM[cl])}</span></div>
    <div><b>${pvTxt(T)}</b><span>nhanh hơn ${(N-duoi(t,T)).toLocaleString('vi')} trên ${N.toLocaleString('vi')} lượt ${gt} về đích</span></div>`:`<div><b>Chưa có thời gian</b><span>nhập thành tích ở khung Hồ sơ</span></div>`}
    ${Tm?`<div class="mt"><b>${pvTxt(Tm)}</b><span>nếu đạt mục tiêu ${fmt(Tm)}</span></div>`:''}
    <div><b>${giaiPod} / ${new Set(ds.map(m=>m.g.k)).size}</b><span>giải bạn đã có thể vào top 3 ${S.loc.kieu==='nhom'?'nhóm tuổi':'tổng '+gt}</span></div></div>`;
  h+=`<h2>Phân bố thời gian về đích ${esc(TEN[cl])} ${gt}</h2><p class="sub">${ds.length} bảng kết quả, ${N.toLocaleString('vi')} lượt về đích${S.loc.vung?' ở '+VUNG[S.loc.vung]:''}. Mỗi cột là số người về đích trong khoảng thời gian đó.</p>
    <div class="key">${T?'<span><i class="r"></i>Bạn</span>':''}${Tm?'<span><i class="m"></i>Mục tiêu</span>':''}</div><div class="fig" id="hist"></div>`;
  /* Thang mốc */
  const moc=[['Top 50%',phanVi(t,.5)],['Top 25%',phanVi(t,.25)],['Top 10%',phanVi(t,.1)],['Top 5%',phanVi(t,.05)],['Top 1%',phanVi(t,.01)],
    ['Hạng 3 tổng (trung vị các giải)',phanVi(bas,.5)],['Hạng 3 tổng (giải dễ nhất)',bas[bas.length-1]]];
  if(ba2.length)moc.push(['Hạng 3 nhóm tuổi của bạn (trung vị)',phanVi(ba2,.5)],['Hạng 3 nhóm tuổi (giải dễ nhất)',ba2[ba2.length-1]]);
  moc.sort((a,b)=>b[1]-a[1]);
  h+=`<div class="sec"><h2>Các mốc để cố gắng</h2><p class="sub">Thời gian và pace cần có cho từng mốc${T?', và bạn còn cách bao nhiêu':''}.</p><div class="scroll"><table class="stack"><thead><tr><th>Mốc</th><th class="n">Thời gian</th><th class="n">Pace</th>${T?'<th class="n">So với bạn</th><th class="n">Mỗi km</th>':''}</tr></thead><tbody>${
    moc.map(([ten,v])=>{const d=T?T-v:0;return `<tr${T&&d<=0?' class="dat"':''}><td>${esc(ten)}</td><td class="n" data-l="Thời gian">${fmt(v)}</td><td class="n" data-l="Pace">${fmtPace(v/KM[cl])}</td>${T?`<td class="n" data-l="So với bạn">${d<=0?'đã đạt':'cần nhanh thêm '+fmt(d)}</td><td class="n" data-l="Mỗi km">${d<=0?'':Math.round(d/KM[cl])+' giây'}</td>`:''}</tr>`}).join('')}</tbody></table></div></div>`;
  /* Theo năm, theo vùng */
  const bang=(nhan,khoa,ten)=>{const nh={};ds.forEach(m=>{const k=khoa(m);(nh[k]=nh[k]||[]).push(m)});
    const r=Object.entries(nh).sort((a,b)=>a[0]<b[0]?-1:1).map(([k,ms])=>{const x=ms.flatMap(m=>m.t).sort((a,b)=>a-b);
      return `<tr><td>${esc(ten(k))}</td><td class="n" data-l="Số giải">${new Set(ms.map(m=>m.g.k)).size}</td><td class="n" data-l="Lượt về đích">${x.length.toLocaleString('vi')}</td><td class="n" data-l="Trung vị">${fmt(phanVi(x,.5))}</td><td class="n" data-l="Top 10%">${fmt(phanVi(x,.1))}</td>${T?`<td class="n" data-l="Bạn đứng">top ${Math.max(1,Math.round(duoi(x,T)/x.length*100))}%</td>`:''}</tr>`}).join('');
    return `<div><h3>${nhan}</h3><div class="scroll"><table class="stack"><thead><tr><th></th><th class="n">Số giải</th><th class="n">Lượt về đích</th><th class="n">Trung vị</th><th class="n">Top 10%</th>${T?'<th class="n">Bạn đứng</th>':''}</tr></thead><tbody>${r}</tbody></table></div></div>`};
  h+=`<div class="sec"><h2>Mặt bằng theo năm và theo vùng</h2><p class="sub">Vùng nào chạy chậm hơn thì dễ có thứ hạng hơn.</p>
    <div style="display:grid;gap:20px">${bang('Theo năm',m=>m.g.ngay.slice(0,4),k=>k)}${bang('Theo vùng',m=>m.g.vung||'',k=>VUNG[k]||k)}</div></div>`;
  setTimeout(()=>veHist(t,T,Tm,cl),0);
  return h}
let roHist=null;
function veHist(t,T,Tm,cl){const box=$('#hist');if(!box)return;
  const ve1=()=>{const W=box.clientWidth,H=box.clientHeight;if(!W)return;
    const buoc={'5':60,'10':120,'21':300,'42':600}[cl],lo=Math.floor(phanVi(t,.003)/buoc)*buoc,hi=Math.ceil(phanVi(t,.995)/buoc)*buoc;
    const nb=Math.max(1,Math.round((hi-lo)/buoc)),dem=new Array(nb).fill(0);t.forEach(v=>{const i=Math.floor((v-lo)/buoc);if(i>=0&&i<nb)dem[i]++});
    const mx=Math.max(...dem),L=8,R=8,TOP=26,BOT=26,w=(W-L-R)/nb,x=v=>L+(v-lo)/(hi-lo)*(W-L-R),y=c=>TOP+(H-TOP-BOT)*(1-c/mx);
    let s=dem.map((c,i)=>{const v0=lo+i*buoc,trong=T&&v0+buoc<=T;return `<rect x="${(L+i*w+1).toFixed(1)}" y="${y(c).toFixed(1)}" width="${Math.max(1,w-2).toFixed(1)}" height="${(H-BOT-y(c)).toFixed(1)}" rx="2" fill="${trong?'var(--trk)':'var(--bar)'}" opacity="${trong?.55:1}"><title>${fmt(v0)}–${fmt(v0+buoc)}: ${c} người</title></rect>`}).join('');
    const nhan=W<520?2:1,tb=buoc*Math.ceil(nb/(W<520?5:9))*nhan/nhan;
    for(let v=Math.ceil(lo/tb)*tb;v<=hi;v+=tb)s+=`<text x="${x(v)}" y="${H-6}" text-anchor="middle">${fmt(v)}</text>`;
    /* Hai vạch gần nhau thì nhãn vạch trái canh phải, nhãn vạch phải canh trái để không đè */
    const gan=T&&Tm&&Math.abs(x(T)-x(Tm))<150;
    const vach=(v,cls,mau,nhanTxt,dash,ben)=>{if(!v||v<lo||v>hi)return '';const X=x(v);
      const anc=gan?(ben?'end':'start'):X>W-80?'end':X<80?'start':'middle',dx=gan?(ben?-5:5):0;
      return `<line x1="${X}" x2="${X}" y1="${TOP-4}" y2="${H-BOT}" stroke="${mau}" stroke-width="2.5"${dash?' stroke-dasharray="5 4"':''}/><text class="${cls}" x="${X+dx}" y="${TOP-10}" text-anchor="${anc}">${nhanTxt}</text>`};
    s+=vach(Tm,'mt','var(--p2)','Mục tiêu '+fmt(Tm),true,Tm<T)+vach(T,'ban','var(--trk)','Bạn '+fmt(T),false,T<Tm);
    box.innerHTML=`<svg role="img" aria-label="Phân bố thời gian về đích">${s}</svg>`};
  if(roHist)roHist.disconnect();roHist=new ResizeObserver(ve1);roHist.observe(box);ve1()}

/* ---------- Tab 2: Chọn giải podium ---------- */
function chonGiai(){
  const cl=S.loc.cl,trail=cl==='trail',nhom=S.loc.kieu==='nhom',gt=S.hs.gioi==='M'?'nam':'nữ',kieu=nhom?'nhóm tuổi':'tổng '+gt;
  const ds=loc();if(!ds.length)return `<p class="trong">Không có giải nào hợp bộ lọc.</p>`;
  if(nhom&&!+S.hs.sinh)return `<p class="trong">Nhập năm sinh ở khung Hồ sơ để xét podium nhóm tuổi.</p>`;
  const ss=ds.map(m=>{const B=trail?null:tgBan(m.km);const e=so(m,B&&B.t);e.T=B&&B.t;e.v=nhom?e.ba2:e.ba;e.h=nhom?e.hang2:e.hang;e.nv=nhom?e.nn:e.n;return e}).filter(e=>e.v!=null);
  if(!ss.length)return `<p class="trong">Các giải hợp bộ lọc không ghi nhóm tuổi phù hợp với ${tuoi()} tuổi. Thử Podium tổng.</p>`;
  if(!trail&&!ss[0].T)return `<p class="trong">Nhập thành tích ở khung Hồ sơ để so với các giải.</p>`;
  const cs={};ss.forEach(e=>{const k=e.m.g.chuoi+'|'+(e.m.cl||e.m.ten);(cs[k]=cs[k]||{ed:[]}).ed.push(e)});
  const C=Object.values(cs);C.forEach(c=>{c.ed.sort((a,b)=>a.m.g.ngay<b.m.g.ngay?-1:1);c.z=c.ed[c.ed.length-1];c.pod=trail?0:c.ed.filter(e=>e.h<=3).length;
    const r=c.ed.map(e=>trail?e.nv:e.T/e.v).sort((a,b)=>a-b);c.tl=r[r.length>>1]});
  C.sort((a,b)=>trail?a.tl-b.tl:(b.pod/b.ed.length-a.pod/a.ed.length)||(a.tl-b.tl));
  let h='';
  if(!trail){
    const co=C.filter(c=>c.pod).length,hien=UI.het?C:C.slice(0,12),rel=cl==='khac';
    h+=`<h2>${co?`${co} giải bạn đã có thể vào top 3 ${kieu}`:`Chưa giải nào bạn vào top 3 ${kieu}, đây là những giải gần nhất`}</h2>
      <p class="sub">Mỗi dòng là một giải, mỗi chấm là thời gian người về hạng 3 ${esc(kieu)} của một năm. Chấm bên phải vạch đỏ là năm đó bạn đã vào top 3.${rel?' Cự ly khác nhau nên trục tính theo phần trăm so với thời gian ước tính của bạn ở đúng cự ly đó.':''}</p>
      <div class="key"><span><i class="r"></i>Bạn</span><span><i class="w"></i>Năm đó bạn vào top 3</span><span><i></i>Chưa vào top 3</span></div>`;
    /* Trục: tỉ lệ thời gian hạng 3 / thời gian của bạn ở đúng cự ly đó; cự ly chuẩn thì ghi nhãn bằng thời gian */
    const r=hien.flatMap(c=>c.ed.map(e=>e.v/e.T)).concat(1).sort((a,b)=>a-b),lo=Math.min(r[0],1)*.97,hi=Math.min(r[r.length-1],1.6)*1.03;
    const X=v=>Math.max(1,Math.min(99,(v-lo)/(hi-lo)*100)),T0=hien[0].ed[0].T,hep=innerWidth<640;
    let tk='';if(rel){for(let p=Math.ceil(lo*10)/10;p<=hi;p+=.1)if(Math.abs(X(p)-X(1))>(hep?14:9))tk+=`<span class="tick" style="left:${X(p)}%">${p<1?'−':'+'}${Math.round(Math.abs(p-1)*100)}%</span>`}
    else{const sp=(hi-lo)*T0,b=[60,120,300,600,900,1800,3600].find(s=>sp/s<=(hep?4:7))||3600;for(let v=Math.ceil(lo*T0/b)*b;v<=hi*T0;v+=b)if(Math.abs(X(v/T0)-X(1))>(hep?14:9))tk+=`<span class="tick" style="left:${X(v/T0)}%">${fmt(v)}</span>`}
    h+=`<div class="lan ax"><div class="nm"></div><div class="trk">${tk}<span class="vachlb" style="left:${X(1)}%">Bạn${rel?'':' '+fmt(T0)}</span></div><div class="rs"></div></div>`;
    h+=hien.map(c=>{const z=c.z,g=z.m.g;
      const dots=c.ed.map(e=>`<i class="dot${e.h<=3?' win':''}" style="left:${X(e.v/e.T)}%" title="${esc(e.m.g.ngay.slice(0,4))}: hạng 3 ${esc(kieu)} ${fmt(e.v)}, ${e.nv} người. Bạn ${fmt(e.T)}, khoảng hạng ${e.h}"><em>'${esc(e.m.g.ngay.slice(2,4))}</em></i>`).join('');
      return `<div class="lan"><div class="nm"><b title="${esc(g.ten)}">${esc(ngan(g.ten))}</b><span>${esc(z.m.cl?TEN[z.m.cl]:kmTen(z.m.km))} · ${esc(thang(g.ngay))}${g.vung?' · '+esc(VUNG[g.vung]):''}</span></div>
        <div class="trk"><i class="vach" style="left:${X(1)}%"></i>${dots}</div>
        <div class="rs${c.pod?' ok':''}"><b>${c.pod}/${c.ed.length}</b><span>năm top 3<br>gần nhất hạng ${z.h}</span></div></div>`}).join('');
    if(C.length>12)h+=`<button type="button" class="more" id="het">${UI.het?'Thu gọn':`Xem cả ${C.length} giải`}</button>`;
  }else h+=`<h2>Các giải trail ${esc(gt)}</h2><p class="sub">Thành tích road không quy đổi sang trail được vì mỗi đường có độ dốc khác nhau. Bảng dưới cho mốc từng giải để bạn so với thời gian trail của mình ở giải tương tự. Xếp theo số người ít trước.</p>`;
  /* Bảng chi tiết */
  const eds=C.flatMap(c=>c.ed.slice().reverse()),H=trail?['Giải','Cự ly','Về đích','Nhất','Hạng 3','Top 10%','Trung vị','Nhóm tuổi của bạn','Hạng 3 nhóm']
    :['Giải','Cự ly','Về đích','Nhất','Hạng 3','Nhóm tuổi của bạn','Hạng 3 nhóm','Bạn khoảng hạng'];
  const dong=e=>{const g=e.m.g,c=trail?[kmTen(e.m.km),e.n,fmt(e.nhat),fmt(e.ba),fmt(e.p10),fmt(e.tv),e.nhom?e.nhom+' ('+e.nn+')':'không ghi',e.ba2?fmt(e.ba2):'']
      :[e.m.cl?TEN[e.m.cl]:kmTen(e.m.km),e.n,fmt(e.nhat),fmt(e.ba),e.nhom?e.nhom+' ('+e.nn+')':'không ghi',e.ba2?fmt(e.ba2):'',(e.hang?e.hang+' tổng':'')+(e.hang2?', '+e.hang2+' nhóm':'')];
    return `<tr${!trail&&e.h<=3?' class="pod"':''}><td>${g.url?`<a href="${esc(g.url)}" target="_blank" rel="noopener">${esc(ngan(g.ten))}</a>`:esc(ngan(g.ten))}<br><span class="hint">${esc(ngayVN(g.ngay))}${g.vung?' · '+esc(VUNG[g.vung]):''}</span></td>${c.map((v,i)=>`<td data-l="${esc(H[i+1])}"${i>0&&i<(trail?6:4)?' class="n"':''}>${esc(v)}</td>`).join('')}</tr>`};
  h+=`<div class="sec"><h2>${trail?'':'Chi tiết từng năm'}</h2><div class="scroll"><table class="stack"><thead><tr>${H.map((x,i)=>`<th${i>1&&i<(trail?7:5)?' class="n"':''}>${esc(x)}</th>`).join('')}</tr></thead><tbody>${eds.slice(0,UI.het?9999:80).map(dong).join('')}</tbody></table></div>${eds.length>80&&!UI.het?`<p class="hint">Đang hiện 80 trên ${eds.length} dòng.</p>`:''}</div>`;
  return h}

/* ---------- Tab 3: Sắp diễn ra ---------- */
function sapDienRa(){
  if(LICH_LOI)return `<p class="trong">Không tải được Lịch giải chạy.</p>`;
  if(!LICH){fetch('../giai/du-lieu.json',{cache:'no-cache'}).then(r=>r.json()).then(x=>{LICH=x;if(UI.tab==='sap-dien-ra')ve()}).catch(()=>{LICH_LOI=true;ve()});return `<p class="trong">Đang tải Lịch giải chạy…</p>`}
  const nhom=S.loc.kieu==='nhom',gt=S.hs.gioi==='M'?'nam':'nữ';
  /* Gom kết quả cũ theo khoá giải */
  const theoChuoi={};M.forEach(m=>{if(m.gioi===S.hs.gioi&&(m.g.loai==='road'||m.g.loai==='trail')){const k=m.g.loai+'|'+m.g.chuoi;(theoChuoi[k]=theoChuoi[k]||[]).push(m)}});
  /* Ghép tên: chỉ so chữ đặc trưng (địa danh, tên riêng), bỏ chữ chung như Half, Marathon, Run, Night, Trail */
  const RIENG=k=>new Set(k.split(' ').filter(w=>w&&!CHUNG.has(w)));
  const khoa=Object.keys(theoChuoi).map(k=>[k,RIENG(k.split('|')[1])]);
  const timChuoi=(ten,loai)=>{const k=loai+'|'+chuoi(ten);if(theoChuoi[k])return k;const a=RIENG(chuoi(ten));let tot=null,max=0;
    for(const [k2,b] of khoa){if(!k2.startsWith(loai+'|'))continue;let chung=0;a.forEach(x=>{if(b.has(x))chung++});const j=chung/(a.size+b.size-chung||1);
      if(chung>=Math.min(2,a.size,b.size)&&chung>=1&&j>=.75&&j>max){max=j;tot=k2}}return tot};
  const sap=(LICH.giai||[]).filter(g=>(g.loai==='road'||g.loai==='trail')&&(g.den||g.ngay)>=HOM_NAY&&(!S.loc.vung||g.vung===S.loc.vung));
  let khop=0;
  const the=sap.map(g=>{const k=timChuoi(g.ten,g.loai);if(!k)return null;khop++;
    const ms=theoChuoi[k],kms=(g.km||[]).length?g.km:[...new Set(ms.map(m=>m.km))];
    const dong=kms.map(km=>{const cu=ms.filter(m=>Math.abs(m.km-km)/km<0.06).sort((a,b)=>a.g.ngay<b.g.ngay?-1:1);if(!cu.length)return null;
      const z=cu[cu.length-1],B=z.g.loai==='road'?tgBan(z.km):null,e=so(z,B&&B.t);return {km,z,e,T:B&&B.t,nam:cu.length}}).filter(Boolean);
    if(!dong.length)return null;
    const pod=dong.some(d=>d.T&&(nhom?d.e.hang2<=3:d.e.hang<=3));
    return {g,dong,pod,cu:dong[0].z.g}}).filter(Boolean);
  const hien=the.filter(x=>!UI.chiPod||x.pod);
  let h=`<h2>Giải sắp tới có số liệu những năm trước</h2><p class="sub">Lấy từ Lịch giải chạy (${sap.length} giải ${S.loc.vung?'ở '+VUNG[S.loc.vung]:'road và trail'} sắp diễn ra), ghép với kết quả các năm trước theo tên giải. ${khop} giải ghép được. Số liệu là của lần tổ chức gần nhất, ${gt}.</p>
    <label class="chk"><input type="checkbox" id="chiPod"${UI.chiPod?' checked':''}>Chỉ giải bạn đã có thể vào top 3 ${nhom?'nhóm tuổi':'tổng'}</label>`;
  if(!hien.length)return h+`<p class="trong">${the.length?'Chưa giải sắp tới nào bạn vào top 3 với thành tích hiện tại.':'Chưa giải sắp tới nào ghép được với kết quả năm trước.'}</p>`;
  h+=hien.map(({g,dong,pod,cu})=>{const d=new Date(g.ngay+'T00:00:00'),url=(g.link&&g.link[0]&&g.link[0].url)||'';
    return `<article class="card${pod?' pod':''}"><div class="ngay"><b>${d.getDate()}</b><small>th${d.getMonth()+1}<br>${d.getFullYear()}</small></div><div>
      <h3>${url?`<a href="${esc(url)}" target="_blank" rel="noopener">${esc(g.ten)}</a>`:esc(g.ten)}</h3>
      <p class="meta">${esc(g.noi||'')}${g.vung?' · '+esc(VUNG[g.vung]||''):''}<br>So với: ${cu.url?`<a href="${esc(cu.url)}" target="_blank" rel="noopener">${esc(ngan(cu.ten))}</a>`:esc(ngan(cu.ten))} (${esc(ngayVN(cu.ngay))})</p>${pod?`<span class="tag xanh">Bạn đã có thể vào top 3 ${nhom?'nhóm tuổi':'tổng'}</span>`:''}
      <div class="scroll"><table class="ckl"><thead><tr><th>Cự ly</th><th class="n">Năm trước</th><th class="n">Về đích</th><th class="n">Hạng 3 tổng</th><th class="n">Hạng 3 nhóm</th><th class="n">Bạn</th></tr></thead><tbody>${
        dong.map(({km,z,e,T})=>`<tr${T&&(nhom?e.hang2<=3:e.hang<=3)?' class="pod"':''}><td>${esc(kmTen(km))}</td><td class="n">${esc(z.g.ngay.slice(0,4))}</td><td class="n">${e.n}</td><td class="n">${fmt(e.ba)}</td><td class="n">${e.ba2?fmt(e.ba2)+' ('+e.nn+')':'–'}</td><td class="n">${T?fmt(T)+', hạng '+e.hang+(e.hang2?' / '+e.hang2:''):'–'}</td></tr>`).join('')}</tbody></table></div></div></article>`}).join('');
  return h}

/* ---------- Tab 4: Lịch sử ---------- */
function moc(cl,t){const ds=loc({cl,tu:0,den:0,vung:'',toiThieu:0,coNhom:false,noiBo:false}),x=ds.flatMap(m=>m.t);let nhanh=0;x.forEach(v=>{if(v<t)nhanh++});return {pv:x.length?nhanh/x.length*100:null,n:x.length}}
function lichSu(){
  const co=CL.filter(c=>giaTri(S.hs.pr[c],c));
  let h=`<h2>Lịch sử thành tích</h2><p class="sub">Mỗi lần ghi nhận lưu thành tích hiện tại (chỉ cự ly bạn nhập, không lấy số ước tính) và bạn đứng top bao nhiêu phần trăm ${S.hs.gioi==='M'?'nam':'nữ'} trên toàn bộ dữ liệu road. ${SYNC&&SYNC.state==='ok'?'Đã lưu lên tài khoản Google, mở ở máy khác vẫn thấy.':'Đăng nhập Google (nút trên cùng) để lưu lên mạng; chưa đăng nhập thì chỉ lưu trên máy này.'}</p>
    <div class="ls"><button class="btn chinh" type="button" id="ghi"${co.length?'':' disabled'}>Ghi nhận hôm nay</button><span class="hint">${co.length?'Sẽ lưu: '+co.map(c=>TEN[c]+' '+fmt(giaTri(S.hs.pr[c],c))).join(', '):'Nhập thành tích ở khung Hồ sơ trước.'}</span></div>`;
  const ls=S.ls.slice().sort((a,b)=>a.d<b.d?1:-1);
  if(!ls.length)return h+`<p class="trong">Chưa có lần ghi nhận nào. Mỗi khi có thành tích mới (giải, chạy thử hết sức), sửa ở khung Hồ sơ rồi bấm Ghi nhận hôm nay để theo dõi tiến bộ.</p>`;
  h+=`<div class="key">${CL.filter(c=>ls.some(x=>x.cl===c)).map((c,i)=>`<span><i style="background:${MAU[i]};border-color:${MAU[i]}"></i>${TEN[c]}</span>`).join('')}</div><div class="fig" id="lsFig" style="height:230px"></div>`;
  h+=`<div class="scroll"><table class="stack"><thead><tr><th>Ngày</th><th>Cự ly</th><th class="n">Thời gian</th><th class="n">Pace</th><th class="n">Lúc đó đứng</th><th class="n">Hôm nay đứng</th><th></th></tr></thead><tbody>${
    ls.map(x=>{const now=moc(x.cl,x.t).pv;return `<tr><td>${esc(ngayVN(x.d))}</td><td data-l="Cự ly">${esc(TEN[x.cl])}</td><td class="n" data-l="Thời gian">${fmt(x.t)}</td><td class="n" data-l="Pace">${fmtPace(x.t/KM[x.cl])}</td><td class="n" data-l="Lúc đó đứng">${x.pv!=null?'top '+Math.max(1,Math.round(x.pv))+'%':''}</td><td class="n" data-l="Hôm nay đứng">${now!=null?'top '+Math.max(1,Math.round(now))+'%':''}</td><td><button class="xoa" type="button" data-xoa="${esc(x.d+'|'+x.cl)}">Xoá</button></td></tr>`}).join('')}</tbody></table></div>`;
  setTimeout(()=>veLs(ls),0);
  return h}
const MAU=['var(--trk)','var(--p2)','var(--p3)','var(--warn)'];
let roLs=null;
function veLs(ls){const box=$('#lsFig');if(!box)return;
  const ve1=()=>{const W=box.clientWidth,H=box.clientHeight;if(!W)return;
    const ds=ls.filter(x=>x.pv!=null),t=ds.map(x=>Date.parse(x.d)),t0=Math.min(...t),t1=Math.max(...t,t0+864e5*30),pmax=Math.min(100,Math.max(...ds.map(x=>x.pv))*1.15+1);
    const L=44,R=12,TOP=10,BOT=26,x=d=>L+(Date.parse(d)-t0)/(t1-t0)*(W-L-R),y=p=>TOP+(p/pmax)*(H-TOP-BOT);
    let s='';for(const p of [.25,.5,.75,1].map(f=>Math.max(1,Math.round(pmax*f)))){s+=`<line x1="${L}" x2="${W-R}" y1="${y(p)}" y2="${y(p)}" stroke="var(--line)"/><text x="${L-6}" y="${y(p)+4}" text-anchor="end">top ${p}%</text>`}
    s+=`<text x="${L}" y="${H-6}">${esc(ngayVN(new Date(t0).toISOString().slice(0,10)))}</text><text x="${W-R}" y="${H-6}" text-anchor="end">${esc(ngayVN(new Date(t1).toISOString().slice(0,10)))}</text>`;
    CL.filter(c=>ds.some(x=>x.cl===c)).forEach((c,i)=>{const p=ds.filter(x=>x.cl===c).sort((a,b)=>a.d<b.d?-1:1),m=MAU[CL.filter(c2=>ds.some(x=>x.cl===c2)).indexOf(c)];
      s+=`<polyline fill="none" stroke="${m}" stroke-width="2.5" points="${p.map(x2=>x(x2.d).toFixed(1)+','+y(x2.pv).toFixed(1)).join(' ')}"/>`+p.map(x2=>`<circle cx="${x(x2.d)}" cy="${y(x2.pv)}" r="5" fill="${m}" stroke="var(--bg)" stroke-width="2"><title>${TEN[c]} ${fmt(x2.t)}, top ${Math.round(x2.pv)}% (${ngayVN(x2.d)})</title></circle>`).join('')});
    box.innerHTML=`<svg role="img" aria-label="Thứ hạng phần trăm theo thời gian, càng lên trên càng tốt">${s}</svg>`};
  if(roLs)roLs.disconnect();roLs=new ResizeObserver(ve1);roLs.observe(box);ve1()}

/* ---------- Vẽ ---------- */
function ve(){veHoSo();if(!D)return;okCache={};
  const f={'vi-tri':viTri,'chon-giai':chonGiai,'sap-dien-ra':sapDienRa,'lich-su':lichSu}[UI.tab]||viTri;
  try{$('#noiDung').innerHTML=f()}catch(e){console.error(e);$('#noiDung').innerHTML=`<p class="trong">Lỗi hiển thị: ${esc(e.message)}</p>`}}
let hen=null;const veSau=()=>{clearTimeout(hen);hen=setTimeout(ve,180)};
const doi=fn=>{fn();S.viDu=false;luu();veSau()};

/* ---------- Sự kiện ---------- */
$$('.seg').forEach(s=>s.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const [a,k]=s.dataset.k.split('.');
  if(a==='hs'&&k==='nhap'&&S.hs.nhap!==b.value){/* đổi cách nhập: quy đổi luôn số đã nhập */
    for(const loai of ['pr','mt'])for(const c of CL){const v=giaTri(S.hs[loai][c],c);if(v)S.hs[loai][c]=b.value==='pace'?fmt(v/KM[c]):fmt(v)}
    S.hs.nhap=b.value;dongBo();luu();ve();return}
  S[a][k]=b.value;UI.het=false;if(a==='hs')S.viDu=false;luu();ve()}));
$('#sinh').addEventListener('input',e=>doi(()=>{S.hs.sinh=e.target.value?+e.target.value:''}));
$('#namThi').addEventListener('input',e=>{const v=+e.target.value;if(v>2000&&v<2100)doi(()=>{S.hs.nam=v})});
$('#mu').addEventListener('change',e=>doi(()=>{S.hs.mu=e.target.value}));
$$('[data-pr]').forEach(i=>i.addEventListener('input',()=>doi(()=>{S.hs.pr[i.dataset.pr]=i.value.trim()})));
$$('[data-mt]').forEach(i=>i.addEventListener('input',()=>doi(()=>{S.hs.mt[i.dataset.mt]=i.value.trim()})));
for(const [id,k] of [['tu','tu'],['den','den'],['vung','vung'],['toiThieu','toiThieu'],['km','km']])$('#'+id).addEventListener('change',e=>{S.loc[k]=['tu','den','toiThieu'].includes(k)?+e.target.value:e.target.value;
  if(k==='tu'&&S.loc.den&&S.loc.tu>S.loc.den)S.loc.den=S.loc.tu;if(k==='den'&&S.loc.tu>S.loc.den)S.loc.tu=S.loc.den;dongBo();luu();ve()});
$('#coNhom').addEventListener('change',e=>{S.loc.coNhom=e.target.checked;luu();ve()});
$('#noiBo').addEventListener('change',e=>{S.loc.noiBo=e.target.checked;luu();ve()});
$('#datLai').addEventListener('click',()=>{S.loc={...trong().loc,cl:S.loc.cl};dongBo();luu();ve()});
$('#layTap').addEventListener('click',()=>{const x=tuTap();if(!x)return;S.hs={...S.hs,...x.hs,pr:{...x.hs.pr},mt:{...x.hs.mt},nhap:'tg'};S.viDu=false;dongBo();luu();ve()});
$$('.tabs button').forEach(b=>b.addEventListener('click',()=>{UI.tab=b.dataset.tab;UI.het=false;luuUI();history.replaceState(null,'','#/'+UI.tab);ve()}));
$('#noiDung').addEventListener('click',e=>{const t=e.target;
  if(t.id==='het'){UI.het=!UI.het;ve();return}
  if(t.id==='ghi'){const d=HOM_NAY;for(const c of CL){const v=giaTri(S.hs.pr[c],c);if(!v)continue;const m=moc(c,v);
      S.ls=S.ls.filter(x=>!(x.d===d&&x.cl===c));S.ls.push({d,cl:c,t:Math.round(v),pv:m.pv==null?null:Math.round(m.pv*10)/10,n:m.n})}
    S.viDu=false;luu();ve();return}
  if(t.dataset.xoa){const [d,c]=t.dataset.xoa.split('|');if(confirm('Xoá lần ghi nhận '+TEN[c]+' ngày '+ngayVN(d)+'?')){S.ls=S.ls.filter(x=>!(x.d===d&&x.cl===c));luu();ve()}}});
$('#noiDung').addEventListener('change',e=>{if(e.target.id==='chiPod'){UI.chiPod=e.target.checked;luuUI();ve()}});
const tuHash=()=>{const h=location.hash.replace(/^#\/?/,'');if(['vi-tri','chon-giai','sap-dien-ra','lich-su'].includes(h)){UI.tab=h;luuUI()}};
addEventListener('hashchange',()=>{tuHash();ve()});
if(innerWidth<960&&!S.viDu)$('#ben').open=false;
tuHash();dongBo();veHoSo();
taiDuLieu()
  .catch(e=>{$('#src').textContent='Không tải được dữ liệu kết quả ('+e.message+').';$('#noiDung').innerHTML='<p class="trong">Không tải được du-lieu.json.</p>'});
})();
