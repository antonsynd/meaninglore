"""Word forms: what the prototype accepts, and a test of the proposed 'one lemma plus fixed rules' lexicon."""
import re, lang
from lang import compile_, LEX, PLUR, ACT, NT, EVN
def t(s):
    try: compile_(s); return 'accepted'
    except Exception as e: return 'REFUSED: '+str(e)[:110]
R=" within 200 ms after the request."
for s in ["The server must answer every request.","The server must answers every request.","The server must answered every request.","The server answers every request"+R,
 "The server answered every request.","The server has answered every request.","The server must answer every requests.","The server must answer at least 2 requests.",
 "The server must answer at least 2 request.","The server must answer at most 1 requests.","The server must answer a requests.","No servers may answer any request.",
 "Every service has a token.","Every service have a token.","Every span covers a token.","Every service that has a token has exactly 1 owner.","Every service that have a token has exactly 1 owner.",
 "The server must answer every request that retries.","When a request fails, the server must log the request within 1 s after the failure.","When a request fail, the server must log the request within 1 s after the failure.",
 "When a request failed, the server must log the request within 1 s after the failure.","Every answer must be at most 200 ms after the request of the answer.","The server must log every answer.","The server must log at least 2 answers.",
 "Every request must be answered by the server.","Every request must be answer by the server.","The server must answer every health check.","The server must log every request at most 1 times."]:
    print('%-100s %s'%(s,t(s)))
print('\n--- forms with two analyses in the prototype word list')
an={}
def add(f,c): an.setdefault(f,set()).add(c)
for b,(v3,pp,ev,_,o) in LEX['verbs'].items():
    add(b,'verb, bare'); add(v3,'verb, -s'); 
    if pp: add(pp,'participle')
    add(ev,'noun, singular')
for n in LEX['nouns']: add(n,'noun, singular')
for p in PLUR: add(p,'noun, plural')
for f,c in sorted(an.items()):
    if len(c)>1: print('  ',f,'=',' / '.join(sorted(c)))
print('\n--- could the parser state alone settle noun or verb?')
states={k[0] for k in ACT}; N={'n','npl'}; V={'vt','vi','vt3','vi3','vpp'}
both=[s for s in states if any((s,a) in ACT for a in N) and any((s,a) in ACT for a in V)]
print('   parser states that accept both a noun and a verb next:',len(both),'of',len(states)); used={k[1] for k in ACT}
print('   verb classes no grammar rule uses:',sorted(V-used))
print('\n--- proposed rules against the hand-written forms')
VOW='aeiou'
def s_form(w): return w[:-1]+'ies' if re.search('[^aeiou]y$',w) else w+'es' if re.search('(s|x|z|ch|sh)$',w) else w+'s'
def ed(w): return w+'d' if w.endswith('e') else w[:-1]+'ied' if re.search('[^aeiou]y$',w) else w+w[-1]+'ed' if re.fullmatch('[^aeiou]*[aeiou][^aeiouwxy]',w) else w+'ed'
bad=[];n=0
for b,(v3,pp,ev,_,o) in LEX['verbs'].items():
    for got,want in((s_form(b),v3),(ed(b),pp)):
        if want: n+=1; bad+= [(b,got,want)] if got!=want else []
for p,sg in PLUR.items(): n+=1; bad+= [(sg,s_form(sg),p)] if s_form(sg)!=p else []
print('   forms checked',n,'mismatches',bad)
for w in ('send','commit','process','read','index'): print('   new verb',w,'->',s_form(w),ed(w))
