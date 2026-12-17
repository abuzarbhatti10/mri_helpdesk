"""Project 3 MVP: chat interface over our RAG + MCP agent (Weeks 10 and 11)."""
import csv
import os
import re
import time
from datetime import datetime

import streamlit as st

from product import answer, execute_action

LOG = 'feedback_log.csv'
st.set_page_config(page_title='MRI API Help Desk', layout='centered')
st.title('MRI Screening API Help Desk')
st.caption('Answers come from the project documents. Actions need your OK. '
           'This is not medical advice. Do not type patient names or personal data.')

if 'messages' not in st.session_state:
    st.session_state.messages = []       # [{'role', 'content', 'sources'}]
    st.session_state.pending = None      # an action waiting for confirmation

MASKS = [(r'\b\d{5}-\d{7}-\d\b', '[CNIC]'),
         (r'(?:\+92[- ]?|\b0)3\d{2}[- ]?\d{7}\b', '[PHONE]'),
         (r'\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b', '[EMAIL]')]


def mask(text):
    for pat, tag in MASKS:
        text = re.sub(pat, tag, text)
    return text


def log_event(kind, question='', reply='', extra='', usage=None):
    new = not os.path.exists(LOG)
    with open(LOG, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['time', 'kind', 'question', 'reply', 'extra', 'tok_in', 'tok_out'])
        u = usage or {}
        w.writerow([datetime.now().isoformat(timespec='seconds'), kind, mask(question),
                    mask(reply[:300]), extra, u.get('in', ''), u.get('out', '')])


with st.sidebar:
    st.write('**Try asking about:** upload rules, error codes, endpoints, privacy, '
             'speed, or ask for a support ticket.')
    if st.button('New chat'):
        st.session_state.messages, st.session_state.pending = [], None
        st.rerun()
    if st.query_params.get('admin') == '1' and os.path.exists(LOG):
        with open(LOG, 'rb') as f:
            st.download_button('Download log', f.read(), 'feedback_log.csv')

# ---- conversation so far ----
for i, m in enumerate(st.session_state.messages):
    with st.chat_message(m['role']):
        st.write(m['content'])
        if m.get('sources'):
            st.caption('Sources: ' + '; '.join(m['sources']))
        if m['role'] == 'assistant':
            if m.get('rated'):
                st.caption('Thanks for your feedback.')
            else:
                c1, c2, _ = st.columns([1, 1, 8])
                for col, icon, value in ((c1, '\U0001F44D', 'up'), (c2, '\U0001F44E', 'down')):
                    if col.button(icon, key=f'{value}{i}'):
                        m['rated'] = value
                        log_event('rating', m.get('question', ''), m['content'], value)
                        st.rerun()

# ---- an action waiting for the user's decision ----
if st.session_state.pending:
    act = st.session_state.pending
    st.warning(f"Confirm this action: {act['summary']}")
    c1, c2 = st.columns(2)
    if c1.button('Confirm', type='primary'):
        st.session_state.pending = None
        try:
            result = execute_action(act)
            log_event('action', '', result, act['tool'])
        except Exception as e:
            result = 'Sorry, the action failed. Please try again.'
            log_event('error', '', result, type(e).__name__)
        st.session_state.messages.append({'role': 'assistant', 'content': result})
        st.rerun()
    if c2.button('Cancel'):
        st.session_state.messages.append(
            {'role': 'assistant', 'content': 'Cancelled. Nothing was done.'})
        log_event('action_cancelled', '', '', act['tool'])
        st.session_state.pending = None
        st.rerun()

# ---- new question ----
question = st.chat_input('Ask about uploads, error codes, the model...')
if question:
    st.session_state.pending = None          # a new question drops an unconfirmed action
    st.session_state.messages.append({'role': 'user', 'content': question})
    st.chat_message('user').write(question)
    t0 = time.perf_counter()
    try:
        with st.spinner('Checking the documents...'):
            out = answer(question, st.session_state.messages)
    except Exception as e:                   # never show a stack trace
        out = {'answer': 'Sorry, the assistant is unavailable right now. '
                         'Please try again in a minute.',
               'sources': [], 'pending_action': None}
        log_event('error', question, '', type(e).__name__)
    secs = time.perf_counter() - t0
    st.session_state.messages.append({'role': 'assistant', 'content': out['answer'],
                                      'sources': out.get('sources', []), 'question': question})
    st.session_state.pending = out.get('pending_action')
    log_event('answer', question, out['answer'], f'{secs:.2f}s', out.get('usage'))
    st.rerun()
