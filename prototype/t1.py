from lang import *
print('LR(1) states',NST,'conflicts',len(CONF),'rules',len(G))
OK=["The server must answer every request within 200 ms after the request.",
"The server must not answer any request during any maintenance.",
"When a request fails, the sender of the request must retry the request exactly 3 times within 10 s after the failure.",
"Every 2 retries of the same request must be at least 6 s apart.",
"Every deploy must be approved by an admin.",
"There is an admin X such that X must approve every deploy.",
"Every service has exactly 1 owner.","Every service that has a token has exactly 1 owner.","The server must answer every request outside every maintenance within 200 ms after the request.","Every answer must be at least 20 ms after the request of the answer.",
"Every token must be covered by exactly 1 span.",
"No client may retry any request within 6 s after the request.",
"The server must log no request.",
"Every client must retry every request at most 3 times.",
"At least 2 admins must approve a deploy." ,
"Every deploy must be approved by at least 2 admins.","The server must answer every request within 200 ms after the request during a maintenance."]
for s in OK:
    try: print(s,'\n   ',pretty(compile_(s)))
    except Err as e: print(s,'\n    REJECT',e)
print()
for s in ["The sender of the request must retry every request.","At least 2 admins must approve every deploy.","At least 2 admin must approve a deploy.","An admin must approve every deploy.","Every request must not be logged.","Clients should retry failed requests up to three times within 10 seconds.",
"The server must answer every request within 200 ms.","The server must not answer every request.","The server must answer every request within 200 ms after the failure.",
"When a request fails, the sender of the request must retry the request exactly 3 times."]:
    try: print(s,'\n   ',pretty(compile_(s)))
    except Err as e: print(s,'\n    REJECT',e)
