"""문항 데이터 로딩 및 검증. 교사는 questions.json만 교체할 수 있습니다."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / 'questions.json'

class DataError(ValueError):
    pass

def require(test, message):
    if not test:
        raise DataError(message)

def unique(rows, label):
    require(isinstance(rows, list) and bool(rows), f'{label}: 비어 있거나 목록이 아닙니다.')
    require(all(isinstance(r, dict) and isinstance(r.get('id'), str) and r['id'].strip() for r in rows), f'{label}: ID가 필요합니다.')
    ids = [r['id'] for r in rows]
    require(len(ids) == len(set(ids)), f'{label}: 중복 ID')
    return set(ids)

def nonempty(row, keys, label):
    for k in keys:
        require(isinstance(row.get(k), str) and row[k].strip(), f'{label}: {k} 누락 또는 공란')

def asset_path(value, root=ROOT):
    require(isinstance(value, str) and bool(value), '이미지 경로 누락')
    base = (Path(root) / 'assets').resolve()
    candidate = (Path(root) / value).resolve()
    require(candidate.is_relative_to(base) and candidate.is_file(), f'이미지 파일을 확인하세요: {value}')
    require(candidate.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.gif'}, '지원하지 않는 이미지 형식')
    return candidate

def validate_data(d, root=ROOT):
    try:
        require(isinstance(d,dict) and d.get('schema_version') == 1, '지원하지 않는 데이터 버전')
        sets=unique(d['sets'],'세트'); unique(d['questions'],'문항')
        for s in d['sets']: nonempty(s,['title'],'세트')
        for q in d['questions']:
            name=q['id']; nonempty(q,['title','number','subject','prompt','source'],name)
            require(q['set_id'] in sets, f'{name}: 세트 ID 오류')
            require(q['model_policy'] in {'after_review','never'},f'{name}: 모범 답안 정책 오류')
            require(isinstance(q['conditions'],list) and q['conditions'] and all(isinstance(c,str) and c.strip() for c in q['conditions']),f'{name}: 작성 조건 오류')
            unique(q['materials'],name+' 자료'); aids=unique(q['answers'],name+' 답란'); unique(q['elements'],name+' 평가요소'); cids=unique(q['concepts'],name+' 복습')
            for m in q['materials']:
                nonempty(m,['title','kind'],name+' 자료')
                if m['kind'] in {'text','poem'}: nonempty(m,['text'],name+' 자료')
                elif m['kind']=='image': asset_path(m['path'],root); nonempty(m,['alt'],name+' 이미지')
                else: raise DataError(f'{name}: 알 수 없는 자료 형식')
            for a in q['answers']:
                nonempty(a,['label','model'],name+' 답란'); require(type(a['points']) is int and a['points']>0,f'{name}: 배점 오류')
            sums={a['id']:0 for a in q['answers']}
            for e in q['elements']:
                nonempty(e,['title','question','hint','frame','warning_prompt'],name+' 평가요소')
                require(e['answer_id'] in aids and type(e['points']) is int and e['points']>0,f'{name}: 평가요소 연결/배점 오류')
                require(isinstance(e.get('scope'),str),f'{name}: scope 오류')
                sums[e['answer_id']]+=e['points']
                require(set(e['rubric'])=={str(i) for i in range(e['points']+1)} and all(isinstance(v,str) and v.strip() for v in e['rubric'].values()),f'{name}: 채점기준 누락')
                unique(e['groups'],name+' 탐색 범주')
                for g in e['groups']:
                    nonempty(g,['label','prompt'],name+' 탐색 범주'); require(isinstance(g['terms'],list) and bool(g['terms']) and all(isinstance(t,str) and t.strip() for t in g['terms']),f'{name}: 탐색 표현 오류')
                require(isinstance(e['concept_ids'],list) and set(e['concept_ids'])<=cids,f'{name}: 복습 연결 오류')
                require(isinstance(e['warning_terms'],list) and all(isinstance(t,str) and t.strip() for t in e['warning_terms']),f'{name}: 확인 표현 오류')
            require(type(q['points']) is int and q['points']==sum(a['points'] for a in q['answers']) and all(sums[a['id']]==a['points'] for a in q['answers']),f'{name}: 배점 합계 불일치')
            for c in q['concepts']:
                nonempty(c,['title','description','example'],name+' 복습'); z=c['quiz']; nonempty(z,['prompt','explanation'],name+' 확인 문제')
                require(isinstance(z['choices'],list) and len(z['choices'])>=2 and all(isinstance(x,str) and x.strip() for x in z['choices']) and type(z['correct']) is int and 0<=z['correct']<len(z['choices']),f'{name}: 확인 문제 오류')
    except (KeyError,TypeError,AttributeError) as ex:
        raise DataError(f'문항 파일의 필수 항목 또는 형식을 확인하세요: {ex}') from ex
    return d

def load_data(path=DATA_PATH):
    path=Path(path)
    try:
        d=json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError,UnicodeError,json.JSONDecodeError) as ex:
        raise DataError(f'문항 파일을 읽을 수 없습니다: {path.name}. 파일 위치와 JSON 형식을 확인하세요.') from ex
    return validate_data(d,path.parent)
