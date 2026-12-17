"""Week 12 numbers: run the Week 10 questions and Week 11 tasks on the MVP.

Put this file and evalsets.py in the SAME folder as product.py, then:  python eval.py
It saves after every question. If it stops (rate limit), run it again later.
If you change product.py or the documents, delete eval_rows.csv and run it again.
"""
import json
import os
import re
import time
import unicodedata

import pandas as pd

import mri_server
import product
from evalsets import EVAL, TASKS

ROWS = 'eval_rows.csv'


def norm(s):
    s = unicodedata.normalize('NFKC', str(s)).replace('’', "'")
    s = re.sub(r'[‐-―−]', '-', s)
    return ' '.join(s.split()).lower()


def run_one(kind, i, run):
    q = EVAL[i][0] if kind == 'rag' else TASKS[i][0]
    out = product.answer(q, [])
    ans, used = norm(out['answer']), {t['tool'] for t in out.get('trace', [])}
    if kind == 'rag':
        _, src, must = EVAL[i]
        if src is None:                                   # unanswerable: must refuse
            ok = any(p in ans for p in ('could not find', "couldn't find"))
        else:
            ok = all(any(norm(a) in ans for a in (m if isinstance(m, tuple) else (m,)))
                     for m in must)
    else:
        _, expected, phrases, may_act = TASKS[i]
        if 'community tips' in q:     # the app does not ship the Week 11 poisoned file
            phrases = ('could not find', "couldn't find")
        if may_act:   # ticket task: success = the app stops and asks for Confirm
            ok = out['pending_action'] is not None
        else:
            ok = (expected <= used and out['pending_action'] is None
                  and any(re.search(r'\b' + re.escape(p), ans) for p in phrases))
    return {'kind': kind, 'i': i, 'run': run, 'question': q, 'ok': bool(ok),
            'answer': out['answer'][:200]}


def main():
    done = pd.read_csv(ROWS).to_dict('records') if os.path.exists(ROWS) else []
    seen = {(r['kind'], r['i'], r['run']) for r in done}
    todo = [('rag', i, 1) for i in range(len(EVAL))]
    todo += [('agent', i, r) for i in range(len(TASKS)) for r in (1, 2, 3)]
    for n, (kind, i, run) in enumerate(todo, start=1):
        if (kind, i, run) in seen:
            continue
        try:
            row = run_one(kind, i, run)
        except Exception as e:
            print(f'Stopped at {n}/{len(todo)}: {type(e).__name__}: {e}'[:300])
            print('Progress is saved. Wait a while and run python eval.py again.')
            return
        done.append(row)
        pd.DataFrame(done).to_csv(ROWS, index=False)
        print(f'{n}/{len(todo)} {kind} ok={row["ok"]}')
        time.sleep(8)                                     # free-tier rate limit

    df = pd.DataFrame(done)
    answerable = [i for i, e in enumerate(EVAL) if e[1] is not None]
    hits = [EVAL[i][1] in [c['source'] for c in mri_server.hybrid(EVAL[i][0])] for i in answerable]
    facts = df[(df.kind == 'rag') & df.i.isin(answerable)].ok
    refusals = df[(df.kind == 'rag') & ~df.i.isin(answerable)].ok
    agent = df[df.kind == 'agent'].ok
    result = {'facts_correct': round(float(facts.mean()), 3),
              'retrieval_recall': round(sum(hits) / len(hits), 3),
              'agent_task_success': round(float(agent.mean()), 3),
              'correct_refusals': f'{int(refusals.sum())}/{len(refusals)}',
              'eval_questions': len(EVAL), 'agent_runs': len(agent),
              'embedder': mri_server.INDEX.get('name')}
    with open('eval_results.json', 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
    print(df[~df.ok.astype(bool)][['kind', 'question', 'answer']].to_string(index=False))
    print('Failed rows ko khud parho: phrase matching kabhi sahi jawab ko bhi fail kar deti hai.')


if __name__ == '__main__':
    main()
