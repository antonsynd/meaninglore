import sys,json;sys.dont_write_bytecode=True
from story import *
LEX['unique'].add('keeper');LEX['nouns']['keeper']='thing'
bad=0
for w,s in json.load(open('sents.json')):
    r='refuse' if run(s).startswith('REFUSED') else 'accept'; bad+=r!=w; print('OK ' if r==w else 'BAD',r,'|',s)
print('mismatches',bad)
