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
