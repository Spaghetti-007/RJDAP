import fs from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
const runtime=process.env.RJDAP_RUNTIME;
if(!runtime) throw Error("Set RJDAP_RUNTIME to the bundled dependency directory");
const {Presentation,PresentationFile}=await import(pathToFileURL(path.join(runtime,"node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs")).href);
const data=JSON.parse(await fs.readFile("docs/phase3/summary.json","utf8"));
const p=Presentation.create({slideSize:{width:1280,height:720}});
const navy="#16334D", teal="#007E87", muted="#566D81", pale="#EAF1F5", orange="#BD6A23", white="#FFFFFF";
const fontFamily="Arial";
function box(s,x,y,w,h,fill,line="none"){return s.shapes.add({geometry:"rect",position:{left:x,top:y,width:w,height:h},fill,line:{style:"solid",fill:line,width:line==="none"?0:1}});}
function text(s,txt,x,y,w,h,size=22,col=navy,bold=false,name="Text"){
 const a=s.shapes.add({name,geometry:"textbox",position:{left:x,top:y,width:w,height:h},fill:"none",line:{fill:"none",width:0}});
 a.text=txt;a.text.style={fontFamily,fontSize:size+"pt",color:col,bold};return a;
}
function slide(title,subtitle="",source="Source: Team 7 RJDAP implementation and CSE361 project brief"){
 const s=p.slides.add();s.background.fill=white;
 box(s,0,0,1280,12,teal);text(s,title,58,42,1165,62,32,navy,true,"Title");
 if(subtitle)text(s,subtitle,60,113,1160,48,18,muted,false,"Subtitle");
 text(s,source,60,672,1140,25,11,muted,false,"Source"); return s;
}
function panel(s,title,body,x,y,w){
 text(s,title,x,y,w,48,24,teal,true,"Panel heading");text(s,body,x,y+61,w,Math.min(230,650-y-61),22,navy);
}
function note(s,t){s.speakerNotes.text=t;}
let s=p.slides.add();s.background.fill=navy;
box(s,0,0,22,720,teal);
text(s,"CSE361 COMPUTER NETWORKS",66,68,900,45,18,"#77D6D4",true);
text(s,"RJDAP",64,205,1130,110,72,white,true,"Title");
text(s,"Reliable Job Dispatch & Aggregation Protocol",68,325,1120,80,30,white,false,"Subtitle");
text(s,"Team 7  /  Phase 3  /  Fall 2026",68,520,1050,50,21,"#A9CBDD");
text(s,"Ahmed Mostafa Mousa · Mohamed Ahmed Fouad · Mohamed Wael Mohamed · Youssef Salah Awad",68,615,1150,46,15,"#A9CBDD");
note(s,"Introduce UDP task dispatch and the technical challenge: recovery without double-counted results.");
s=slide("One dispatcher, four workers","1,000 independent integer-square jobs over IPv4 UDP");
box(s,100,178,285,432,navy);text(s,"Dispatcher",125,290,230,48,26,white,true);text(s,"Task queue\nAttempt ledger\nResult dictionary",125,365,245,125,20,white);
for(let i=0;i<4;i++){let y=178+i*116;box(s,860,y,315,84,pale);text(s,"Worker "+(i+1),885,y+17,270,52,25,navy,true);box(s,387,y+40,470,2,teal);}
text(s,"TASK_DISPATCH",455,165,330,45,21,teal,true);text(s,"TASK_RESULT + ACK_RESULT",420,570,425,45,19,teal,true);
note(s,"Workers register by UDP source endpoint. The server keeps the authoritative task queue. Up to eight jobs per worker can be outstanding during the experiments.");
s=slide("A 15-byte binary header","Network byte order: !HBBIHBI   ·   application datagram ≤512 bytes");
const fields=[["Protocol ID","2 B","0x524A"],["Version","1 B","1"],["Type","1 B","1–5"],["Task ID","4 B","Job key"],["Worker","2 B","Worker key"],["Attempt","1 B","1–5"],["CRC32","4 B","Payload check"]];
let x=60;const widths=[165,125,125,205,160,135,175];for(let i=0;i<fields.length;i++){let w=widths[i];box(s,x,205,w-4,125,i===3||i===5?teal:navy);text(s,fields[i][0],x+6,220,w-18,45,17,white,true);text(s,fields[i][1],x+7,269,w-18,43,23,white,true);text(s,fields[i][2],x+4,345,w-6,50,16,navy);x+=w;}
panel(s,"Payload", "UTF-8 JSON for tasks and results.\n497 bytes available per normal datagram.",65,425,540);
panel(s,"Large messages","Optional fragments carry a 6-byte envelope and are reassembled by attempt.",660,425,560);
note(s,"The attempt is one byte because retries are capped at five. Task ID spans 32 bits. Worker ID spans 16 bits. CRC32 detects accidental payload corruption. Fragmentation unit tests are separate from the integer-square workload.");
s=slide("Reliability is enforced at task level","A valid late result can still finish a task; only the first valid result is stored");
const step=[["JOIN","Assign worker ID"],["DISPATCH","Start 200 ms timer"],["RESULT","Validate result"],["ACK","Stop worker retries"]];
for(let i=0;i<4;i++){let xx=64+i*304;box(s,xx,210,270,100,i===2?teal:navy);text(s,step[i][0],xx+15,228,240,40,23,white,true);text(s,step[i][1],xx+15,267,240,38,17,white);if(i<3)box(s,xx+270,258,34,3,teal);}
panel(s,"Dispatcher timeout","Reassign to a live worker after 200 ms. Keep the issued-attempt ledger. Maximum five dispatch attempts.",65,375,535);
panel(s,"Worker ACK timeout","Retry TASK_RESULT after 350 ms. Cache task computation. ACK every valid duplicate without counting it twice.",660,375,555);
note(s,"An idempotent dictionary keyed by Task_ID ensures exactly-once result aggregation. It does not eliminate cross-worker duplicate computation.");
s=slide("Four controlled scenarios","Five seeds per condition, same 1,000 tasks, same four-worker topology");
const scenarios=[["Baseline","No impairment","1,000 executions"],["Worker crash","Hard kill one worker","Recover outstanding tasks"],["Severe loss","10% seeded outbound loss","Suppress duplicate results"],["Delayed ACKs","150 ms server outbound delay","Bound retries"]];
for(let i=0;i<4;i++){let yy=180+i*112;box(s,62,yy,1150,90,i%2?pale:"#F6F9FA");text(s,scenarios[i][0],75,yy+20,240,54,24,navy,true);text(s,scenarios[i][1],345,yy+20,410,54,21,navy);text(s,scenarios[i][2],775,yy+20,415,54,21,teal);}
note(s,"Windows measurements use application-level impairment with real UDP loopback. Linux netem script is supplied but was not executed. Two captures per scenario.");
s=slide("Delay creates the largest completion penalty","Median completion time, 5 runs per scenario","Source: results/phase3/"+data.session+"/measurements.csv");
const maxT=Math.max(...data.times.map(a=>a[2]));
for(let i=0;i<4;i++){let yy=190+i*108;const [mn,md,mx]=data.times[i];text(s,data.labels[i],62,yy,250,58,24,navy,true);box(s,320,yy+4,Math.max(4,md/maxT*700),46,i===3?orange:teal);text(s,md.toFixed(3)+" s",330+md/maxT*700,yy+1,160,52,23,navy,true);text(s,mn.toFixed(3)+"–"+mx.toFixed(3)+" s range",320,yy+48,650,30,14,muted);}
note(s,"Measured medians compare four conditions. The delay is directional on server outbound packets. Fixed 200 ms timeout leaves little margin beyond the injected 150 ms delay.");
s=slide("Recovery preserved all 1,000 results","Median reassignment events and duplicate results dropped","Source: results/phase3/"+data.session+"/measurements.csv");
text(s,"Scenario",70,185,230,36,18,muted,true);text(s,"Reassignments",420,185,300,36,18,muted,true);text(s,"Duplicates dropped",820,185,360,36,18,muted,true);
for(let i=0;i<4;i++){let yy=235+i*81;box(s,60,yy,1160,72,i%2?pale:"#F6F9FA");text(s,data.labels[i],72,yy+13,330,48,22,navy,true);text(s,String(data.reassigned[i][1]),430,yy+10,250,52,28,teal,true);text(s,String(data.duplicates[i][1]),835,yy+10,250,52,28,teal,true);}
text(s,data.passes.reduce((a,b)=>a+b,0)+"/20 runs passed",65,582,1100,65,29,teal,true);
note(s,"Baseline: no duplicate executions. Crash: eight reassignments. Loss and delay induce duplicate results but the dictionary prevents duplicate acceptance.");
s=slide("Packet capture shows a repeated result","Actual loss-run UDP frame excerpt decoded using tshark","Source: loss_361/traffic.pcap, decoded frames in docs/phase3/pcap_excerpt.csv");
let headers=["Frame","Time (s)","Message","Task","Worker","Attempt"],ws=[135,205,290,160,160,180],rows=data.trace;
let xx=60;for(let i=0;i<headers.length;i++){box(s,xx,190,ws[i]-2,58,navy);text(s,headers[i],xx+9,201,ws[i]-15,39,18,white,true);xx+=ws[i]}
for(let j=0;j<rows.length;j++){const a=rows[j],v=[a.frame,Number(a.time).toFixed(6),a.kind==="4"?"TASK_RESULT":"ACK_RESULT",a.task,a.worker,a.attempt];let yy=257+j*84;xx=60;for(let i=0;i<v.length;i++){box(s,xx,yy,ws[i]-2,70,j%2?pale:"#F6F9FA");text(s,String(v[i]),xx+9,yy+15,ws[i]-15,44,20,navy);xx+=ws[i]}}
text(s,"Same task, worker and attempt: the worker retransmits when the ACK is missing.",62,570,1140,55,21,teal,true);
note(s,"Open the capture in Wireshark. Filter udp.port == 5000 and inspect the payload. Type 04 represents TASK_RESULT; type 05 is ACK_RESULT.");
s=slide("What the results support","All measured runs passed, but the static timer is too aggressive under delay");
panel(s,"Validated locally","20 runs, 1,000 accepted results each.\nCrash recovery, loss recovery and ACK retry.\nReal UDP pcap evidence.",65,185,550);
panel(s,"Remaining limitations","Windows injection ≠ Linux netem.\nNo durable server state or authentication.\nLarge payloads tested separately.\nTune timeout using measured RTT.",660,185,555);
box(s,64,525,1154,90,navy);text(s,"Reproduce: python run_experiments.py --capture",83,548,1120,50,24,white,true);
note(s,"Show the README, run scripts, and measurements directory. Do not claim exactly-once execution or Linux netem validation. Upload the recorded team demo and insert its link in README.");
await fs.mkdir("results/previews/slides",{recursive:true});
for(let i=0;i<p.slides.items.length;i++){const b=await p.export({slide:p.slides.items[i],format:"png",scale:1});await fs.writeFile("results/previews/slides/slide-"+(i+1)+".png",new Uint8Array(await b.arrayBuffer()));}
const pptx=await PresentationFile.exportPptx(p);await pptx.save("docs/phase3/RJDAP_Final_Presentation.pptx");
console.log("Saved",p.slides.items.length,"slides");
