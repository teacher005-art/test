"""세션에 보관하는 순수 상태 함수. 파일·DB·외부 API로 답안을 저장하지 않음."""
from copy import deepcopy
from grading import check_answers,input_status

STATUSES={'yes','revise','unsure'}

def new_state(q):
    return dict(draft={a['id']:'' for a in q['answers']}, first=None, submitted=None, dirty=False, results={}, statuses={}, helps={}, history=[], review_history=[], comparison=None, revision=None, reflection='', finished=False, model_seen=False, quiz_results={}, quiz_choices={})

def edit(s,q,aid,text):
    if aid not in s['draft'] or not isinstance(text,str): raise ValueError('잘못된 답안 입력')
    if s['draft'][aid]==text: return
    s['draft'][aid]=text
    s['dirty']=True
    for e in q['elements']:
        if e['answer_id']==aid:
            s['statuses'].pop(e['id'],None); s['results'].pop(e['id'],None); s['helps'].pop(e['id'],None)
    s['comparison']=None; s['revision']=None; s['finished']=False

def current(s): return not s['dirty'] and s['submitted'] is not None and s['submitted']==s['draft']

def submit(s,q):
    if not any(input_status(v)=='present' for v in s['draft'].values()):
        return False
    snapshot=deepcopy(s['draft'])
    results=check_answers(q,snapshot)
    if s['first'] is None: s['first']=deepcopy(snapshot)
    changed=s['submitted']!=snapshot
    s['submitted']=snapshot; s['results']=results; s['dirty']=False
    s['history'].append({'answers':deepcopy(snapshot),'after_model':s['model_seen']})
    if changed: s['finished']=False
    return True

def self_review(s,q,eid,status):
    if not current(s) or status not in STATUSES or eid not in s['results'] or s['results'][eid]['input_status']!='present':
        return False
    s['statuses'][eid]=status; s['review_history'].append((eid,status)); s['finished']=False; s['revision']=None
    return True

def reviewed(s,q):
    return current(s) and all(input_status(v)=='present' for v in s['draft'].values()) and all(s['statuses'].get(e['id']) in STATUSES for e in q['elements']) and (not q.get('comparison_question') or s['comparison'] in STATUSES)

def revision_done(s,q,decision):
    if not reviewed(s,q) or decision not in {'revised','no_change','needs_review'}: return False
    if decision=='revised' and s['first']==s['submitted']: return False
    if decision=='no_change' and ('revise' in s['statuses'].values() or s['comparison']=='revise'): return False
    s['revision']=decision; return True

def can_reflect(s,q): return reviewed(s,q) and s['revision'] is not None

def can_show_model(s,q): return q['model_policy']=='after_review' and can_reflect(s,q)

def finish(s,q):
    if not can_reflect(s,q): return False
    s['finished']=True; return True

def progress(s,q):
    steps=[any(input_status(v)=='present' for v in s['draft'].values()),current(s) and all(input_status(v)=='present' for v in s['draft'].values()),reviewed(s,q),can_reflect(s,q),s['finished'] and can_reflect(s,q)]
    return sum(bool(x) for x in steps),len(steps)

def recommended(s,q):
    chosen={eid for eid,status in s['review_history'] if status in {'revise','unsure'}}
    return {cid for e in q['elements'] if e['id'] in chosen for cid in e['concept_ids']}

def set_progress(states, questions):
    return sum(bool(states.get(q['id'],{}).get('finished')) for q in questions),len(questions)
