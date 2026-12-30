(function(){
  var top=document.querySelector('.top');
  if(top&&!top.classList.contains('inner')){
    var on=function(){top.classList.toggle('solid',window.scrollY>40)};
    on();window.addEventListener('scroll',on,{passive:true});
  }
  var b=document.querySelector('.burger'),n=document.querySelector('.nav');
  if(b&&n){b.addEventListener('click',function(){
    var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o);
    if(top)top.classList.add('solid');
  });}
  // home hero: rotating images (the first one is the .hero background)
  var sl=document.querySelector('.slides'),sn=document.querySelector('.slidenav');
  if(sl&&sn){
    var imgs=sl.children,cur=0,timer=null,dots=[],L=sn.dataset,
        cap=document.querySelector('.hero .cap'),cap0=cap?cap.textContent:'',
        playing=!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var show=function(i){
      cur=i;
      for(var k=0;k<imgs.length;k++){
        imgs[k].classList.toggle('on',k===i);
        dots[k].setAttribute('aria-current',k===i);
      }
      if(cap)cap.textContent=imgs[i].dataset.cap||cap0;
    };
    var run=function(){
      clearInterval(timer);
      if(playing&&!document.hidden)timer=setInterval(function(){show((cur+1)%imgs.length)},7000);
    };
    var pp=document.createElement('button');pp.type='button';
    var paint=function(){
      pp.setAttribute('aria-label',playing?L.pause:L.play);
      pp.innerHTML='<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="'+(playing?'M3 2h3.5v12H3zM9.5 2H13v12H9.5z':'M4 2l10 6-10 6z')+'"/></svg>';
    };
    pp.addEventListener('click',function(){playing=!playing;paint();run()});
    sn.appendChild(pp);
    Array.prototype.forEach.call(imgs,function(_,i){
      var d=document.createElement('button');d.type='button';d.className='dot';
      d.setAttribute('aria-label',L.img+' '+(i+1));
      d.addEventListener('click',function(){show(i);run()});
      dots.push(d);sn.appendChild(d);
    });
    if(cap)sn.appendChild(cap);
    sn.hidden=false;
    paint();show(0);
    document.addEventListener('visibilitychange',run);
    // load the other images only once the page is ready, so the first view stays fast
    var start=function(){sl.classList.add('load');run()};
    if(document.readyState==='complete')start();else window.addEventListener('load',start);
  }
  // publications filter
  var fs=document.querySelectorAll('.filters button');
  fs.forEach(function(btn){btn.addEventListener('click',function(){
    fs.forEach(function(x){x.setAttribute('aria-pressed','false')});
    btn.setAttribute('aria-pressed','true');
    var t=btn.dataset.f,shown=0;
    document.querySelectorAll('.pub').forEach(function(p){
      var ok=t==='all'||p.dataset.t===t;p.hidden=!ok;if(ok)shown++;
    });
    var e=document.querySelector('.empty.filter');if(e)e.hidden=shown>0;
  });});
  // contact form
  var f=document.getElementById('cform');
  if(f){f.addEventListener('submit',function(ev){
    ev.preventDefault();
    var m=document.getElementById('cmsg'),L=f.dataset;
    m.className='msg';
    if(!f.checkValidity()){f.reportValidity();return;}
    var btn=f.querySelector('button');btn.disabled=true;
    fetch(f.action,{method:'POST',body:new FormData(f),headers:{'Accept':'application/json'}})
      .then(function(r){return r.json().catch(function(){return {ok:r.ok}})})
      .then(function(j){
        if(j&&j.ok){m.className='msg ok';m.textContent=L.ok;f.reset();}
        else throw 0;
      })
      .catch(function(){m.className='msg err';m.textContent=L.err;})
      .finally(function(){btn.disabled=false;});
  });}
})();
