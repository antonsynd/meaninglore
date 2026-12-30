from check import *
D="Every 2 retries of the same request must be at least 6 s apart."
for q in("exactly 3","at most 3","at least 1"):
    C="When a request fails, the sender of the request must retry the request within 10 s after the failure, %s in that period."%(q+(' time' if q[-1]=='1' else ' times'))
    print(C,analyse([C,D],dict(client=1,request=1,failure=1,retry=4)))
