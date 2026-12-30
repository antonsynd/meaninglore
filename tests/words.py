"""Word lists for the tests."""
LOGS = '''KINDS
person
client: person
admin: person
owner: person
server
service
token
span
request: event; sender (client)
deploy: event
maintenance: lasting event
NAMES
the server: server
EVENTS
server answers request | noun answer
client retries request | noun retry
admin approves deploy | noun approval
server logs request | noun log
request or deploy fails | noun failure
FIXED
service has owner
service has token
request has token
span covers token
'''
