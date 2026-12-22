/* ELFA açılış ekranı: tətbiq (ana ekrandan) açılanda gözləmə zamanı göstərilir.
   Brauzerdə sınamaq üçün ünvanın sonuna ?splash=1 yazın. */
(function(){
  try{
    var force=location.search.indexOf('splash=1')>-1;
    var standalone=(window.matchMedia&&window.matchMedia('(display-mode: standalone)').matches)||window.navigator.standalone===true;
    if(!standalone&&!force)return;
    if(!force&&sessionStorage.getItem('elfa_splash'))return;
    sessionStorage.setItem('elfa_splash','1');
  }catch(e){return}
  var css='#elfa-splash{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;background:radial-gradient(120% 90% at 50% 40%,#36420F 0%,#2D380E 55%,#232B09 100%);transition:opacity .4s ease}'+
  '#elfa-splash.out{opacity:0;pointer-events:none}'+
  '#elfa-splash .es-box{width:min(72vw,380px);text-align:center;color:#fff;font-family:Montserrat,Arial,Helvetica,sans-serif}'+
  '#elfa-splash svg{width:46%;height:auto;margin:0 auto;transform:rotate(-9deg);filter:drop-shadow(0 10px 18px rgba(0,0,0,.35));animation:es-pop .7s cubic-bezier(.2,1.3,.4,1) both}'+
  '#elfa-splash .es-name{font-size:clamp(54px,19vw,92px);font-weight:800;letter-spacing:1px;line-height:1;margin-top:2vh;animation:es-up .6s .15s ease both}'+
  '#elfa-splash .es-tag{font-size:clamp(15px,4.6vw,22px);font-style:italic;opacity:.95;margin-top:2.4vh;animation:es-up .6s .3s ease both}'+
  '#elfa-splash .es-dots{display:flex;gap:8px;justify-content:center;margin-top:5vh;animation:es-up .6s .45s ease both}'+
  '#elfa-splash .es-dots i{width:9px;height:9px;border-radius:50%;background:#E0AD3C;animation:es-dot 1s infinite ease-in-out}'+
  '#elfa-splash .es-dots i:nth-child(2){animation-delay:.15s}#elfa-splash .es-dots i:nth-child(3){animation-delay:.3s}'+
  '@media(max-width:900px){#elfa-splash{background:#2D380E}#elfa-splash svg,#elfa-splash .es-name{animation:none}#elfa-splash .es-tag,#elfa-splash .es-dots{display:none}}'+
  '@keyframes es-pop{from{opacity:0;transform:rotate(-9deg) scale(.6)}to{opacity:1;transform:rotate(-9deg) scale(1)}}'+
  '@keyframes es-up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}'+
  '@keyframes es-dot{0%,80%,100%{transform:scale(.6);opacity:.5}40%{transform:scale(1);opacity:1}}';
  var st=document.createElement('style');st.textContent=css;
  var d=document.createElement('div');d.id='elfa-splash';d.setAttribute('aria-hidden','true');
  d.innerHTML='<div class="es-box"><svg xmlns="http://www.w3.org/2000/svg" viewBox="6 6 36 38"><defs><linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE07A"/><stop offset=".55" stop-color="#F6BE24"/><stop offset="1" stop-color="#E8A10B"/></linearGradient><linearGradient id="sh" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE27E"/><stop offset="1" stop-color="#E9A512"/></linearGradient></defs><path d="M16 21v-5a8 8 0 0 1 16 0v5" stroke="url(#sh)" stroke-width="3.2" stroke-linecap="round" fill="none"/><path d="M7 17h34l-2.6 22.4A3.5 3.5 0 0 1 34.9 42.5H13.1a3.5 3.5 0 0 1-3.5-3.1L7 17z" fill="url(#sg)" stroke="#E39B08" stroke-width="1.4" stroke-linejoin="round"/><path d="M8.2 18.2h31.6l-.5 4.2c-8 2.6-23 2.6-30.7 0l-.4-4.2z" fill="#fff" opacity=".22"/><circle cx="18.2" cy="26.2" r="2.2" fill="#8A5A0B"/><circle cx="29.8" cy="26.2" r="2.2" fill="#8A5A0B"/><path d="M15.8 30.6Q24 38.2 32.2 30.6" stroke="#8A5A0B" stroke-width="3.1" stroke-linecap="round" fill="none"/></svg><div class="es-name">ELFA</div><div class="es-tag">Alış-verişin yeni üzü</div><div class="es-dots"><i></i><i></i><i></i></div></div>';
  var root=document.documentElement;root.appendChild(st);root.appendChild(d);
  var t0=Date.now(),gone=false;
  function hide(){if(gone)return;gone=true;d.className='out';setTimeout(function(){if(d.parentNode)d.parentNode.removeChild(d);if(st.parentNode)st.parentNode.removeChild(st)},450)}
  function ready(){var w=Math.max(0,1300-(Date.now()-t0));setTimeout(hide,w)}
  if(document.readyState==='complete')ready();else window.addEventListener('load',ready);
  setTimeout(hide,7000);
})();
