"""규칙 기반 형성평가 점검. 의미 점수/정오 판정은 반환하지 않습니다."""
import re
import unicodedata


def normalize(text):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text)).strip().casefold()

def compact(text):
    return re.sub(r'\s+', '', normalize(text))

def input_status(text):
    if not isinstance(text,str): return 'invalid'
    if not normalize(text): return 'empty'
    if not any(ch.isalpha() for ch in text): return 'nonprose'
    return 'present'

def find_terms(text, terms):
    norm=compact(text)
    return [term for term in terms if compact(term) and compact(term) in norm]

def scope_text(text, target, scopes):
    """명시 표기가 단순할 때만 범위를 참고용으로 분리. 복합·무표기는 전체 사용."""
    if not target: return text,'whole'
    scopes=list(dict.fromkeys(x for x in scopes if x))
    if len(scopes)<2: return text,'whole'
    matches=list(re.finditer('|'.join(re.escape(x) for x in scopes),text))
    if len(matches)!=len(scopes) or set(m.group() for m in matches)!=set(scopes) or text[:matches[0].start()].strip():
        return text,'uncertain'
    for i,m in enumerate(matches):
        if m.group()==target:
            end=matches[i+1].start() if i+1<len(matches) else len(text)
            return text[m.end():end],'explicit_reference'
    return text,'uncertain'

def check_element(element, text, scopes=()):
    status=input_status(text)
    result={'element_id':element['id'],'input_status':status,'scope':'whole','signals':{},'warning_signals':[], 'semantic_status':'additional_review', 'feedback':[], 'question':element['question']}
    if status in {'empty','invalid'}:
        result['feedback']=['답안을 작성한 후 점검해 보세요.']; return result
    if status=='nonprose':
        result['feedback']=['숫자나 기호만 입력했는지 확인하고 자신의 생각을 문장으로 작성해 보세요.']; return result
    part,scope=scope_text(text,element.get('scope',''),scopes)
    result['scope']=scope
    result['signals']={g['id']:find_terms(part,g['terms']) for g in element['groups']}
    result['warning_signals']=find_terms(part,element['warning_terms'])
    if result['warning_signals']: result['feedback'].append(element['warning_prompt'])
    if scope=='uncertain': result['feedback'].append('두 글의 설명을 각각 작성했는지 확인해 보세요. 글 번호는 필수가 아닙니다.')
    # 미탐색은 의미 누락이 아니다. 단정하지 않는 질문만 선택한다.
    for g in element['groups']:
        if not result['signals'][g['id']] and len(result['feedback'])<2:
            result['feedback'].append(g['prompt'])
    if not result['feedback']: result['feedback'].append(element['question'])
    return result

def check_answers(question, answers):
    if not isinstance(answers,dict): answers={}
    out={}
    for e in question['elements']:
        scopes=[x['scope'] for x in question['elements'] if x['answer_id']==e['answer_id']]
        out[e['id']]=check_element(e,answers.get(e['answer_id'],''),scopes)
    return out
