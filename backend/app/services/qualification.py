"""从已确认标注构建语料，并在合同案例上验证当前提取规则。"""
from fastapi import HTTPException
from app.store import store
from app.ml.extractor import get_extractor
from app.services.keyword import KeywordService
from app.services.pattern import PatternService
from app.services import service_for


def confirmed(module, key):
    entry = store.find(module, key)
    if not entry or entry['status'] != '已确认':
        raise HTTPException(409, f'{module} 记录 {key} 尚未确认')
    return entry


def register(module, values):
    service = service_for(module)
    entry, missing = service.create_entry(values)
    if missing:
        raise HTTPException(422, missing)
    return entry


def build_corpus(version, ids):
    samples = [confirmed('sample', key) for key in ids]
    fields = sorted({s['标注字段'] for s in samples if s.get('标注字段')})
    return register('corpus', {'版本编号': version, '样本数量': len(samples),
                                '字段覆盖': ','.join(fields), '附注': ','.join(map(str, ids))})


def evaluate(corpus_id, case_ids, name):
    corpus = confirmed('corpus', corpus_id)
    cases = [confirmed('verify', i) for i in case_ids]
    keywords = KeywordService().get_active_keywords_map()
    patterns = PatternService().get_active_patterns_map()
    matches = 0
    for case in cases:
        prediction = get_extractor().extract(case['测试文本'], keywords, patterns)
        field = case['期望字段']
        actual = prediction['fields'].get(field, {}).get('value', '')
        if field in corpus['字段覆盖'].split(',') and actual and actual == case['提取结果']:
            matches += 1
        else:
            register('confusion', {'预测字段': actual or '未提取', '实际字段': field,
                                   '混淆次数': 1, '样本编号': case['案例编号'], '附注': name})
    return register('model', {'模型名称': name, '训练语料': corpus['版本编号'],
                              '精确率': str(round(matches / len(cases), 4)),
                              '附注': ','.join(map(str, case_ids))})


def recommend_release(model_id, threshold_id, reviewer):
    model = confirmed('model', model_id)
    limit = confirmed('threshold', threshold_id)
    if limit['适用模型'] != model['模型名称']:
        raise HTTPException(409, '阈值未用于该模型')
    try:
        score, minimum = float(model['精确率']), float(limit['最低得分'])
    except (ValueError, TypeError):
        raise HTTPException(422, '评分与阈值应为小数')
    if not 0 <= minimum <= score <= 1:
        raise HTTPException(409, '验证未达发布要求')
    return register('release', {'发布编号': f'R{model_id}', '模型版本': model['模型名称'],
                                '审核人员': reviewer, '附注': limit['阈值名称']})
