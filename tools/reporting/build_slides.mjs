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
s=slide("Four controlled scenarios","Five runs per condition on each platform, 1,000 tasks, four workers");
const scenarios=[["Baseline","No impairment","1,000 executions"],["Worker crash","Hard kill one worker","Recover outstanding tasks"],["Severe loss","10% packet loss","Suppress duplicate results"],["Delayed ACKs","150 ms server outbound delay","Bound retries"]];
for(let i=0;i<4;i++){let yy=180+i*112;box(s,62,yy,1150,90,i%2?pale:"#F6F9FA");text(s,scenarios[i][0],75,yy+20,240,54,24,navy,true);text(s,scenarios[i][1],345,yy+20,410,54,21,navy);text(s,scenarios[i][2],775,yy+20,415,54,21,teal);}
note(s,"Windows uses application-level impairment on UDP loopback. Linux uses kernel netem inside an isolated namespace. Each suite has five runs and two captures per condition.");
s=slide("Delay has the highest median completion time","Five runs per scenario on each platform (seconds)","Source: Phase 3 Windows archive and Linux GitHub Actions run 6");
const maxT=Math.max(...data.times.map(a=>a[2]),...data.linux.times.map(a=>a[2]));
box(s,64,179,24,20,navy);text(s,"Windows software impairment",96,171,480,35,16,navy);
box(s,640,179,24,20,teal);text(s,"Linux kernel netem",672,171,460,35,16,navy);
for(let i=0;i<4;i++){
 let yy=230+i*94;const w=data.times[i][1],l=data.linux.times[i][1];
 text(s,data.labels[i],62,yy+13,245,54,21,navy,true);
 for(const [j,v,c] of [[0,w,navy],[1,l,teal]]){
   const width=Math.max(3,v/maxT*735), y=yy+j*33;
   box(s,320,y,width,25,c);text(s,v.toFixed(3)+" s",332+width,y-6,150,37,17,navy,true);
 }
}
text(s,"Different hosts, logging and impairment methods: the comparison does not isolate an OS effect.",65,618,1150,37,15,muted);
note(s,"The separate Windows and Linux suites each completed 1,000 tasks in all 20 runs. The Linux delay trial had zero retransmissions, whereas the historical Windows run incurred many spurious retransmissions. Differences in host and logging mean the timing gap cannot be attributed to OS alone. Sources: results/phase3/20261224_202902/measurements.csv and results/phase3/linux-netem-20261226.zip.");
s=slide("All 40 runs preserved the 1,000 results","Median events per run. Reassignments may repeat the same task ID.","Source: Phase 3 Windows archive and Linux GitHub Actions run 6");
text(s,"Scenario",70,185,230,36,18,muted,true);
text(s,"Win. reassign",310,185,205,42,17,muted,true);
text(s,"Linux reassign",515,185,185,42,17,muted,true);
text(s,"Win. duplicates",700,185,230,42,17,muted,true);
text(s,"Linux duplicates",950,185,235,42,17,muted,true);
for(let i=0;i<4;i++){let yy=235+i*81;box(s,60,yy,1160,72,i%2?pale:"#F6F9FA");text(s,data.labels[i],72,yy+13,230,48,22,navy,true);
 const values=[data.reassigned[i][1],data.linux.reassigned[i][1],data.duplicates[i][1],data.linux.duplicates[i][1]];
 [320,525,715,960].forEach((x,j)=>text(s,String(values[j]),x,yy+10,190,52,26,j%2?teal:navy,true));
}
text(s,"40/40 passed, 16 packet captures (8 per platform)",65,582,1100,65,25,teal,true);
note(s,"Baseline: no duplicate executions. Crash: eight reassigned tasks on both platforms. Loss induces duplicate results but the dictionary prevents counting them twice. Windows delay generated repeats; Linux delay did not. The technical report includes distinct reassigned task IDs derived from dispatch logs.");
s=slide("Packet capture shows a repeated result","Actual loss-run UDP frame excerpt decoded using tshark","Source: loss_361/traffic.pcap, decoded frames in docs/phase3/pcap_excerpt.csv");
let headers=["Frame","Time (s)","Message","Task","Worker","Attempt"],ws=[135,205,290,160,160,180],rows=data.trace;
let xx=60;for(let i=0;i<headers.length;i++){box(s,xx,190,ws[i]-2,58,navy);text(s,headers[i],xx+9,201,ws[i]-15,39,18,white,true);xx+=ws[i]}
for(let j=0;j<rows.length;j++){const a=rows[j],v=[a.frame,Number(a.time).toFixed(6),a.kind==="4"?"TASK_RESULT":"ACK_RESULT",a.task,a.worker,a.attempt];let yy=257+j*84;xx=60;for(let i=0;i<v.length;i++){box(s,xx,yy,ws[i]-2,70,j%2?pale:"#F6F9FA");text(s,String(v[i]),xx+9,yy+15,ws[i]-15,44,20,navy);xx+=ws[i]}}
text(s,"Same task, worker and attempt: the worker retransmits when the ACK is missing.",62,570,1140,55,21,teal,true);
note(s,"Open the capture in Wireshark. Filter udp.port == 5000 and inspect the payload. Type 04 represents TASK_RESULT; type 05 is ACK_RESULT.");
s=slide("What the results support","Both suites passed. Windows delay induced retries; Linux delay did not");
panel(s,"Validated locally","40 runs, 1,000 accepted results each.\n20 Windows and 20 Linux runs.\n16 verified packet captures.",65,185,550);
panel(s,"Remaining limitations","Different hosts and impairment methods.\nNo durable server state or authentication.\nTest larger workloads and adaptive timers.",660,185,555);
box(s,64,525,1154,90,navy);text(s,"Linux: CAPTURE=1 RUNS=5 bash scripts/run_netem.sh",83,548,1120,50,24,white,true);
note(s,"Show the README, run scripts, and measurements directory. Linux netem validation is complete. Do not claim exactly-once execution. Upload the recorded team demo and insert its link in README.");
await fs.mkdir("results/previews/slides",{recursive:true});
for(let i=0;i<p.slides.items.length;i++){const b=await p.export({slide:p.slides.items[i],format:"png",scale:1});await fs.writeFile("results/previews/slides/slide-"+(i+1)+".png",new Uint8Array(await b.arrayBuffer()));}
const pptx=await PresentationFile.exportPptx(p);await pptx.save("docs/phase3/RJDAP_Final_Presentation.pptx");
console.log("Saved",p.slides.items.length,"slides");
