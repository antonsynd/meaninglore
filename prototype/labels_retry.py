import check
from labels import *
check.compile_=compile_
C="When a request fails, the sender of the request must retry the request within 10 s after the failure, exactly 3 times in that period."
print(pretty(compile_(C)))
D="Every 2 retries of the same request must be at least %d s apart."
for k in(6,5): print(k,check.analyse([C,D%k],dict(client=1,request=1,failure=1,retry=4)))
