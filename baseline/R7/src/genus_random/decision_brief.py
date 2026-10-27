"""Small decision attachment produced inside the existing publication tail."""
from pathlib import Path
import hashlib
import json
import os
import time
import zipfile


def build_decision_brief(output, statuses, budget, *, source_root, manifest, deadline_utc):
    """Copy bounded current conclusions, never the large ancestor archives."""
    output=Path(output).resolve();root=Path(source_root).resolve()
    destination=output/'decision_brief.zip';partial=output/'decision_brief.partial.zip'
    def guard():
        if time.time()>=deadline_utc:raise TimeoutError('Decision attachment exceeded publication tail')
    guard()
    if destination.exists() or partial.exists():raise ValueError('Decision attachment already exists')
    source_documents={};documents={};total=0
    for key,reference in manifest['status_documents'].items():
        path=(root/reference['path']).resolve()
        if not path.is_relative_to(root):raise ValueError('Decision source outside current payload')
        with path.open('rb') as stream:raw=stream.read(1024*1024+1)
        total+=len(raw)
        if len(raw)>1024*1024 or total>8*1024*1024:raise ValueError('Decision sources exceed compact bound')
        if hashlib.sha256(raw).hexdigest()!=reference['sha256']:raise ValueError('Decision source changed')
        if key not in {'software','resource','technology','fixed','random'}:raise ValueError('Unknown decision dimension')
        documents['status/'+key+'.json']=raw;source_documents[key]=reference
        guard()
    # The report is written before sealing; terminal costs below come from the
    # actual sealed owner, including its conservative tail debit exactly once.
    report=root/'DECISION_REPORT_ZH.md'
    if report.is_file():
        with report.open('rb') as stream:raw=stream.read(1024*1024+1)
        if len(raw)>1024*1024:raise ValueError('Decision report exceeds 1 MiB compact bound')
        documents['DECISION_REPORT_ZH.md']=raw
    metadata={'schema':'sha256_decision_brief_v3','protocol_id':manifest['protocol_id'],
        'statuses':statuses,'budget':budget,'source_status_documents':source_documents,
        'prepared_utc':time.time(),'publication_tail_deadline_utc':deadline_utc,
        'scope':'Decision summary only; full transitive raw evidence is in the adjacent exchange',
        'future_publisher_return_is_not_claimed':True}
    documents['DECISION.json']=json.dumps(metadata,ensure_ascii=False,indent=2).encode('utf-8')
    fields=[('总体状态','overall_status'),('软件','software_admission_status'),
        ('资源','resource_gate_status'),('模型','technology_qualification_status'),
        ('基线','baseline_admission'),('固定试验','fixed_validation_status'),
        ('随机研究','random_campaign_status')]
    lines=['# SHA256 ASAP7 决策精简包','','本包用于快速决策。完整原始证据和历史依赖位于同目录的 EXCHANGE.zip。','',
           '| 项目 | 当前结论 |','|---|---|']
    lines.extend('| '+label+' | '+str(statuses.get(key,'not_supplied'))+' |' for label,key in fields)
    lines+=['','成本以 DECISION.json 中实际封账记录为准，包含一次 120 秒发布尾部保守计费。',
        'status/ 保存当前各项判断的原文；它们引用的完整证据需从 EXCHANGE.zip 获取。',
        '该精简包生成于发布返回之前；最终 transport/promotion 观察保存在包外发布回执。','']
    documents['README_ZH.md']='\n'.join(lines).encode('utf-8')
    with partial.open('xb') as stream:
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
            for name,raw in sorted(documents.items()):
                guard();archive.writestr(name,raw)
        stream.flush();os.fsync(stream.fileno())
    guard()
    with zipfile.ZipFile(partial) as archive:
        if set(archive.namelist())!=set(documents) or archive.testzip() is not None:
            raise ValueError('Decision attachment did not close/read back correctly')
    os.replace(partial,destination)
    if os.name!='nt':
        fd=os.open(output,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    guard()
    return destination
