"""批次执行、人工交接及归档。"""
from datetime import date
from fastapi import HTTPException
from app.store import store
from app.services.extract import ExtractService
from app.services.qualification import confirmed, register


def execute_batch(batch_id):
    batch = confirmed('batch', batch_id)
    documents = [confirmed('document', int(x.strip())) for x in batch['合同列表'].split(',') if x.strip().isdigit()]
    if not documents:
        raise HTTPException(422, '合同列表应包含登记记录 ID')
    wanted = batch['字段集合'].split(',')
    results = []
    for doc in documents:
        result = ExtractService().extract_from_document(str(doc['id']), doc.get('附注') or doc['文件名称'])
        results.extend(r for r in result['extracted_records'] if r['字段名称'] in wanted)
    for name in wanted:
        count = sum(r['字段名称'] == name for r in results)
        register('eval_coverage', {'字段名称': name, '样本数': str(count), '评估日期': date.today().isoformat(),
                                   '缺口说明': str(len(documents) - count), '附注': batch['批次编号']})
    return {'batch': batch['批次编号'], 'records': results}


def issue_report(batch_id):
    batch = confirmed('batch', batch_id)
    approved = [x for x in store.rows('eval_coverage') if x.get('附注') == batch['批次编号'] and x['status'] == '已确认']
    if not approved:
        raise HTTPException(409, '尚无确认评估')
    counts = ','.join(f"{x['字段名称']}={x['样本数']}" for x in approved)
    return register('report', {'报告日期': date.today().isoformat(), '合同数量': len(batch['合同列表'].split(',')),
                               '字段覆盖': counts, '附注': batch['批次编号']})


def transfer(handover_id):
    handover = confirmed('handover', handover_id)
    batch = next((x for x in store.rows('batch') if x['批次编号'] == handover['当前批次'] and x['status'] == '已确认'), None)
    if not batch:
        raise HTTPException(409, '没有可移交的批次')
    keys = {'EXTR-' + x.strip() for x in batch['合同列表'].split(',')}
    changed = []
    with store.edit('review'):
        for row in store.rows('review'):
            if row['提取编号'] in keys and row['pending']:
                row['负责人'] = handover['接班人员']
                changed.append(row['id'])
    return {'review_ids': changed, 'owner': handover['接班人员']}


def apply_correction(correction_id):
    correction = confirmed('correct', correction_id)
    with store.edit('extract'):
        for record in store.rows('extract'):
            if record['登记编号'] == correction['提取编号'] and record['提取值'] == correction['错误值']:
                record['提取值'] = correction['正确值']
                record['负责人'] = correction['纠正人员']
                return record
    raise HTTPException(409, '原提取值不符')
