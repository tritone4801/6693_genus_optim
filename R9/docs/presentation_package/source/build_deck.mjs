import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';

const sourceDir=path.dirname(fileURLToPath(import.meta.url));
const workspaceDir=path.dirname(sourceDir);
const args=process.argv.slice(2);
if(args.includes('--help')){console.log('build_deck.mjs --snapshot <immutable epoch2 analysis directory> --revision <new version name> [--final]');process.exit(0);}
function option(name){const i=args.indexOf(name);return i>=0?args[i+1]:null;}
const snapshot=option('--snapshot'),revision=option('--revision');
if(!snapshot || !revision || !/^[A-Za-z0-9_-]+$/.test(revision))throw new Error('An explicit --snapshot and a new --revision are required.');
const buildDir=path.join(workspaceDir,'.build',revision);
const versionDir=path.join(sourceDir,'versions',revision);
const finalPath=path.join(workspaceDir,'output',`R9_1_Course_Presentation_${revision}.pptx`);
for(const p of [versionDir,finalPath]){try{await fs.access(p);throw new Error('Refuse to replace existing version: '+p);}catch(e){if(e.code!=='ENOENT')throw e;}}
const runtimeRoot=process.env.R9_PRESENTATION_RUNTIME || 'C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const SKILL_DIR=process.env.R9_PRESENTATION_SKILL || 'C:/Users/15031/.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations';
const RUNTIME_PYTHON=path.join(runtimeRoot,'python/python.exe');
process.env.RUNTIME_NODE_MODULES=path.join(runtimeRoot,'node/node_modules');
process.env.RUNTIME_NODE=path.join(runtimeRoot,'node/bin/node.exe');
process.env.RUNTIME_PYTHON=RUNTIME_PYTHON;
process.env.RUNTIME_BIN_DIR=path.join(runtimeRoot,'bin/override');
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(runtimeRoot,'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {finalizePresentation,resolvePresentationFont}=await import(pathToFileURL(path.join(SKILL_DIR,'container_tools/artifact_tool_utils.mjs')).href);
await fs.mkdir(versionDir,{recursive:true});
const contentPath=path.join(versionDir,'deck_content.json');
execFileSync(RUNTIME_PYTHON,[path.join(sourceDir,'derive_content.py'),'--snapshot',path.resolve(snapshot),'--output',contentPath,...(args.includes('--final')?['--final']:[])],{stdio:'inherit'});
const content=JSON.parse(await fs.readFile(contentPath,'utf8'));
const font=resolvePresentationFont({fontFamily:'Arial'});
const fontPolicy={basis:'design',families:[font]};
const C={ink:'#12263A',blue:'#245C8A',muted:'#52677A',paper:'#F8FAFC',rule:'#D7E0E7',white:'#FFFFFF',teal:'#006C70'};
const W=1280,H=720;
const presentation=Presentation.create({slideSize:{width:W,height:H}});

function text(slide,name,value,x,y,w,h,size=27,color=C.ink,bold=false){
  const s=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  s.text=value;s.text.style={typeface:font,fontSize:size,color,bold,verticalAlignment:'top',alignment:'left',autoFit:'none',wrap:'square',insets:0};
  return s;
}
function heading(slide,title,index){
  text(slide,'slide-title',title,64,48,1152,96,44,C.ink,true);
  text(slide,'page-number',String(index+1).padStart(2,'0'),1168,660,48,25,18,C.muted);
}
function closing(slide,value,y=605){text(slide,'conclusion',value,64,y,1110,70,25,C.blue,true);}
function table(slide,values,{x=64,y=182,w=1152,h=340,widths,size=24}={}){
  const rows=values.length,columns=values[0].length;
  const t=slide.tables.add({rows,columns,left:x,top:y,width:w,height:h,values,
    columnWidths:widths || Array(columns).fill(w/columns)});
  t.borders.assign({fill:C.rule,width:0.8,style:'solid'});
  t.cells.block({row:0,column:0,rowCount:rows,columnCount:columns}).assign({
    fill:C.white,textStyle:{typeface:font,fontSize:size,color:C.ink},
    margins:{left:18,right:18,top:8,bottom:8},anchor:'center'});
  t.cells.block({row:0,column:0,rowCount:1,columnCount:columns}).assign({fill:C.ink,
    textStyle:{typeface:font,fontSize:size,color:C.white,bold:true}});
  for(let r=0;r<rows;r++)t.rows[r].height=h/rows;
  return t;
}
function paragraphs(slide,items,x,y,w,dy,size=27){
  items.forEach((v,i)=>text(slide,`paragraph-${x}-${i}`,v,x,y+i*dy,w,dy-15,size));
}

for(const [i,spec] of content.slides.entries()){
  const s=presentation.slides.add();s.background.fill=C.paper;
  if(spec.kind==='cover'){
    s.background.fill=C.ink;
    text(s,'course',spec.course,64,56,1000,40,25,'#BBD0DE');
    text(s,'cover-title',spec.title,64,190,1144,174,64,C.white,true);
    text(s,'cover-subtitle',spec.subtitle,64,405,1090,90,31,'#D9E4EB');
    text(s,'interim-status',content.status_label,64,575,1110,32,23,'#9BC6D6',true);
    text(s,'snapshot',`${content.snapshot_date}\n${content.status_text}`,64,610,1152,84,22,'#D9E4EB');
  }else{
    heading(s,spec.title,i);
    if(spec.kind==='contract'){
      text(s,'lead',spec.lead,64,142,1110,54,29,C.blue,true);
      table(s,spec.table,{y:220,h:330,widths:[285,867]});closing(s,spec.closing);
    }else if(spec.kind==='history'){
      text(s,'left-heading',spec.left_heading,64,178,525,48,31,C.blue,true);
      text(s,'right-heading',spec.right_heading,675,178,525,48,31,C.teal,true);
      paragraphs(s,spec.left_items,64,255,525,105,28);
      paragraphs(s,spec.right_items,675,255,525,105,28);closing(s,spec.closing,610);
    }else if(spec.kind==='transforms'){
      table(s,spec.table,{y:178,h:345,widths:[330,822]});closing(s,spec.closing,575);
    }else if(spec.kind==='rotate'){
      text(s,'lead',spec.lead,64,142,1152,60,29,C.blue);
      text(s,'relation',spec.equations.join('\n'),64,225,1152,125,33,C.ink,true);
      table(s,spec.table,{y:365,h:205,widths:[190,270,692]});closing(s,spec.closing,610);
    }else if(spec.kind==='proof'){
      table(s,spec.table,{y:178,h:365,widths:[200,448,504]});closing(s,spec.closing,590);
    }else if(spec.kind==='baseline'){
      table(s,spec.table,{y:178,h:245,widths:[210,314,314,314]});
      paragraphs(s,spec.steps,64,460,1130,48,27);closing(s,spec.closing,625);
    }else if(spec.kind==='baseline_results'){
      text(s,'baseline-status',spec.lead,64,146,1152,44,28,C.blue,true);
      table(s,spec.table,{y:210,h:300,widths:[205,260,140,190,357],size:23});
      paragraphs(s,spec.steps,64,536,1152,38,24);
      text(s,'conclusion',spec.closing,64,632,1110,60,23,C.blue,true);
    }else if(spec.kind==='mechanism'){
      text(s,'measured-area-change',spec.lead,64,146,1152,44,29,C.blue,true);
      table(s,spec.table,{y:210,h:190,widths:[470,341,341],size:24});
      text(s,'left-heading',spec.left_heading,64,430,525,42,28,C.blue,true);
      text(s,'right-heading',spec.right_heading,675,430,525,42,28,C.teal,true);
      text(s,'connectivity-evidence',spec.left_text,64,480,550,110,25);
      text(s,'path-evidence',spec.right_text,675,480,540,110,25);
      text(s,'conclusion',spec.closing,64,620,1110,62,23,C.blue,true);
    }else if(spec.kind==='factorial_results'){
      text(s,'lead',spec.lead,64,145,1152,52,27,C.blue,true);
      table(s,spec.table,{y:215,h:335,widths:[192,240,240,240,240],size:23});
      text(s,'factor-definitions',spec.definitions,64,566,1152,66,23,C.ink);
      text(s,'conclusion',spec.closing,64,645,1110,48,22,C.blue,true);
    }else if(spec.kind==='recipe_results'){
      text(s,'lead',spec.lead,64,145,1152,58,26,C.blue,true);
      table(s,spec.table,{y:235,h:260,widths:[140,225,225,250,312],size:23});
      text(s,'scope',spec.details,64,530,1152,74,24,C.ink);
      text(s,'conclusion',spec.closing,64,625,1110,64,23,C.blue,true);
    }else if(spec.kind==='physical_results'){
      text(s,'lead',spec.lead,64,145,1152,58,26,C.blue,true);
      table(s,spec.table,{y:235,h:260,widths:[250,210,240,180,272],size:23});
      text(s,'physical-limits',spec.details,64,530,1152,74,24,C.ink);
      text(s,'conclusion',spec.closing,64,625,1110,64,23,C.blue,true);
    }else if(spec.kind==='physical_failure'){
      text(s,'lead',spec.lead,64,145,1152,58,26,C.blue,true);
      table(s,spec.table,{y:225,h:300,widths:[340,812],size:24});
      text(s,'physical-limits',spec.details,64,550,1152,70,24,C.ink);
      text(s,'conclusion',spec.closing,64,635,1110,56,23,C.blue,true);
    }else if(spec.kind==='pilot'){
      table(s,spec.table,{y:174,h:392,widths:[350,802]});closing(s,spec.closing,603);
    }else if(spec.kind==='confirmation'){
      text(s,'lead',spec.lead,64,155,1110,50,29,C.blue,true);
      text(s,'repeats',spec.large,64,235,1152,70,39,C.ink,true);
      text(s,'gain-rule',spec.equation,64,340,1152,90,30,C.teal,true);
      paragraphs(s,spec.items,64,445,1130,50,26);closing(s,spec.closing,620);
    }else if(spec.kind==='cost'){
      table(s,spec.table,{y:175,h:300,widths:[470,280,402],size:23});
      text(s,'nested-limits',spec.limits,64,515,1110,70,27,C.ink);
      closing(s,spec.closing,610);
    }
  }
  s.speakerNotes.text=spec.notes+'\n\nSources:\n'+spec.sources.map(p=>'D:/Cadence_projects/6693_genus_optim/'+p).join('\n');
}

await fs.mkdir(path.join(buildDir,'renders'),{recursive:true});
await fs.writeFile(path.join(versionDir,'deck_editable.json'),JSON.stringify(presentation.toProto(),null,2));
await fs.writeFile(path.join(versionDir,'speaker_notes.md'),content.slides.map((s,i)=>`## ${i+1}. ${s.title.replaceAll('\n',' ')}\n\n${s.notes}\n\nSources: ${s.sources.join(', ')}\n`).join('\n'));
const candidatePath=path.join(buildDir,`draft_${revision}.pptx`);
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
const nativeTableKinds=new Set(['contract','transforms','rotate','proof','baseline','baseline_results','mechanism','pilot','factorial_results','recipe_results','physical_results','physical_failure','cost']);
const nativeTableSlides=content.slides.flatMap((spec,index)=>nativeTableKinds.has(spec.kind)?[index+1]:[]);
const result=await finalizePresentation({workspaceDir,candidatePath,finalPath,
  explicitTotalSlideCount:content.slides.length,requiredNativeTableOwnerSlides:nativeTableSlides,requiredNativeChartOwnerSlides:[],
  pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
    ...nativeTableSlides.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy,verifyArtifactToolImport:true,
  receiptPath:path.join(buildDir,`${revision}.validation.json`)});
// Render the finalized file, so visual inspection follows the delivered bytes.
const finalized=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for(const [i,s] of finalized.slides.items.entries()){
  const png=await finalized.export({slide:s,format:'png',scale:1});
  await fs.writeFile(path.join(buildDir,'renders',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
for(const name of ['deck_content.json','deck_editable.json','speaker_notes.md'])await fs.copyFile(path.join(versionDir,name),path.join(sourceDir,name));
await fs.writeFile(path.join(sourceDir,'current_version.json'),JSON.stringify({revision,finalPath,versionDir,snapshot:content.snapshot},null,2));
console.log(JSON.stringify({finalPath,slides:finalized.slides.items.length,snapshot:content.snapshot.directory,validationReceipt:path.join(buildDir,`${revision}.validation.json`)}));
