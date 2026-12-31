// The setup page. English and Turkish, chosen by the language of the phone. No files from the internet: the phone has none while it is connected here.
#pragma once
static const char PAGE[] = R"HTML(<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>House Caretaker setup</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0 auto;padding:14px 14px 90px;max-width:560px;background:#0e141b;color:#e6edf3;font:16px/1.45 system-ui,sans-serif}
h1{font-size:20px;margin:4px 0 2px}h2{font-size:17px;margin:0 0 6px}p{margin:6px 0;color:#a9b7c4}
section{background:#17202a;border-radius:14px;padding:14px;margin:12px 0}
.row{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-top:1px solid #24303c}.row:first-of-type{border:0}
.row b{font-variant-numeric:tabular-nums;text-align:right}.ok{color:#4cd08a}.no{color:#ff9d5c}
button{font:inherit;font-weight:600;min-height:48px;padding:10px 14px;border:0;border-radius:11px;background:#2b6fd6;color:#fff;margin:6px 6px 0 0;touch-action:manipulation}
button.hold{background:#2c3a48;touch-action:none;user-select:none;-webkit-user-select:none}button.on{background:#d98a1f}button.small{background:#2c3a48;min-height:44px}
label{display:block;margin:8px 0}input{font:inherit;width:110px;padding:9px;border-radius:9px;border:1px solid #3a4957;background:#0e141b;color:inherit;margin-left:8px}
#stop{position:fixed;left:0;right:0;bottom:0;margin:0;border-radius:0;min-height:66px;background:#d63c3c;font-size:20px}
#msg{min-height:24px;margin-top:10px;font-weight:600;color:#ffd27a}#gone{display:none;background:#5a2323;padding:10px 14px;border-radius:11px}
.warn{color:#ffb27a}
</style>
<h1 data-t="title"></h1><p data-t="intro"></p><div id="gone" data-t="gone"></div>
<section><h2 data-t="s1"></h2><p data-t="s1p"></p><div id="sens"></div></section>
<section><h2 data-t="s2"></h2><p data-t="s2p"></p><button data-do="assign&side=0" data-t="left"></button><button data-do="assign&side=1" data-t="right"></button><button class="small" data-do="scan" data-t="scan"></button><div id="msg"></div><div id="sv"></div></section>
<section><h2 data-t="s3"></h2><p class="warn" data-t="s3p"></p>
<button class="hold" data-spin="side=0&way=1" data-t="lf"></button><button class="hold" data-spin="side=1&way=1" data-t="rf"></button><p data-t="swapp"></p>
<button class="small" data-do="swap&side=0" data-t="swapl"></button><button class="small" data-do="swap&side=1" data-t="swapr"></button>
<p data-t="meas"></p><button data-do="measure" data-t="measure"></button><div id="mres"></div></section>
<section><h2 data-t="s4"></h2><p data-t="s4p"></p><label><span data-t="wheel"></span><input id="wheel" inputmode="decimal"></label><label><span data-t="track"></span><input id="track" inputmode="decimal"></label><button class="small" id="save" data-t="save"></button><span id="saved" class="ok"></span></section>
<section><h2 data-t="s5"></h2><p data-t="s5p"></p><button data-do="floor" data-t="floor"></button><div id="fres"></div></section>
<section><h2 data-t="s6"></h2><div id="list"></div><p data-t="code"></p><h1 id="code"></h1><button data-do="finish" id="fin"></button></section>
<button id="stop" data-t="stop"></button>
<script>
const L={en:{title:"House Caretaker: setup",intro:"Work from top to bottom. The page shows live values.",gone:"No contact with the board. Are you still on its Wi-Fi?",
s1:"1. Sensors",s1p:"Hold your hand in front of each laser, tilt the board, clap next to each microphone. The value has to follow.",front:"Front laser",fl:"Left stair laser",fr:"Right stair laser",tilt:"Tilt",ml:"Left microphone",mr:"Right microphone",clap:"Last sound from",bat:"Battery (board / servo)",none:"not found",left_:"left",right_:"right",ahead:"ahead",
s2:"2. Give the servos their numbers",s2p:"Plug in ONE servo only, switch on, press its button. Switch off, unplug it, do the same with the other one. Then plug in both and press Look.",left:"This is the LEFT one",right:"This is the RIGHT one",scan:"Look",
s3:"3. Turn the wheels",s3p:"Wheels off the floor! Hold the button: the wheel must roll FORWARD. Let go: it stops.",lf:"Hold: left forward",rf:"Hold: right forward",swapp:"Rolls backward? Then press:",swapl:"Swap left",swapr:"Swap right",meas:"Both right? Then the board measures both wheels in the air, about 12 seconds.",measure:"Measure the wheels",
s4:"4. Sizes",s4p:"Measure with a ruler.",wheel:"Wheel diameter, mm",track:"Middle of the left tyre to middle of the right tyre, mm",save:"Save",saved:"saved",
s5:"5. Floor",s5p:"Robot on its wheels, on a flat light floor, no edge near. Until this is done it will not drive forward.",floor:"Measure the floor",
s6:"6. Ready?",code:"The phone app asks for this code when it connects:",fin:"Finish and start the robot",anyway:"Something is missing. Start anyway",stop:"STOP",
c:["Both servos answer","All three lasers","Tilt sensor lies flat","Both microphones","Battery reading agrees with the servos","Wheels measured","Floor measured"],
m:["","Working…","Found: ","Saved. Switch off before you unplug it.","More than one servo has the same number, or two are plugged in. Plug in one only.","No servo answers. Is the switch on? Plug and fuse?","The board does not even hear itself. Check the two 1 kΩ resistors and the wires on 17 and 18.","The answer is garbled. Check ground and the data wire.","The servo sees too little voltage. Charge the battery; is the switch on?","The servo did not keep the setting. Try again.","Turning","Stopped","Wheels measured.","A wheel does not turn. Is it blocked?","The wheel runs unevenly. Does something rub?"],
f:["","Hold still…","Floor measured.","The two floor lasers do not agree or see nothing. They have to look straight down, 40 to 90 mm above the floor."]},
tr:{title:"House Caretaker: kurulum",intro:"Yukarıdan aşağı ilerleyin. Değerler canlıdır.",gone:"Kartla bağlantı yok. Telefon hâlâ kartın Wi-Fi ağında mı?",
s1:"1. Sensörler",s1p:"Her lazerin önüne elinizi tutun, kartı eğin, her mikrofonun yanında el çırpın. Değer değişmeli.",front:"Ön lazer",fl:"Sol merdiven lazeri",fr:"Sağ merdiven lazeri",tilt:"Eğim",ml:"Sol mikrofon",mr:"Sağ mikrofon",clap:"Son sesin yönü",bat:"Pil (kart / servo)",none:"bulunamadı",left_:"sol",right_:"sağ",ahead:"karşı",
s2:"2. Servolara numara ver",s2p:"YALNIZ BİR servo takın, anahtarı açın, onun düğmesine basın. Anahtarı kapatın, çıkarın, diğeriyle aynısını yapın. Sonra ikisini takıp Ara'ya basın.",left:"Bu SOL servo",right:"Bu SAĞ servo",scan:"Ara",
s3:"3. Tekerleri çevir",s3p:"Tekerler havada olsun! Düğmeyi basılı tutun: teker İLERİ dönmeli. Bırakınca durur.",lf:"Basılı tut: sol ileri",rf:"Basılı tut: sağ ileri",swapp:"Geri dönüyorsa basın:",swapl:"Solu çevir",swapr:"Sağı çevir",meas:"İkisi de doğruysa kart tekerleri havada ölçer, yaklaşık 12 saniye.",measure:"Tekerleri ölç",
s4:"4. Ölçüler",s4p:"Cetvelle ölçün.",wheel:"Teker çapı, mm",track:"Sol lastiğin ortasından sağ lastiğin ortasına, mm",save:"Kaydet",saved:"kaydedildi",
s5:"5. Zemin",s5p:"Robot tekerlerinin üstünde, düz ve açık renk zeminde, kenardan uzakta dursun. Bu yapılmadan ileri gitmez.",floor:"Zemini ölç",
s6:"6. Hazır mı?",code:"Telefon uygulaması bağlanırken bu kodu sorar:",fin:"Bitir ve robotu başlat",anyway:"Eksik var, yine de başlat",stop:"DUR",
c:["İki servo da cevap veriyor","Üç lazer de çalışıyor","Eğim sensörü düz duruyor","İki mikrofon da duyuyor","Pil ölçümü servolarla uyuşuyor","Tekerler ölçüldü","Zemin ölçüldü"],
m:["","Çalışıyor…","Bulunan: ","Kaydedildi. Çıkarmadan önce anahtarı kapatın.","Aynı numarada iki servo var ya da ikisi birden takılı. Yalnız birini takın.","Servo cevap vermiyor. Anahtar açık mı? Fiş ve sigorta?","Kart kendi sesini bile duymuyor. İki 1 kΩ direnci, 17 ve 18 kablolarını kontrol edin.","Cevap bozuk geliyor. GND ve veri kablosunu kontrol edin.","Servoya az voltaj geliyor. Pili şarj edin; anahtar açık mı?","Servo ayarı kaydetmedi. Tekrar deneyin.","Dönüyor","Durdu","Tekerler ölçüldü.","Teker dönmüyor. Sıkışmış mı?","Teker düzensiz dönüyor. Bir yere sürtüyor mu?"],
f:["","Kıpırdatmayın…","Zemin ölçüldü.","İki zemin lazeri uyuşmuyor ya da görmüyor. Dümdüz aşağı, zeminden 40-90 mm yukarıdan bakmalılar."]}};
const tr=(navigator.language||"").startsWith("tr"),T=L[tr?"tr":"en"],$=i=>document.getElementById(i);document.documentElement.lang=tr?"tr":"en";
document.querySelectorAll("[data-t]").forEach(e=>e.textContent=T[e.dataset.t]);
const post=b=>fetch("/do",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:b}).catch(()=>{});
document.querySelectorAll("[data-do]").forEach(e=>e.onclick=()=>post("a="+e.dataset.do));
let held=null;const let_go=()=>{if(!held)return;held.classList.remove("on");held=null};
document.querySelectorAll("[data-spin]").forEach(e=>{e.oncontextmenu=x=>x.preventDefault();
 e.onpointerdown=async()=>{if(held)return;held=e;e.classList.add("on");while(held===e){await post("a=spin&"+e.dataset.spin);await new Promise(r=>setTimeout(r,120))}post("a=stop")}});
["pointerup","pointercancel","blur"].forEach(k=>addEventListener(k,let_go));document.addEventListener("visibilitychange",let_go);
$("stop").onpointerdown=()=>{let_go();post("a=stop")};
$("save").onclick=async()=>{const n=i=>$(i).value.replace(",",".");await post("a=size&wheel="+n("wheel")+"&track="+n("track"));$("saved").textContent=T.saved;setTimeout(()=>$("saved").textContent="",2000)};
const row=(a,b,ok)=>`<div class="row"><span>${a}</span><b class="${ok?"ok":"no"}">${b}</b></div>`;
let micSeen=[0,0],filled=0,fails=0;
async function tick(){try{
 const c=new AbortController(),t=setTimeout(()=>c.abort(),2500),s=await(await fetch("/s",{signal:c.signal,cache:"no-store"})).json();clearTimeout(t);fails=0;$("gone").style.display="none";
 const mm=i=>s.fresh[i]?(s.mm[i]>2000?"> 2000":s.mm[i])+" mm":T.none;
 s.mic.forEach((v,i)=>{if(v>.02)micSeen[i]=1});
 const bar=v=>"▮".repeat(Math.max(0,Math.min(10,Math.round(10+Math.log10(v+1e-5)*3))))||"·";
 const v=s.sv.find(x=>x.on),agree=v&&Math.abs(v.v-s.bat)<.35;
 $("sens").innerHTML=row(T.front,mm(0),s.fresh[0])+row(T.fl,mm(1),s.fresh[1])+row(T.fr,mm(2),s.fresh[2])+row(T.tilt,s.imu?s.tilt.toFixed(0)+"°":T.none,s.imu)+row(T.ml,bar(s.mic[0]),micSeen[0])+row(T.mr,bar(s.mic[1]),micSeen[1])
 +row(T.clap,s.dir>900?"–":Math.abs(s.dir)<10?T.ahead:(s.dir>0?T.left_:T.right_)+" "+Math.abs(s.dir)+"°",s.dir<900)+row(T.bat,(s.bat>1?s.bat.toFixed(2)+" V":"–")+" / "+(v?v.v.toFixed(1)+" V":"–"),agree);
 $("msg").textContent=T.m[s.msg]+(s.msg==2?s.ids.join(", "):"");
 $("sv").innerHTML=s.sv.map((x,i)=>row((i?T.right_:T.left_)+" · ID "+(i+1),x.on?x.v.toFixed(1)+" V · "+x.t+" °C · "+x.p:T.none,x.on)).join("");
 $("mres").innerHTML=s.measured?row(T.m[12],s.kff.toFixed(1)+" V/(m/s) · "+s.dead.toFixed(2)+" V",1):"";
 $("fres").innerHTML=s.floormsg||s.floor[0]?row(s.floormsg?T.f[s.floormsg]:T.f[2],s.floor[0]?s.floor.join(" / ")+" mm":"",s.floor[0]&&s.floormsg!=3):"";
 if(!filled){filled=1;$("wheel").value=s.wheel;$("track").value=s.track}
 const c7=[s.sv[0].on&&s.sv[1].on,s.fresh.every(x=>x),s.imu&&s.tilt<12,micSeen[0]&&micSeen[1],agree,s.measured,s.floor[0]>0];
 $("list").innerHTML=c7.map((ok,i)=>row(T.c[i],ok?"✓":"✗",ok)).join("");$("code").textContent=s.code;$("fin").textContent=c7.every(x=>x)?T.fin:T.anyway;
}catch(e){if(++fails>2)$("gone").style.display="block"}setTimeout(tick,250)}
tick();
</script></html>)HTML";
