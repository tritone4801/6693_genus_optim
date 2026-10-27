// Local editable R8 deck. Reads actual report_data; never submits EDA.
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL,fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"..");
const RUNTIME="C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies";
const SKILL="C:/Users/15031/.codex/plugins/cache/openai-primary-runtime/presentations/26.1020.11348/skills/presentations";
if(process.argv.includes("--help")){
 console.log("Usage: node tools/r8_build_slides.mjs [report_data.json] [NEW_output.pptx] [private_build_dir]");
 process.exit(0);
}
const started=Date.now();
process.env.RUNTIME_NODE_MODULES=path.join(RUNTIME,"node/node_modules");
process.env.RUNTIME_NODE=path.join(RUNTIME,"node/bin/node.exe");
process.env.RUNTIME_PYTHON=path.join(RUNTIME,"python/python.exe");
process.env.RUNTIME_BIN_DIR=path.join(RUNTIME,"bin/override");
const input=path.resolve(process.argv[2]||path.join(ROOT,"reports/build/report_data.json"));
const output=path.resolve(process.argv[3]||path.join(ROOT,"reports/output/PROJECT_PRESENTATION_EN.pptx"));
const data=JSON.parse(await fs.readFile(input,"utf8"));
if(data.schema!=="r8_report_data_v1"||data.area_unit!=="library_area")throw Error("Actual R8 report data required");
try{await fs.access(output);throw Error("Use a new output name for each revision");}
catch(e){if(e.code!=="ENOENT")throw e;}
const build=path.resolve(process.argv[4]||path.join(ROOT,"reports/build/slides"));
await fs.mkdir(build,{recursive:true});
await fs.mkdir(path.dirname(output),{recursive:true});
const require=createRequire(path.join(RUNTIME,"node/node_modules","r8-loader.cjs"));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve("@oai/artifact-tool")).href);
const {resolvePresentationFont,applyPresentationChartFont,finalizePresentation}=
 await import(pathToFileURL(path.join(SKILL,"container_tools/artifact_tool_utils.mjs")).href);
const font=resolvePresentationFont();
const colors=["#135C8F","#B24C20","#286440"];
const fmt=(v,n=3)=>v==null?"unavailable":Number(v).toFixed(n);
const slack=v=>v==null?"unavailable":v===0?"0 (reported)":Number(v).toPrecision(6);
const citations=data.references.map((r,i)=>"["+(i+1)+"] "+r.title+"\n"+r.url).join("\n\n");
const mark=spawnSync(path.join(RUNTIME,"node/bin/node.exe"),
 [path.join(SKILL,"container_tools/mark_artifact_operation_started.mjs"),"--operation-kind","create","--expected-output-count","1","--output-format","pptx"],
 {cwd:SKILL,stdio:"inherit"});
if(mark.status!==0)throw Error("Artifact operation marker failed");
const pres=Presentation.create({slideSize:{width:1280,height:720}});
function text(s,value,x,y,w,h,size=30,bold=false,color="#13263A"){
 const shape=s.shapes.add({geometry:"textbox",position:{left:x,top:y,width:w,height:h},fill:"none",line:{fill:"none",width:0}});
 shape.text=value;shape.text.style={typeface:font,fontSize:size,bold,color};return shape;
}
function slide(title,notes=""){
 const s=pres.slides.add();s.background.fill="#FFFFFF";
 text(s,title,65,45,1150,85,44,true);
 text(s,"SHA256 / ASAP7 R8    Single-seed exploratory pilot",65,675,1110,25,17,false,"#526476");
 s.speakerNotes.text=notes;return s;
}
function paragraphs(s,lines,{x=70,y=165,w=1130,size=30,step=115}={}){
 lines.forEach((line,i)=>text(s,line,x,y+i*step,w,step-16,size));
}
function table(s,values,widths,y=175){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:65,top:y,width:1150,
  height:Math.min(390,values.length*69),columnWidths:widths,values});
 t.borders.assign({style:"solid",fill:"#D9E1E7",width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?"#E9EEF2":"#FFFFFF";
  cell.text.style={typeface:font,fontSize:25,bold:r===0,color:"#13263A"};
 }return t;
}
let s=slide("Search under a fixed compute budget",citations);
text(s,"Timing-constrained SHA256 logic synthesis",70,170,1120,145,56,true);
text(s,"Random, constrained GP-EI and constrained GP-EI/E[T]",70,350,1120,100,34);
text(s,"Seed 11. 36 configurations. Campaign "+data.status+".",70,500,1120,70,26,false,"#526476");
s=slide("Research question",citations);
paragraphs(s,[
 "How much feasible area improvement can each method obtain within the same declared search allowance?",
 "SHA256 at 1 ns; Genus 21.16-s062_1 and Conformal 21.20-s200. ASAP7 _28 LVT/TT NLDM libraries.",
 "Actual PPA and full-top equivalence determine eligibility. Predictions only select the next trial."
],{step:145,size:31});
s=slide("Three selection rules",citations);
paragraphs(s,[
 "Random: consume the frozen seed-11 order without replacement.",
 "Constrained GP-EI: expected area improvement times predicted probability of nonnegative slack.",
 "Constrained GP-EI/E[T]: divide the same score by predicted mean complete-trial wall time."
],{step:140,size:30});
text(s,"Fixed kernel and uncalibrated feasibility probability.\nOur EI/E[T] differs from Snoek et al.'s EI times E[1/T].",70,580,1130,70,22,false,"#526476");
s=slide("Shared experimental conditions",citations);
table(s,[
 ["Condition","Value"],["Design and clock","SHA256, "+fmt(data.settings.period_ns,3)+" ns"],
 ["Fresh controls per method","MMM followed by HHH"],
 ["Search allowance",data.budget.search_work_s+" s work + "+data.budget.search_tail_s+" s tail ("+(data.budget.search_work_s+data.budget.search_tail_s)+" s cap)"],
 ["Independent confirmation",data.budget.confirmation_phase_s+" s phase allowance"],
 ["Method order","Random, GP-EI, GP-EI/E[T]"]
],[460,690],155);
text(s,"R7 model: qualified_revised; independent numerical RC calibration is not established.",70,565,1130,45,21);
text(s,"Each method pays for its own controls. Historical R7 observations do not train the selectors.",70,615,1130,45,21);
s=slide("Best observed feasible area","Source: "+data.source_summary+"\nActual cumulative_search_elapsed_s at result completion. Dashed segments carry forward the incumbent. Plotted seconds are rounded to 1 microsecond for Excel's numeric precision; the saved source JSON retains original timestamps.\n"+citations);
const series=[];
// Excel embeds at most 15 significant digits. Round plotted seconds to 1 us;
// the source JSON retains every original timestamp and the table shows 1 ms.
const chartSeconds=v=>Number(Number(v).toFixed(6));
data.methods.forEach((m,i)=>{
 const pts=m.curve.filter(p=>p.best_feasible_area!==null);if(!pts.length)return;
 const xs=[chartSeconds(pts[0].elapsed_s)],ys=[pts[0].best_feasible_area];
 for(let j=1;j<pts.length;j++){xs.push(chartSeconds(pts[j].elapsed_s),chartSeconds(pts[j].elapsed_s));ys.push(pts[j-1].best_feasible_area,pts[j].best_feasible_area);}
 series.push({name:m.label,xValues:xs,values:ys,line:{style:"solid",fill:colors[i],width:3},
  marker:{symbol:"none"},valuesFormatCode:"0.00000",xValuesFormatCode:"0"});
 const last=pts.at(-1);
 if(last.elapsed_s<data.budget.search_work_s)series.push({name:m.label+" carry-forward",
  xValues:[chartSeconds(last.elapsed_s),data.budget.search_work_s],values:[last.best_feasible_area,last.best_feasible_area],
  line:{style:"dashed",fill:colors[i],width:2},marker:{symbol:"none"},valuesFormatCode:"0.00000",xValuesFormatCode:"0"});
});
if(series.length){
 const c=s.charts.add("scatter",{position:{left:65,top:145,width:1150,height:470},series,
  scatterOptions:{style:"line"},hasLegend:true,legend:{position:"bottom",textStyle:{fontSize:19}},
  xAxis:{title:{text:"Actual cumulative search-phase elapsed time (s)",textStyle:{fontSize:22}},
   min:0,max:Math.max(data.budget.search_work_s,...data.methods.flatMap(m=>m.curve.map(p=>p.elapsed_s))),
   numberFormatCode:"0",textStyle:{fontSize:20},majorGridlines:null},
  yAxis:{title:{text:"Best area (library_area)",textStyle:{fontSize:22}},numberFormatCode:"0.000",
   textStyle:{fontSize:20},majorGridlines:{style:"solid",fill:"#DFE6EB",width:1}},
  displayBlanksAs:"gap",chartFill:"#FFFFFF",plotAreaFill:"#FFFFFF"});
 applyPresentationChartFont(c,{fontFamily:font});
}else text(s,"No measured feasible incumbent is available.",75,250,1100,100,36);
text(s,"Dashed segments carry the last measured incumbent to the common "+data.budget.search_work_s+" s work-budget endpoint.",70,625,1140,45,21,false,"#526476");
s=slide("Measured outcomes and confirmation","Source: "+data.source_summary+"\nArea: library_area. A missing confirmation is not a returned design.");
table(s,[["Method","First best (s)","Best area","Confirmed area","WNS (ps)"],...data.methods.map(m=>
 [m.label,fmt(m.first_best_search_elapsed_s),fmt(m.best_area,5),fmt(m.confirmed_area,5),slack(m.confirmed_wns_ps)])],[310,180,220,240,200],170);
text(s,"Area unit: library_area. First best is the earliest search completion at the minimum.\nFresh controls count. Confirmation and HME do not. Zero WNS is only reported.",70,515,1130,110,26);
s=slide("Costs and terminal outcomes","Source: "+data.source_summary+"\nTrial totals are separate diagnostics. Native wall and CPU are nested.");
table(s,[["Method","Trial wall (s)","Trials / failures","Confirmation (s)"],...data.methods.map(m=>
 [m.label,fmt(m.search_trial_wall_s),String(m.trial_count)+" / "+String(Object.entries(m.counts).filter(([k])=>
 !["valid_feasible","valid_infeasible"].includes(k)).reduce((n,[,v])=>n+v,0)),fmt(m.confirmation_wall_s)])],
 [330,240,230,350],170);
text(s,"Failed and censored trials consume budget. They do not supply invented area or train the runtime GP.",70,510,1140,100,27);
text(s,"Trial totals exclude search orchestration overhead; confirmation is separate.",70,610,1140,40,22,false,"#526476");
s=slide("Observed outcome and limitations",citations);
paragraphs(s,data.search_discussion,{step:94,size:25});
text(s,"Evidence covers synthesis and LEC. Physical and silicon sign-off remain untested.",70,635,1130,30,23,false,"#526476");
const candidate=path.join(build,"candidate.pptx");
await(await PresentationFile.exportPptx(pres)).save(candidate);
await finalizePresentation({
 workspaceDir:ROOT,candidatePath:candidate,finalPath:output,
 pythonExecutable:path.join(RUNTIME,"python/python.exe"),
 integrityValidatorPath:path.join(SKILL,"container_tools/inspect_presentation_package_integrity.py"),
 layoutValidatorPath:path.join(SKILL,"container_tools/inspect_presentation_layout_geometry.py"),
 layoutArgs:["--expected-slide-size-emu","12192000,6858000","--validate-heading-fit",
  "--require-native-table-slide","4","--require-native-table-slide","6","--require-native-table-slide","7"],
 explicitTotalSlideCount:8,requiredNativeTableOwnerSlides:[4,6,7],requiredNativeChartOwnerSlides:series.length?[5]:[],
 materializeLiteralChartWorkbooks:true,fontPolicy:{basis:"design",families:[font]},verifyArtifactToolImport:true,
 receiptPath:path.join(build,path.basename(output)+".validation.json")
});
const finalized=Date.now();
const exported=await PresentationFile.importPptx(await FileBlob.load(output));
for(let i=0;i<exported.slides.items.length;i++){
 const blob=await exported.export({slide:exported.slides.items[i],format:"png",scale:1});
 await fs.writeFile(path.join(build,"slide_"+String(i+1).padStart(2,"0")+".png"),new Uint8Array(await blob.arrayBuffer()));
}
console.log(JSON.stringify({pptx:output,slides:8,build_and_finalize_s:(finalized-started)/1000,
 preview_render_s:(Date.now()-finalized)/1000,total_render_s:(Date.now()-started)/1000,visual_review_required:true}));

