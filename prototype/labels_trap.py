"""The draft's first example in the new wording: same traps?"""
import check
from labels import *
check.compile_=compile_
sz=dict(server=1,client=1,request=1,maintenance=1,answer=2)
A="The server must answer every request within 200 ms after the request."
B="During every maintenance, the server must not answer any request."
A2="The server must answer every request that arrives outside every maintenance within 200 ms after the request."
A3="The server must answer every request with an answer X such that X happens outside every maintenance within 200 ms after the request."
B2="The server must not answer any request that arrives during any maintenance."
L="Every answer must be at least 20 ms after the request of the answer."
for n,r in dict(AB=[A,B],AB2=[A,B2],A2B=[A2,B],A2BL=[A2,B,L]).items(): print(n,check.analyse(r,sz))
try: print(pretty(compile_(A3)))
except Err as e: print(e)
