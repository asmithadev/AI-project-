const $ = selector => document.querySelector(selector);
const log = $('#log'), file = $('#file'), question = $('#question'), statusLine = $('#status');
const welcome = $('#welcome');
let topic, busy = false;
function add(parent, tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}
for (let i=0; i<53; i++) {
  const bar = document.createElementNS('http://www.w3.org/2000/svg','rect');
  const h = 5 + 76 * Math.exp(-(((i-26)/17)**2)) * Math.abs(Math.sin(i*.39));
  Object.entries({x:i*6,y:44-h/2,width:4,height:h,rx:2,fill:i%13<6?'#227862':'#99be42'})
    .forEach(([k,v])=>bar.setAttribute(k,v));
  $('#wave').append(bar);
}
function state(loading, message='') {
  busy = file.disabled = loading;
  question.disabled = $('form button').disabled = loading || !topic;
  statusLine.textContent = message;
}
async function post(path, options) {
  const response = await fetch(path, {method:'POST', ...options});
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail==='string' ? data.detail : 'Check your input and try again.');
  return data;
}
file.onchange = async () => {
  const pdf = file.files[0];
  if (!pdf) return;
  file.value = '';
  if (pdf.size > 10485760) return state(false,'Choose a PDF up to 10 MB.');
  const body = new FormData();
  body.append('file',pdf);
  state(true,'Reading pages and indexing your chapter…');
  try {
    const data = await post('/upload',{body});
    topic = data.topicId;
    question.value = '';
    $('#preview').open = false;
    $('#name').textContent = pdf.name;
    $('#info').textContent = data.pages+' pages · '+data.chunks+' passages · '+data.images+' diagrams available';
    $('#choose').textContent = 'Change PDF';
    $('#preview').hidden = false;
    $('#preview p').textContent = data.preview+'…';
    log.replaceChildren(welcome);
    $('#intro').textContent = 'Your chapter is ready. Ask a question below.';
    $('#examples').hidden = !/sound/i.test(data.preview+' '+pdf.name);
    state(false);
    question.focus();
  } catch(e) { state(false,e.message); }
};
function render(data) {
  const card = add(log,'article','');
  add(card,'small','SOUNDBOARD');
  add(card,'p',data.answer);
  if (data.image) {
    const figure = add(card,'figure','');
    const link = add(figure,'a','');
    link.href = data.image.url;
    link.target = '_blank';
    link.rel = 'noopener';
    const img = add(link,'img','');
    img.alt = data.image.description;
    img.onerror = () => figure.remove();
    img.src = link.href;
    add(figure,'figcaption',data.image.title);
  }
  if (data.sources.length) {
    const details = add(card,'details','');
    const pages = [...new Set(data.sources.map(s=>s.page))];
    add(details,'summary','View sources · PDF pages '+pages.join(', '));
    for (const source of data.sources) add(details,'p','Page '+source.page+' — '+source.text);
  }
}
async function ask() {
  const text = question.value.trim();
  if (!text || !topic || busy) return;
  const firstQuestion = welcome.isConnected;
  welcome.remove();
  const bubble = add(log,'div',text);
  bubble.className = 'ask';
  question.value = '';
  state(true,'Finding evidence in your chapter…');
  log.scrollTop = log.scrollHeight;
  try {
    const data = await post('/chat',{headers:{'Content-Type':'application/json'},
      body:JSON.stringify({topicId:topic,question:text})});
    render(data);
    state(false);
    bubble.scrollIntoView({block:'start'});
  } catch(e) {
    bubble.remove();
    if (firstQuestion) log.replaceChildren(welcome);
    question.value = text;
    state(false,e.message);
  }
  question.focus({preventScroll:true});
}
for (const q of ['How does a school bell produce sound?','What is an echo?','What is rarefaction?']) {
  add($('#examples'),'button',q).onclick = ()=>{question.value=q; ask();};
}
$('form').onsubmit = e=>{e.preventDefault();ask();};
question.onkeydown = e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask();}};
