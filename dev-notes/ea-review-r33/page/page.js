(function(){
  var KEY='eaf-pending', SENT='eaf-sent';
  var cards=[].slice.call(document.querySelectorAll('article.card'));
  var filters=[].slice.call(document.querySelectorAll('button.filter'));
  var banner=document.getElementById('banner');
  var state={}, ui={}, timers={}, inflight={}, again={}, retryDelay={};
  var col=null, comments=null, active='all', sent={};
  var LABEL={approve:['Approve','Approved'],edit:['Edit','Edited'],reject:['Reject','Rejected']};

  function load(k){try{return JSON.parse(localStorage.getItem(k)||'{}')||{}}catch(e){return {}}}
  function persist(){try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){}}
  function hhmm(iso){var d=new Date(iso);return isNaN(d)?'':('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}
  function wait(ms){return new Promise(function(r){setTimeout(r,ms)})}
  function status(id){var d=(state[id]||{}).decision;return d==='approve'?'approved':d==='edit'?'edited':d==='reject'?'rejected':'pending'}
  function blank(){return {decision:'',edited:'',note:''}}

  function refresh(){
    var n={all:cards.length,pending:0,approved:0,edited:0,rejected:0};
    cards.forEach(function(c){var s=status(c.dataset.doc);c.dataset.s=s;n[s]++;c.hidden=!(active==='all'||active===s)});
    Object.keys(n).forEach(function(k){var el=document.getElementById('n-'+k);if(el)el.textContent=n[k]});
    document.getElementById('tally').textContent=n.approved+' approved · '+n.edited+' edited · '+n.rejected+' rejected · '+n.pending+' to review';
  }
  filters.forEach(function(b){b.addEventListener('click',function(){
    active=b.dataset.f;filters.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});refresh();
  })});

  function paint(id){
    var u=ui[id], st=state[id]||blank();
    u.decs.forEach(function(b){var on=st.decision===b.dataset.d;b.setAttribute('aria-pressed',on?'true':'false');b.textContent=LABEL[b.dataset.d][on?1:0]});
    u.box.hidden=st.decision!=='edit';
    if(document.activeElement!==u.ed)u.ed.value=st.edited||'';
    if(document.activeElement!==u.nt)u.nt.value=st.note||'';
    showSave(id);
  }
  function showSave(id){
    var u=ui[id], st=state[id];
    u.save.classList.remove('warn');
    if(!st||(!st.decision&&!st.edited&&!st.note&&!st.at)){u.save.textContent='';return}
    if(st.synced){u.save.textContent='Saved '+hhmm(st.at);return}
    if(inflight[id]){u.save.textContent='Saving…';return}
    u.save.textContent=col?'Saving…':'Kept on this device, not yet saved';
    if(!col||retryDelay[id])u.save.classList.add('warn');
  }
  function change(id,patch,ms){
    var st=state[id]||blank();
    state[id]={decision:patch.decision!==undefined?patch.decision:(st.decision||''),
               edited:patch.edited!==undefined?patch.edited:(st.edited||''),
               note:patch.note!==undefined?patch.note:(st.note||''),
               at:new Date().toISOString(),synced:false};
    persist();paint(id);refresh();schedule(id,ms);
  }
  function schedule(id,ms){clearTimeout(timers[id]);timers[id]=setTimeout(function(){write(id)},ms)}
  function write(id){
    if(!col)return;
    if(inflight[id]){again[id]=true;return}
    var st=state[id];if(!st||st.synced)return;
    var body={decision:st.decision||'',edited:st.edited||'',note:st.note||'',at:st.at};
    inflight[id]=true;showSave(id);
    col.doc(id).set(body).then(function(){
      inflight[id]=false;retryDelay[id]=0;
      if(state[id]&&state[id].at===body.at){state[id].synced=true;persist()}
      showSave(id);
      if(again[id]){again[id]=false;write(id)}
    },function(e){
      inflight[id]=false;
      var code=e&&e.code;
      if(code==='invalid_argument'||code==='revoked'||code==='not_granted'){
        ui[id].save.textContent='Could not save ('+code+'). Kept on this device.';ui[id].save.classList.add('warn');return}
      retryDelay[id]=Math.min((retryDelay[id]||1000)*2,30000);
      ui[id].save.textContent='Save failed, retrying. Kept on this device.';ui[id].save.classList.add('warn');
      schedule(id,retryDelay[id]+Math.random()*500);
    });
  }
  function flushAll(){Object.keys(state).forEach(function(id){if(ui[id]&&state[id]&&!state[id].synced){clearTimeout(timers[id]);write(id)}})}
  function pending(id){var st=state[id];return !!(st&&!st.synced)}
  function settled(id){
    var t0=Date.now();
    return (function loop(){
      if(!pending(id)||Date.now()-t0>6000)return Promise.resolve(!pending(id));
      return wait(250).then(loop);
    })();
  }

  // --- implement: this item only
  var REASON={writers_only:'Only editors of this page can send to Claude.',no_session:'No Claude session is watching this page right now. Open the session and try again.',off:'Sending to Claude is not available in this view.'};
  function setMsg(u,t,warn){u.msg.textContent=t;u.msg.classList.toggle('warn',!!warn)}
  function implement(id,card,u){
    var st=state[id]||{};
    if(st.decision==='reject'){setMsg(u,'This item is rejected, so there is nothing to implement.',true);return}
    if(st.decision!=='approve'&&st.decision!=='edit'){setMsg(u,'Approve the recommendation, or choose Edit and write your version, before implementing.',true);return}
    if(st.decision==='edit'&&!(st.edited||'').trim()){setMsg(u,'Write your version of the recommendation in the box first.',true);return}
    if(!comments){setMsg(u,'Sending to Claude is not available in this view. Ask in the chat: "Implement '+id+'".',true);return}
    u.impl.disabled=true;setMsg(u,'Saving your latest answer…',false);
    clearTimeout(timers[id]);write(id);
    settled(id).then(function(ok){
      if(!ok){setMsg(u,'Your latest answer is not saved yet, so nothing was sent. Try again in a moment.',true);u.impl.disabled=false;return null}
      return comments.canSendToClaude().then(function(can){
        if(can!=='available'){setMsg(u,REASON[can]||'Sending to Claude is not available right now.',true);u.impl.disabled=false;return null}
        return comments.anchorFor(card).then(function(anchor){
          setMsg(u,'Sending…',false);
          var text='Implement '+id+' ('+(st.decision==='approve'?'approved as proposed':'with my edited version')+(st.note&&st.note.trim()?', with notes':'')+'). Read reviews/'+id+' on the page and apply this item only.';
          return comments.sendToClaude({anchor:anchor,text:text}).then(function(){
            sent[id]=new Date().toISOString();try{localStorage.setItem(SENT,JSON.stringify(sent))}catch(e){}
            setMsg(u,'Sent to Claude '+hhmm(sent[id]),false);u.impl.disabled=false;
          });
        });
      });
    }).catch(function(e){
      var c=e&&e.code;u.impl.disabled=false;
      if(c==='consent_required')setMsg(u,'Nothing was sent: allow this page to comment for you, then press the button again.',true);
      else if(c==='claude_unavailable')setMsg(u,'Claude could not be reached, so nothing was sent. Check that the session is open and try again.',true);
      else if(c==='forbidden')setMsg(u,'Sending from this page is turned off here.',true);
      else if(c==='rate_limited')setMsg(u,'Too many sends in a row. Wait a moment, then try again.',true);
      else setMsg(u,'The request may not have gone through ('+(c||'error')+'). Check the comment panel before trying again.',true);
    });
  }

  state=load(KEY);sent=load(SENT);
  cards.forEach(function(card){
    var id=card.dataset.doc;
    var u={decs:[].slice.call(card.querySelectorAll('button.dec')),ed:card.querySelector('textarea.ed'),nt:card.querySelector('textarea.nt'),
           box:card.querySelector('.editbox'),save:card.querySelector('.save'),
           impl:card.querySelector('button.implement'),msg:card.querySelector('.impl-msg')};
    u.decs.forEach(function(b){b.addEventListener('click',function(){
      var st=state[id]||blank(), cur=st.decision, d=b.dataset.d;
      var patch={decision:cur===d?'':d};
      if(d==='edit'&&cur!=='edit'&&!(st.edited||'').trim())patch.edited=u.ed.dataset.seed||'';
      change(id,patch,0);
      if(d==='edit'&&cur!=='edit')u.ed.focus();
    })});
    u.ed.addEventListener('input',function(){change(id,{edited:u.ed.value},600)});
    u.nt.addEventListener('input',function(){change(id,{note:u.nt.value},600)});
    [u.ed,u.nt].forEach(function(t){t.addEventListener('blur',function(){if(pending(id)){clearTimeout(timers[id]);write(id)}})});
    u.impl.addEventListener('click',function(){implement(id,card,u)});
    if(sent[id])setMsg(u,'Sent to Claude '+hhmm(sent[id]),false);
    ui[id]=u;paint(id);
  });
  refresh();

  document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden')flushAll()});
  window.addEventListener('pagehide',flushAll);

  function offline(){banner.textContent='The review store is not available in this view. Your answers are kept on this device only.';banner.classList.add('warn')}
  if(!window.claude||!window.claude.use){offline();return}
  window.claude.use('comments').then(function(c){comments=c||null},function(){});
  window.claude.use('db').then(function(db){
    if(!db){offline();return}
    col=db.collection('reviews');
    var first=true;
    col.onSnapshot(function(snap){
      snap.docs.forEach(function(d){
        var id=d.id;if(!ui[id])return;
        if(pending(id))return;
        var v=d.data()||{};
        state[id]={decision:v.decision||'',edited:v.edited||'',note:v.note||'',at:v.at||'',synced:true};
        paint(id);
      });
      persist();refresh();
      if(first){first=false;banner.textContent='Every click and every keystroke saves automatically. Each item shows when it was last saved.';banner.classList.remove('warn');flushAll()}
    },function(e){
      banner.textContent='Lost the connection to the store ('+(e&&e.code)+'). Your answers are kept on this device; reload to reconnect.';banner.classList.add('warn');
    });
  },offline);
})();
