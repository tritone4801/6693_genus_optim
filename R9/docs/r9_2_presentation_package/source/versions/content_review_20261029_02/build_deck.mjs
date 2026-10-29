import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';

const sourceDir=path.dirname(fileURLToPath(import.meta.url));
const workspaceDir=path.dirname(sourceDir);
const args=process.argv.slice(2);
function option(name){const i=args.indexOf(name);return i>=0?args[i+1]:null;}
if(args.includes('--help')){
  console.log('build_deck.mjs --snapshot EXPLICIT_R9_2_SNAPSHOT --contract EXPLICIT_CONTRACT --revision NEW_NAME [--final]');
  process.exit(0);
}
const snapshot=option('--snapshot'),contract=option('--contract'),revision=option('--revision');
if(!snapshot || !contract || !revision || !/^[A-Za-z0-9_-]+$/.test(revision))throw new Error('Explicit snapshot, contract and new revision required');
const buildDir=path.join(workspaceDir,'.build',revision);
const versionDir=path.join(sourceDir,'versions',revision);
const finalPath=path.join(workspaceDir,'output',`R9_2_Course_Presentation_${revision}.pptx`);
for(const p of [buildDir,versionDir,finalPath]){
  try{await fs.access(p);throw new Error('Refuse to replace existing version: '+p);}catch(e){if(e.code!=='ENOENT')throw e;}
}
const runtimeRoot=process.env.R9_PRESENTATION_RUNTIME || 'C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const SKILL_DIR=process.env.R9_PRESENTATION_SKILL || 'C:/Users/15031/.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations';
const RUNTIME_PYTHON=path.join(runtimeRoot,'python/python.exe');
process.env.RUNTIME_NODE_MODULES=path.join(runtimeRoot,'node/node_modules');
process.env.RUNTIME_NODE=path.join(runtimeRoot,'node/bin/node.exe');
process.env.RUNTIME_PYTHON=RUNTIME_PYTHON;
process.env.RUNTIME_BIN_DIR=path.join(runtimeRoot,'bin/override');
process.env.R9_EXECUTION_PROFILE='r9_2';
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(runtimeRoot,'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {finalizePresentation,resolvePresentationFont,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL_DIR,'container_tools/artifact_tool_utils.mjs')).href);
await fs.mkdir(versionDir,{recursive:true});
await fs.mkdir(path.join(buildDir,'renders'),{recursive:true});
const authoringSources=[];
for(const name of ['build_deck.mjs','derive_content.py']){
  const origin=path.join(sourceDir,name),saved=path.join(versionDir,name);
  const bytes=await fs.readFile(origin);
  await fs.writeFile(saved,bytes,{flag:'wx'});
  authoringSources.push({path:origin,saved_copy:saved,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')});
}
const authoringManifestPath=path.join(versionDir,'authoring_sources.json');
const authoringManifestBytes=Buffer.from(JSON.stringify({schema:'r9_2_deck_authoring_sources_v1',revision,sources:authoringSources},null,2)+'\n');
await fs.writeFile(authoringManifestPath,authoringManifestBytes,{flag:'wx'});
async function requireUnchangedAuthoringSources(content){
  const normalize=p=>process.platform==='win32'?path.resolve(p).toLowerCase():path.resolve(p);
  for(const ref of authoringSources){
    for(const p of [ref.path,ref.saved_copy]){
      const bytes=await fs.readFile(p);
      if(bytes.length!==ref.bytes || createHash('sha256').update(bytes).digest('hex')!==ref.sha256)throw new Error('Authoring source changed during build: '+p);
    }
    const inputs=content.inputs.filter(r=>normalize(r.path)===normalize(ref.path));
    if(inputs.length!==1 || inputs[0].bytes!==ref.bytes || inputs[0].sha256!==ref.sha256)throw new Error('Derived content does not bind captured authoring source: '+ref.path);
  }
}
const contentPath=path.join(versionDir,'deck_content.json');
execFileSync(RUNTIME_PYTHON,[path.join(sourceDir,'derive_content.py'),'--snapshot',path.resolve(snapshot),'--contract',path.resolve(contract),'--output',contentPath,...(args.includes('--final')?['--final']:[])],{stdio:'inherit'});
const content=JSON.parse(await fs.readFile(contentPath,'utf8'));
await requireUnchangedAuthoringSources(content);
const font=resolvePresentationFont({fontFamily:'Arial'});
const C={ink:'#12263A',blue:'#245C8A',muted:'#52677A',paper:'#F8FAFC',rule:'#D7E0E7',white:'#FFFFFF'};
const presentation=Presentation.create({slideSize:{width:1280,height:720}});
function text(slide,name,value,x,y,w,h,size=27,color=C.ink,bold=false){
  const s=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  s.text=value;s.text.style={typeface:font,fontSize:size,color,bold,verticalAlignment:'top',alignment:'left',autoFit:'none',wrap:'square',insets:0};return s;
}
function table(slide,spec){
  const rows=spec.table.length,columns=spec.table[0].length;
  const h=spec.height || Math.min(410,rows*61),size=spec.size || 24;
  const t=slide.tables.add({rows,columns,left:64,top:177,width:1152,height:h,values:spec.table,columnWidths:spec.widths});
  t.borders.assign({fill:C.rule,width:0.8,style:'solid'});
  t.cells.block({row:0,column:0,rowCount:rows,columnCount:columns}).assign({fill:C.white,textStyle:{typeface:font,fontSize:size,color:C.ink},margins:{left:13,right:13,top:7,bottom:7},anchor:'center'});
  t.cells.block({row:0,column:0,rowCount:1,columnCount:columns}).assign({fill:C.ink,textStyle:{typeface:font,fontSize:size,color:C.white,bold:true}});
  for(let r=0;r<rows;r++)t.rows[r].height=h/rows;
}
const tableSlides=[],chartSlides=[];
for(const [i,spec] of content.slides.entries()){
  const s=presentation.slides.add();s.background.fill=C.paper;
  if(spec.kind==='cover'){
    s.background.fill=C.ink;
    text(s,'title',spec.title,64,125,1152,200,64,C.white,true);
    text(s,'subtitle',spec.subtitle,64,355,1110,100,33,'#D9E4EB');
    text(s,'author',spec.detail.replace('  |  ','  '),64,492,1110,76,25,'#D9E4EB');
    text(s,'status',spec.closing,64,617,1110,60,27,'#9BC6D6',true);
  }else{
    text(s,'title',spec.title,64,48,1152,96,44,C.ink,true);
    text(s,'page-number',String(i+1).padStart(2,'0'),1168,678,48,25,18,C.muted);
    if(spec.kind==='table'){table(s,spec);tableSlides.push(i+1);}
    else if(spec.kind==='text'){
      let y=183;
      if(spec.lead){text(s,'lead',spec.lead,64,151,1152,100,29,C.blue,true);y=278;}
      const dy=(607-y)/spec.items.length;
      spec.items.forEach((v,n)=>text(s,`body-${n}`,v,64,y+n*dy,1152,dy-10,27));
    }else if(spec.kind==='chart'){
      const xmax=Math.max(...spec.x_values),rawStep=Math.max(xmax/5,0.001);
      const power=10**Math.floor(Math.log10(rawStep));
      const majorUnit=[1,1.5,2,2.5,3,4,5,6,8,10].find(n=>n>=rawStep/power)*power;
      const ch=s.charts.add('scatter',{
        position:{left:64,top:170,width:1152,height:425},
        categories:spec.x_values.map(String),
        series:[{name:'Observed best feasible library_area',values:spec.y_values,xValues:spec.x_values,line:{fill:C.blue,width:2},marker:{symbol:'none'}}],
        scatterOptions:{style:'line'},hasLegend:false,
        xAxis:{title:{text:'Actual owner elapsed (s)',textStyle:{fontSize:24,fill:C.ink}},
          textStyle:{fontSize:22,fill:C.ink},numberFormatCode:'0',min:0,max:Math.ceil(xmax/majorUnit)*majorUnit,majorUnit},
        yAxis:{title:{text:'Library area',textStyle:{fontSize:24,fill:C.ink}},
          textStyle:{fontSize:22,fill:C.ink},numberFormatCode:'0.00000',majorGridlines:{fill:C.rule,width:0.7,style:'solid'}},
        chartFill:'none',plotAreaFill:'none',chartLine:{fill:'none',width:0}
      });
      applyPresentationChartFont(ch,{fontFamily:font});chartSlides.push(i+1);
    }else throw new Error('Unsupported slide kind '+spec.kind);
    text(s,'conclusion',spec.closing,64,625,1110,55,23,C.blue,true);
  }
  s.speakerNotes.text=spec.notes+'\n\nSources:\n'+spec.sources.join('\n');
}
await fs.writeFile(path.join(versionDir,'deck_editable.json'),JSON.stringify(presentation.toProto(),null,2));
await fs.writeFile(path.join(versionDir,'speaker_notes.md'),content.slides.map((s,i)=>`## ${i+1}. ${s.title.replaceAll('\n',' ')}\n\n${s.notes}\n\nSources: ${s.sources.join(', ')}\n`).join('\n'));
const candidatePath=path.join(buildDir,'draft.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
await fs.mkdir(path.dirname(finalPath),{recursive:true});
await finalizePresentation({workspaceDir,candidatePath,finalPath,
  explicitTotalSlideCount:content.slides.length,requiredNativeTableOwnerSlides:tableSlides,requiredNativeChartOwnerSlides:chartSlides,
  materializeLiteralChartWorkbooks:true,pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL_DIR,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',...tableSlides.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
  receiptPath:path.join(buildDir,'validation.json')});
const finalized=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for(const [i,s] of finalized.slides.items.entries()){
  const png=await finalized.export({slide:s,format:'png',scale:1});
  await fs.writeFile(path.join(buildDir,'renders',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
await requireUnchangedAuthoringSources(content);
await fs.writeFile(path.join(versionDir,'build.json'),JSON.stringify({schema:'r9_2_course_deck_build_v1',revision,finalPath,snapshot:content.snapshot,contract:content.contract,status:content.status,
  authoring_sources:authoringSources,authoring_manifest:{path:authoringManifestPath,bytes:authoringManifestBytes.length,sha256:createHash('sha256').update(authoringManifestBytes).digest('hex')},
  native_launches:0,visual_review_required:true},null,2));
console.log(JSON.stringify({finalPath,slides:finalized.slides.items.length,status:content.status,validationReceipt:path.join(buildDir,'validation.json')}));
