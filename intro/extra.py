"""A few more sentences quoted on the page. Usage: python3 extra.py ../prototype"""
from story import *
for s in ["In every scene, every town must have exactly 1 ruler.","No character may mention any secret before the character learns the secret.",
 "Every change must be explained by a scene before the change.","Every secret must be revealed by a character within 3 scenes after the secret.",
 "The Oren must not visit any town.","The server must not answer any request during any maintenance.","During every maintenance, the server must not answer any request.","The server must not answer any request that arrives during any maintenance.","When a request fails, the sender of the request must retry the request exactly 3 times within 10 s after the failure.","When a request fails, the sender of the request must retry the request within 10 s after the failure, exactly 3 times in that period.",
 "Every 2 retries of the same request must be at least 6 s apart.","Every request must be answered by the server.","Every expense must be approved by at least 2 officers."]: print(s,'\n   ',run(s))
