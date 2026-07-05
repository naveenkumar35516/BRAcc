// Poll the score API and animate updates, plus listen for socket.io real-time events
const matchId = 1;
const pollInterval = 3000;

function animateChange(el, newText){
  if(!el) return;
  if(el.innerText === newText) return;
  el.animate([{opacity:1, transform:'translateY(0)'},{opacity:0, transform:'translateY(-8px)'},{opacity:1, transform:'translateY(0)'}], {duration:400});
  setTimeout(()=> el.innerText = newText, 180);
}

async function fetchScore(){
  try{
    const res = await fetch(`/api/score/${matchId}`);
    if(!res.ok) return;
    const data = await res.json();
    document.getElementById('teamA-name') && animateChange(document.getElementById('teamA-name'), data.teamA.name);
    document.getElementById('teamB-name') && animateChange(document.getElementById('teamB-name'), data.teamB.name);
    const aScore = `${data.teamA.runs}/${data.teamA.wickets} (${data.teamA.overs})`;
    const bScore = `${data.teamB.runs}/${data.teamB.wickets} (${data.teamB.overs})`;
    animateChange(document.getElementById('teamA-score'), aScore);
    animateChange(document.getElementById('teamB-score'), bScore);
    animateChange(document.getElementById('match-status'), data.status || 'Live');
    const ov = (data.recent_overs || []).join(' ');
    animateChange(document.getElementById('recent-overs'), ov || '-');
  }catch(e){
    console.error('score fetch', e);
  }
}

fetchScore();
setInterval(fetchScore, pollInterval);

// socket.io realtime updates
if(window.io){
  const socket = io();
  socket.on('score_update', (data)=>{
    try{
      const aScore = `${data.teamA.runs}/${data.teamA.wickets} (${data.teamA.overs})`;
      const bScore = `${data.teamB.runs}/${data.teamB.wickets} (${data.teamB.overs})`;
      animateChange(document.getElementById('teamA-name'), data.teamA.name || 'Team A');
      animateChange(document.getElementById('teamB-name'), data.teamB.name || 'Team B');
      animateChange(document.getElementById('teamA-score'), aScore);
      animateChange(document.getElementById('teamB-score'), bScore);
      animateChange(document.getElementById('match-status'), data.status || 'Live');
      animateChange(document.getElementById('recent-overs'), (data.recent_overs||[]).join(' ') || '-');
    }catch(e){console.error(e)}
  });
}
