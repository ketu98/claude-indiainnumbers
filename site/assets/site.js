document.documentElement.classList.add('js');
(function(){
  var H=document.documentElement,sp=document.getElementById('splash');
  if(sp&&H.classList.contains('splash')){var quick=matchMedia('(prefers-reduced-motion: reduce)').matches;
    function done(){if(sp.classList.contains('out'))return;sp.classList.add('out');setTimeout(function(){H.classList.remove('splash');},700);}
    setTimeout(done,quick?600:3600);sp.addEventListener('click',done);addEventListener('keydown',done,{once:true});}
})();
(function(){
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  // starfield
  var c=document.getElementById('stars');
  if(c&&c.getContext){var x=c.getContext('2d'),S=[],w,h,dpr=Math.min(2,devicePixelRatio||1);
    function size(){w=c.width=innerWidth*dpr;h=c.height=innerHeight*dpr;S=[];var n=Math.round(innerWidth*innerHeight/5000);
      for(var i=0;i<n;i++)S.push({x:Math.random()*w,y:Math.random()*h,r:(Math.random()*1.2+.2)*dpr,p:Math.random()*6.3,s:Math.random()*.02+.004,v:Math.random()*.15*dpr});}
    function draw(){x.clearRect(0,0,w,h);for(var i=0;i<S.length;i++){var s=S[i];s.p+=s.s;if(!reduce){s.y+=s.v;if(s.y>h)s.y=0;}
      x.globalAlpha=.35+.65*Math.abs(Math.sin(s.p));x.fillStyle=i%9?'#fff':(i%2?'#ffb47a':'#9fe8ff');x.beginPath();x.arc(s.x,s.y,s.r,0,6.283);x.fill();}
      if(!reduce)requestAnimationFrame(draw);}
    size();draw();addEventListener('resize',function(){size();if(reduce)draw();});}
  function fmt(n,dec){return n.toLocaleString('en-IN',{minimumFractionDigits:dec,maximumFractionDigits:dec});}
  function count(el){var to=parseFloat(el.dataset.to),dec=+el.dataset.dec||0,pre=el.dataset.pre||'',suf=el.dataset.suf||'',t0=null;
    if(reduce||isNaN(to))return;function step(t){if(!t0)t0=t;var p=Math.min(1,(t-t0)/1300),e=1-Math.pow(1-p,3);
    el.textContent=pre+fmt(to*e,dec)+suf;if(p<1)requestAnimationFrame(step);}requestAnimationFrame(step);}
  var io=new IntersectionObserver(function(es){es.forEach(function(x){if(!x.isIntersecting)return;x.target.classList.add('in');
    x.target.querySelectorAll('[data-to]').forEach(count);io.unobserve(x.target);});},{threshold:.15});
  document.querySelectorAll('.anim,.reveal').forEach(function(el){io.observe(el);});
  document.querySelectorAll('.yt button').forEach(function(b){b.addEventListener('click',function(){var w=b.parentNode,f=document.createElement('iframe');
    f.src='https://www.youtube-nocookie.com/embed/'+w.dataset.id+'?autoplay=1';f.allow='autoplay; encrypted-media; picture-in-picture';f.allowFullscreen=true;
    f.title='YouTube video';b.replaceWith(f);});});
  // quiz: one question at a time
  document.querySelectorAll('.quiz').forEach(function(qz){var qs=[].slice.call(qz.querySelectorAll('.q')),i=0,right=0,
    bar=qz.querySelector('.qbar i'),cnt=qz.querySelector('.qcount'),res=qz.querySelector('.result');
    function show(k){qs.forEach(function(q,j){q.classList.toggle('cur',j===k);});cnt.textContent=(k+1)+' / '+qs.length;bar.style.width=(k/qs.length*100)+'%';}
    qs.forEach(function(q,k){q.querySelectorAll('.opts button').forEach(function(b){b.addEventListener('click',function(){
        if(q.classList.contains('done'))return;q.classList.add('done');
        q.querySelectorAll('.opts button').forEach(function(o){o.disabled=true;if(o.dataset.ok==='1')o.classList.add('ok');});
        if(b.dataset.ok==='1')right++;else b.classList.add('bad');bar.style.width=((k+1)/qs.length*100)+'%';});});
      q.querySelector('.qnext').addEventListener('click',function(){if(k+1<qs.length){i=k+1;show(i);}else{
        qs.forEach(function(x){x.classList.remove('cur');});cnt.textContent='Done';
        res.querySelector('.scorebig').textContent=right+' / '+qs.length;
        res.querySelector('.msg').textContent=right===qs.length?'Perfect score! You really know your India numbers.':right?'Nice! Read the article again and try once more.':'Tough one! The answers are all in the article above.';
        var wa=res.querySelector('.wa');wa.href='https://wa.me/?text='+encodeURIComponent('I scored '+right+'/'+qs.length+' on this India in Numbers quiz. Can you beat me? '+location.href);
        res.classList.add('show');}});});
    res.querySelector('.retry').addEventListener('click',function(){right=0;res.classList.remove('show');qs.forEach(function(q){q.classList.remove('done');
      q.querySelectorAll('.opts button').forEach(function(o){o.disabled=false;o.classList.remove('ok','bad');});});show(0);});
    show(0);});
  document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){
    try{navigator.clipboard.writeText(b.dataset.copy);var m=b.parentNode.querySelector('.copied');if(m)m.textContent='Link copied!';}catch(e){}});});
  // favourites (saved on this device)
  var KEY='iin_saved';function getS(){try{return JSON.parse(localStorage.getItem(KEY)||'[]')}catch(e){return[]}}
  function setS(v){try{localStorage.setItem(KEY,JSON.stringify(v))}catch(e){}}
  document.querySelectorAll('.fav').forEach(function(b){var u=b.dataset.url;function paint(){var on=getS().some(function(x){return x.url===u});
      b.setAttribute('aria-pressed',on);b.querySelector('.h').textContent=on?'♥':'♡';b.querySelector('.t').textContent=on?'Saved':'Save';}
    paint();b.addEventListener('click',function(){var v=getS(),i=v.findIndex(function(x){return x.url===u});
      if(i>=0)v.splice(i,1);else v.unshift({url:u,title:b.dataset.title,big:b.dataset.big,img:b.dataset.img,at:Date.now()});
      setS(v);paint();b.classList.remove('pop');void b.offsetWidth;b.classList.add('pop');});});
  var list=document.getElementById('saved-list');
  if(list){function esc(t){var d=document.createElement('div');d.textContent=t||'';return d.innerHTML;}
    function render(){var v=getS();document.getElementById('saved-empty').style.display=v.length?'none':'block';
      list.innerHTML=v.map(function(x,i){var th=x.img?'<div class="thumb photo-thumb" style="--a:#5b3fd6;--b:#ff7a2f"><img src="'+esc(x.img)+'" alt=""><b>'+esc(x.big)+'</b></div>'
        :'<div class="thumb" style="--a:#5b3fd6;--b:#ff7a2f"><b>'+esc(x.big)+'</b></div>';
        return '<div class="tile" style="position:relative"><button class="rm" data-i="'+i+'" aria-label="Remove">✕</button><a href="'+esc(x.url)+'" style="color:inherit;text-decoration:none">'+th+'<div class="body"><h3>'+esc(x.title)+'</h3></div></a></div>';}).join('');
      list.querySelectorAll('.rm').forEach(function(r){r.addEventListener('click',function(){var v=getS();v.splice(+r.dataset.i,1);setS(v);render();});});}
    render();}
  var bar=document.getElementById('progress'),art=document.querySelector('article');
  if(bar&&art)addEventListener('scroll',function(){var r=art.getBoundingClientRect(),h=r.height-innerHeight;
    bar.style.width=Math.max(0,Math.min(100,-r.top/(h>0?h:1)*100))+'%';},{passive:true});
})();
