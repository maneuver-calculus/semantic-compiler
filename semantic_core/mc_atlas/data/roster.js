(() => {
  const id = key => document.getElementById(key);
  const all = selector => [...document.querySelectorAll(selector)];
  const view = id('viewport'), diagram = view.querySelector('svg');
  const records = all('.entry'), edges = all('.edge'), panel = id('evidence');
  const {width,height} = diagram.viewBox.baseVal;
  const find = id('query'), scheme = matchMedia('(prefers-color-scheme: dark)');
  let zoom=1, fitted=true, shared=false, selected='', current='', trail=[];
  const theme = () => {
    const dark=getComputedStyle(document.documentElement).colorScheme==='dark';
    id('theme').textContent=dark?'Use light mode':'Use dark mode';
  };
  try {
    const saved=localStorage.getItem('time-plate-theme');
    if(['dark','light'].includes(saved))document.documentElement.dataset.theme=saved;
  }catch{}
  theme();
  scheme.addEventListener('change',theme);
  id('theme').onclick=()=>{
    const root=document.documentElement;
    root.dataset.theme=getComputedStyle(root).colorScheme==='dark'?'light':'dark';
    try{localStorage.setItem('time-plate-theme',root.dataset.theme)}catch{}
    theme();
  };

  function scale(value,focus=null){
    const min=Math.min(1,view.clientWidth/width,view.clientHeight/height);
    const x=Math.min(width/2,view.clientWidth/(2*zoom))+view.scrollLeft/zoom, y=Math.min(height/2,view.clientHeight/(2*zoom))+view.scrollTop/zoom;
    zoom=Math.min(3,Math.max(min,value));
    fitted=zoom===min;
    view.classList.toggle('fitted',fitted);
    view.style.setProperty('--ratio',width+'/'+height);
    diagram.style.width=width*zoom+'px';
    diagram.style.height=height*zoom+'px';
    diagram.style.setProperty('--stroke',Math.max(1.85,Math.min(3.2,1.1/zoom)));
    diagram.style.setProperty('--halo',Math.max(4.5,Math.min(5,1.6/zoom)));
    id('scale').textContent=Math.round(zoom*100)+'%';
    id('less').disabled=fitted;
    id('more').disabled=zoom===3;
    id('fit').setAttribute('aria-pressed',String(fitted));
    if(focus){
      const box=focus.getBBox();
      view.scrollTo((box.x+box.width/2)*zoom-view.clientWidth/2,(box.y+box.height/2)*zoom-view.clientHeight/2);
    }else if(fitted) view.scrollTo(0,0);
    else view.scrollTo(x*zoom-view.clientWidth/2,y*zoom-view.clientHeight/2);
  }
  const activeName=()=>records.find(a=>a.dataset.row===selected);
  id('more').onclick=()=>scale(zoom*1.4,activeName());
  id('less').onclick=()=>scale(zoom/1.4,activeName());
  id('actual').onclick=()=>scale(1,activeName());
  id('fit').onclick=()=>scale(0);
  new ResizeObserver(()=>scale(fitted?0:zoom)).observe(view);

  function refresh(){
    const q=find.value.trim().toLowerCase();
    const matching=new Set();
    for(const a of records){
      const match=(!shared||a.dataset.pattern.length>1)&&a.dataset.search.toLowerCase().includes(q);
      const on=selected?selected===a.dataset.row:match;
      if(match)matching.add(a.dataset.row);
      a.classList.toggle('current',on&&!!(selected||q));
      a.classList.toggle('dim',!on);
    }
    for(const edge of edges){
      const on=selected?selected===edge.dataset.row:matching.has(edge.dataset.row);
      edge.classList.toggle('current',on&&!!(selected||q));
      edge.classList.toggle('dim',!on);
      if(selected===edge.dataset.row)diagram.append(edge);
    }
    id('shared').setAttribute('aria-pressed',String(shared));
    document.querySelector('output').textContent=(q||shared)?matching.size+' procedures':'';
    id('selection').hidden=!selected;
    if(selected){
      const a=activeName();
      id('subject').textContent=a.querySelector('title').textContent;
    }
    return matching;
  }
  function reset(){
    selected='';shared=false;find.value='';refresh();scale(0);
  }
  id('reset').onclick=reset;
  id('clear').onclick=()=>{selected='';refresh()};
  find.oninput=()=>{selected='';refresh()};
  find.onkeydown=e=>{
    if(e.key==='Enter'){
      const first=refresh().values().next().value;
      if(first){selected=first;refresh();scale(Math.max(1,zoom),activeName())}
    }
  };
  id('shared').onclick=()=>{shared=!shared;selected='';refresh()};
  function show(key,remember=true){
    const item=id(key);
    if(!item)return;
    const record=item.closest('.proc,.core');
    if(!record)return;
    if(remember && current && current!==key)trail.push(current);
    current=key;
    panel.querySelector('.shown')?.classList.remove('shown');
    record.classList.add('shown');
    for(let n=item;n&&n!==panel;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;
    if(!panel.open)panel.showModal();
    id('previous').disabled=!trail.length;
    panel.scrollTop=0;
    if(record!==item)panel.scrollTop=item.getBoundingClientRect().top-panel.getBoundingClientRect().top-60;
  }
  diagram.addEventListener('click',e=>{
    const a=e.target.closest('a');
    if(!a)return;
    e.preventDefault();
    const key=a.getAttribute('href').slice(1);
    if(a.classList.contains('head')||selected===key){show(key);return}
    selected=key;refresh();
  });
  id('inspect').onclick=()=>show(selected);
  id('previous').onclick=()=>show(trail.pop(),false);
  id('close').onclick=()=>panel.close();
  panel.onclose=()=>{trail=[];current=''};
  panel.addEventListener('click',e=>{
    const a=e.target.closest('a[href^="#"]');
    if(a){e.preventDefault();show(a.hash.slice(1))}
    if(e.target.matches('.filter-core')){
      const list=e.target.closest('.core').querySelector('details');
      list.open=true;
      panel.scrollTop+=list.getBoundingClientRect().top-panel.getBoundingClientRect().top-64;
    }
  });
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&!panel.open){selected='';find.value='';shared=false;refresh()}
  });
  reset();
  if(location.hash)show(location.hash.slice(1));
})();
