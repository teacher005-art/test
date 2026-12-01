"""답안연구소: Streamlit 학생용 형성평가 웹앱."""
from html import escape
import hashlib
import json
import streamlit as st
from data import ROOT, DataError, load_data, asset_path
from grading import input_status
from learning import (new_state, edit, current, submit, self_review, reviewed, revision_done,
                      can_reflect, can_show_model, finish, progress, recommended, set_progress)

st.set_page_config(page_title='답안연구소', page_icon=None, layout='wide', initial_sidebar_state='expanded')
try:
    bank=load_data()
except DataError as ex:
    st.error('문항 데이터를 불러올 수 없습니다. 교사에게 알려 주세요.')
    st.caption(str(ex)); st.stop()
try:
    st.markdown((ROOT/'assets/style.css').read_text(encoding='utf-8'),unsafe_allow_html=True)
except (OSError,UnicodeError):
    st.warning('디자인 파일을 읽을 수 없어 기본 디자인으로 표시합니다.')

ss=st.session_state
# 데이터가 교체되면 이전 구조의 답안과 혼용하지 않음.
fingerprint=hashlib.sha256(json.dumps(bank,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
if ss.get('al_version')!=fingerprint:
    for key in list(ss.keys()):
        if key.startswith('al_'): del ss[key]
    ss.al_version=fingerprint
    ss.al_states={}; ss.al_page='학습 홈'; ss.al_qid=bank['questions'][0]['id']; ss.al_set=bank['sets'][0]['id']
    ss.al_reset=None; ss.al_notice=''
questions={q['id']:q for q in bank['questions']}
sets={s['id']:s for s in bank['sets']}
for q in questions.values():
    if q['id'] not in ss.al_states: ss.al_states[q['id']]=new_state(q)

def navigate(page,qid=None):
    if qid is not None: ss.al_qid=qid; ss.al_set=questions[qid]['set_id']
    ss.al_page=page
    ss.al_reset=None

def state_for(qid): return ss.al_states[qid]
def key_for(qid,kind,ident=''): return f'al_w_{len(qid)}_{qid}_{kind}_{ident}'
def on_answer(qid,aid,k):
    try: edit(state_for(qid),questions[qid],aid,ss[k])
    except (KeyError,ValueError): ss.al_notice='답안 변경을 반영하지 못했습니다. 다시 입력해 주세요.'
def on_submit(qid):
    s=state_for(qid); q=questions[qid]
    try:
        if submit(s,q): ss.al_notice='답안 점검을 요청했습니다. 아래 질문을 확인해 보세요.'
        else: ss.al_notice='먼저 한 개 이상의 답안을 문장으로 작성해 주세요.'
    except (ValueError,TypeError,KeyError): ss.al_notice='답안 점검 중 문제가 발생했습니다. 입력 내용을 확인하고 다시 시도해 주세요.'
def on_review(qid,eid,k):
    self_review(state_for(qid),questions[qid],eid,ss[k])
def on_comparison(qid,k):
    s=state_for(qid)
    if current(s): s['comparison']=ss[k]; s['revision']=None; s['finished']=False

def reveal(qid,eid):
    s=state_for(qid)
    if current(s): s['helps'][eid]=min(2,s['helps'].get(eid,0)+1)
def on_revision(qid,decision):
    if revision_done(state_for(qid),questions[qid],decision): navigate('성찰',qid)
    else: ss.al_notice='자기 점검을 마치고 수정 여부를 확인해 주세요.'
def on_reflect(qid,k): state_for(qid)['reflection']=ss[k]
def on_model(qid):
    if can_show_model(state_for(qid),questions[qid]): state_for(qid)['model_seen']=True

def on_finish(qid):
    if finish(state_for(qid),questions[qid]): navigate('학습 기록',qid)
    else: ss.al_notice='최종 자기 점검을 완료한 후 학습을 마무리해 주세요.'
def ask_reset(qid): ss.al_reset=qid
def cancel_reset(): ss.al_reset=None
def reset(qid):
    ss.al_states[qid]=new_state(questions[qid]); ss.al_reset=None
    for k in list(ss.keys()):
        if k.startswith(f'al_w_{len(qid)}_{qid}_'): del ss[k]
    ss.al_notice='이 문항의 현재 세션 기록을 초기화했습니다.'
    navigate('문항 학습',qid)

def radio_state(label, options, value, key, callback, args=(), format_func=str):
    # 위젯이 화면에서 사라져도 별도의 상태 객체에서 복구.
    if key not in ss or ss[key]!=value: ss[key]=value
    st.radio(label,options,index=None,key=key,format_func=format_func,on_change=callback,args=args)

LABELS={'yes':'충분히 설명했다고 생각해요.','revise':'이 부분을 보완하고 싶어요.','unsure':'잘 모르겠어요.'}
STATUS_LABEL={'yes':'조건 충족 · 자기 확인','revise':'보완 필요 · 자기 확인','unsure':'추가 확인 필요','':'자기 점검 필요'}

with st.sidebar:
    st.markdown('<div class="al-brand">답안연구소</div>',unsafe_allow_html=True)
    st.caption('ANSWER LAB · 서·논술형 학습')
    for page in ['학습 홈','문항 학습','개념 복습','학습 기록']:
        st.button(page, key='al_nav_'+page, type='primary' if ss.al_page==page else 'secondary',use_container_width=True,on_click=navigate,args=(page,))
    st.divider()
    st.caption('점수가 아닌 답안 개선을 위한 학습 공간입니다. 이름·학번 등 개인정보를 입력하지 마세요. 현재 연결된 세션에서만 기록을 유지합니다. 새로고침 또는 연결 종료 시 기록이 사라질 수 있습니다.')

if ss.al_notice:
    st.info(ss.al_notice); ss.al_notice=''
if ss.al_reset:
    st.warning('이 문항의 답안, 점검, 도움말, 복습 및 성찰 기록을 삭제할까요? 되돌릴 수 없습니다.')
    r1,r2=st.columns(2)
    r1.button('초기화 확인',key='al_reset_yes',on_click=reset,args=(ss.al_reset,))
    r2.button('취소',key='al_reset_no',on_click=cancel_reset)


def show_progress(s,q):
    done,total=progress(s,q)
    st.progress(done/total,text=f'학습 진행 {done}/{total}단계 · 성취도나 점수가 아닙니다.')
    names=['자료 확인','답안 작성','점검','수정','성찰']
    st.caption('  →  '.join(names))

def select_set():
    ids=list(sets)
    if ss.get('al_set_widget')!=ss.al_set: ss.al_set_widget=ss.al_set
    def change(): ss.al_set=ss.al_set_widget
    return st.selectbox('문항 세트',ids,format_func=lambda x:sets[x]['title'],key='al_set_widget',on_change=change)

def show_home():
    st.title('오늘의 학습'); st.caption('문항을 선택하고 나의 답안을 발전시켜 보세요.')
    sid=select_set(); subset=[q for q in questions.values() if q['set_id']==sid]
    done,total=set_progress(ss.al_states,subset)
    active=sum(bool(s['history'] or any(v.strip() for v in s['draft'].values())) and not s['finished'] for q in subset for s in [state_for(q['id'])])
    c1,c2,c3=st.columns(3); c1.metric('전체 문항',total); c2.metric('학습 완료',done); c3.metric('학습 중',active)
    if total: st.progress(done/total,text=f'세트 학습 완료 {done}/{total}문항')
    else: st.info('이 세트에는 아직 문항이 없습니다.')
    for q in subset:
        s=state_for(q['id']); n,t=progress(s,q)
        with st.container(border=True):
            st.caption(f"{q['subject']} · {q['number']} · {'학습 완료' if s['finished'] else '학습 중' if n else '학습 전'}")
            st.subheader(q['title']); st.write(f"제시 자료 {len(q['materials'])}개 · 소문항 {len(q['answers'])}개 · 평가요소 {len(q['elements'])}개")
            st.progress(n/t,text=f'{n}/{t} 단계')
            st.button('학습 이어 하기' if n else '학습 시작하기',key=key_for(q['id'],'start'),type='primary',on_click=navigate,args=('문항 학습',q['id']))
    st.caption('현재 학습 세션에 한해 기록을 확인할 수 있습니다.')

def render_material(m,font):
    st.markdown(f"**{escape(m['id'])} {escape(m['title'])}**")
    if m['kind']=='image':
        try: st.image(str(asset_path(m['path'])),caption=m['alt'],use_container_width=True)
        except (DataError,OSError,RuntimeError): st.error('이미지 자료를 표시할 수 없습니다. 교사에게 알려 주세요.')
    else:
        st.markdown(f'<div class="al-passage" style="font-size:{font}rem">{escape(m["text"])}</div>',unsafe_allow_html=True)
    if m.get('author'): st.markdown(f'<div class="al-author">— {escape(m["author"])}, 「{escape(m["title"])}」</div>',unsafe_allow_html=True)

def show_materials(q):
    st.subheader('읽기 자료')
    font=st.select_slider('자료 글자 크기',options=[1.0,1.1,1.2,1.35],value=1.1,key=key_for(q['id'],'font'),format_func=lambda x:f'{round(x*100)}%')
    opts=['전체 보기']+[m['id'] for m in q['materials']]
    choice=st.radio('자료 선택',opts,horizontal=True,key=key_for(q['id'],'materials'))
    for m in q['materials']:
        if choice in ('전체 보기',m['id']):
            with st.container(border=True): render_material(m,font)

def show_answers(q,s):
    st.subheader(q['number']); st.caption(f"원문 배점 {q['points']}점 · 자동 점수는 표시하지 않습니다.")
    st.markdown(f'<div class="al-passage">{escape(q["prompt"])}</div>',unsafe_allow_html=True)
    condition=''.join(f'<div>{i+1}. {escape(c)}</div>' for i,c in enumerate(q['conditions']))
    st.markdown('<div class="al-condition"><b>작성 조건</b>'+condition+'</div>',unsafe_allow_html=True)
    for a in q['answers']:
        k=key_for(q['id'],'answer',a['id'])
        if k not in ss or ss[k]!=s['draft'][a['id']]: ss[k]=s['draft'][a['id']]
        st.text_area(f"{a['label']} [{a['points']}점]",key=k,height=120 if len(q['answers'])>1 and a==q['answers'][0] else 220,on_change=on_answer,args=(q['id'],a['id'],k),placeholder='자신의 생각을 문장으로 작성하세요.')
        v=s['draft'][a['id']]
        st.caption(f'{len(v)}자 · '+('제출 완료' if current(s) and input_status(v)=='present' else '작성 중' if v.strip() else '작성 전'))
    if s['submitted'] is not None and not current(s): st.warning('답안이 수정되었습니다. 이전 점검 결과는 표시하지 않습니다. 다시 점검해 주세요.')
    st.button('내 답안 다시 점검하기' if s['submitted'] is not None else '내 답안 점검하기',key=key_for(q['id'],'submit'),type='primary',use_container_width=True,on_click=on_submit,args=(q['id'],))
    st.caption('작성 조건을 확인하기 위한 질문을 제공합니다. 답안의 의미나 정답 여부를 자동 확정하지 않습니다.')

def show_feedback(q,s):
    if not current(s): return
    st.subheader('내 답안 점검하기'); st.caption('제출 완료 · 프로그램은 표현을 탐색할 뿐 의미를 채점하지 않습니다. 모든 의미적 판단은 자기 점검 또는 교사 확인이 필요합니다.')
    count=sum(e['id'] in s['statuses'] for e in q['elements'])
    st.progress(count/len(q['elements']),text=f'평가요소 자기 점검 {count}/{len(q["elements"])} · 점수가 아닙니다.')
    for e in q['elements']:
        eid=e['id']; r=s['results'][eid]; val=s['statuses'].get(eid)
        with st.expander(f"{e['title']} · {STATUS_LABEL[val or '']}",expanded=True):
            if r['input_status']!='present':
                st.info(r['feedback'][0]); continue
            for prompt in r['feedback']: st.write(prompt)
            if e['question'] not in r['feedback']: st.caption(e['question'])
            k=key_for(q['id'],'review',eid)
            radio_state('자기 점검 결과',list(LABELS),val,k,on_review,(q['id'],eid,k),LABELS.get)
            h=s['helps'].get(eid,0)
            if h>=1: st.info('사고 도움말 1 · 제시문 탐색\n\n'+e['hint'])
            if h>=2: st.info('사고 도움말 2 · 답안 구성\n\n'+e['frame'])
            if h<2: st.button('제시문 탐색 도움말 보기' if h==0 else '답안 구성 도움말 보기',key=key_for(q['id'],'help',eid),on_click=reveal,args=(q['id'],eid))
    if q.get('comparison_question') and all(input_status(x)=='present' for x in s['draft'].values()):
        k=key_for(q['id'],'compare'); radio_state(q['comparison_question'],list(LABELS),s['comparison'],k,on_comparison,(q['id'],k),LABELS.get)
    if reviewed(s,q):
        st.markdown('**수정 및 재점검**')
        st.write('위 답안 입력란에서 내용을 고친 뒤 다시 점검할 수 있습니다. 수정이 필요하지 않다고 생각하면 그대로 성찰로 이동해도 됩니다.')
        if s['first']!=s['submitted']:
            st.button('수정 답안으로 성찰하기',key=key_for(q['id'],'revised'),type='primary',on_click=on_revision,args=(q['id'],'revised'))
        if 'revise' not in s['statuses'].values() and s['comparison']!='revise':
            st.button('수정 없이 성찰하기',key=key_for(q['id'],'no_change'),on_click=on_revision,args=(q['id'],'no_change'))
        if 'revise' in s['statuses'].values() or 'unsure' in s['statuses'].values() or s['comparison'] in {'revise','unsure'}:
            st.button('추가 확인이 필요한 상태로 성찰하기',key=key_for(q['id'],'needs_review'),on_click=on_revision,args=(q['id'],'needs_review'))
            st.caption('학습 완료는 정답 또는 조건 충족을 뜻하지 않습니다.')

def show_learning():
    ids=list(questions)
    if ss.get('al_q_widget')!=ss.al_qid: ss.al_q_widget=ss.al_qid
    def change(): navigate('문항 학습',ss.al_q_widget)
    qid=st.selectbox('학습 문항',ids,format_func=lambda x:questions[x]['number']+' · '+questions[x]['title'],key='al_q_widget',on_change=change)
    q=questions[qid]; s=state_for(qid)
    st.title(q['title']); show_progress(s,q)
    left,right=st.columns([1,1],gap='large')
    with left: show_materials(q)
    with right: show_answers(q,s); show_feedback(q,s)
    st.divider(); st.button('이 문항 처음부터 다시 시작',key=key_for(qid,'reset'),on_click=ask_reset,args=(qid,))

def show_plain(text):
    st.markdown(f'<div class="al-passage">{escape(text)}</div>',unsafe_allow_html=True)

def show_reflection():
    q=questions[ss.al_qid]; s=state_for(q['id']); st.title('나의 답안은 어떻게 달라졌을까?')
    if not can_reflect(s,q):
        st.info('답안과 자기 점검을 먼저 확인해 주세요.'); st.button('문항 학습으로 돌아가기',on_click=navigate,args=('문항 학습',)); return
    show_progress(s,q)
    for a in q['answers']:
        st.subheader(a['label']); left,right=st.columns(2)
        with left:
            with st.container(border=True): st.caption('최초 제출 답안'); show_plain(s['first'][a['id']] or '(미작성)')
        with right:
            with st.container(border=True): st.caption('현재 제출 답안'); show_plain(s['submitted'][a['id']] or '(미작성)')
    st.caption('답안의 변경 여부를 비교하는 것이며, 의미적 향상 여부를 자동 판단하지 않습니다.')
    if can_show_model(s,q):
        if not s['model_seen']: st.button('모범 답안 펼쳐 보기',key=key_for(q['id'],'model'),on_click=on_model,args=(q['id'],))
        if s['model_seen']:
            with st.expander('모범 답안과 비교하기',expanded=True):
                for a in q['answers']: st.markdown('**'+a['label']+'**'); show_plain(a['model'])
                st.caption('모범 답안과 다른 표현을 사용하더라도 의미가 같으면 인정됩니다.')
    elif q['model_policy']=='never': st.caption('교사가 이 문항의 모범 답안을 공개하지 않도록 설정했습니다.')
    k=key_for(q['id'],'reflection')
    if k not in ss or ss[k]!=s['reflection']: ss[k]=s['reflection']
    st.text_area('처음 답안에서 무엇을 보완했나요? (선택)',key=k,on_change=on_reflect,args=(q['id'],k),height=100)
    st.button('학습 마무리하기',type='primary',key=key_for(q['id'],'finish'),on_click=on_finish,args=(q['id'],))
    st.button('답안으로 돌아가기',key=key_for(q['id'],'return'),on_click=navigate,args=('문항 학습',q['id']))

def show_concepts():
    st.title('개념 복습'); st.caption('자기 점검에서 보완 필요 또는 잘 모르겠음을 선택한 개념을 추천합니다. 자동 진단 결과가 아닙니다.')
    for q in questions.values():
        s=state_for(q['id']); rec=recommended(s,q)
        st.subheader(q['title'])
        for c in sorted(q['concepts'],key=lambda c:(c['id'] not in rec,c['id'])):
            cid=c['id']; z=c['quiz']
            with st.expander(c['title']+(' · 자기 점검 기반 추천' if cid in rec else ''),expanded=cid in rec):
                st.write(c['description']); st.caption(c['example']); st.write(z['prompt'])
                k=key_for(q['id'],'quiz',cid)
                if k not in ss or ss[k]!=s['quiz_choices'].get(cid): ss[k]=s['quiz_choices'].get(cid)
                def choose(qid=q['id'],ci=cid,kk=k):
                    state_for(qid)['quiz_choices'][ci]=ss[kk]; state_for(qid)['quiz_results'].pop(ci,None)
                st.radio('선택',list(range(len(z['choices']))),key=k,index=None,format_func=lambda i,choices=z['choices']:choices[i],on_change=choose)
                def confirm(qid=q['id'],ci=cid,correct=z['correct']):
                    x=state_for(qid)
                    if ci in x['quiz_choices'] and x['quiz_choices'][ci] is not None: x['quiz_results'][ci]=x['quiz_choices'][ci]==correct
                st.button('확인하기',key=key_for(q['id'],'quiz_submit',cid),disabled=s['quiz_choices'].get(cid) is None,on_click=confirm)
                if cid in s['quiz_results']:
                    st.write('정답입니다.' if s['quiz_results'][cid] else '다시 생각해 보세요.'); st.write(z['explanation'])
    st.caption('개념 확인 문제는 정답이 정해진 별도의 선택형 연습입니다.')

def show_records():
    st.title('나의 학습 기록'); st.caption('현재 세션에서만 확인할 수 있는 활동 기록입니다.')
    n,t=set_progress(ss.al_states,list(questions.values())); c1,c2,c3=st.columns(3)
    c1.metric('완료한 문항',n); c2.metric('답안 점검',sum(len(s['history']) for s in ss.al_states.values())); c3.metric('확인한 개념',sum(len(s['quiz_results']) for s in ss.al_states.values()))
    for q in questions.values():
        s=state_for(q['id'])
        with st.container(border=True):
            st.subheader(q['title']); show_progress(s,q)
            st.caption(('학습 완료' if s['finished'] else '학습 중' if s['history'] else '미제출')+f" · 점검 요청 {len(s['history'])}회")
            if s['first'] is not None:
                with st.expander('최초 답안과 최근 제출 답안 보기'):
                    for a in q['answers']:
                        st.markdown('**'+a['label']+'**'); st.caption('최초'); show_plain(s['first'][a['id']] or '(미작성)'); st.caption('최근 제출'); show_plain(s['submitted'][a['id']] or '(미작성)')
                    if not current(s): st.caption('작성 중인 수정 답안은 아직 재제출되지 않았습니다.')
                    if s['reflection']: st.markdown('**성찰**'); show_plain(s['reflection'])
                    if s['model_seen']: st.caption('모범 답안 열람 기록 있음')
            st.button('이 문항 학습하기',key=key_for(q['id'],'record_open'),on_click=navigate,args=('문항 학습',q['id']))
            st.button('이 문항 기록 초기화',key=key_for(q['id'],'record_reset'),on_click=ask_reset,args=(q['id'],))
    st.caption('답안은 데이터베이스나 파일에 저장하지 않습니다. 서버 연결이 종료되면 기록을 복구하지 못할 수 있습니다.')

if ss.al_page=='학습 홈': show_home()
elif ss.al_page=='문항 학습': show_learning()
elif ss.al_page=='성찰': show_reflection()
elif ss.al_page=='개념 복습': show_concepts()
elif ss.al_page=='학습 기록': show_records()
