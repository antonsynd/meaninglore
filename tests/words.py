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
HOUSE = '''KINDS
character: person
guard: character
animal
dog: animal
door
key
clue
room: place
story night: lasting event
siren call: lasting event
NAMES
the baker, the thief: character
Ana: guard
the vault, the kitchen: room
the letter: clue
the kettle: animal
EVENTS
character opens door | noun opening
character locks door | noun locking
  starts the door is locked
character unlocks door | noun unlocking
  ends the door is locked
teller (character) tells clue to listener (character) | past told | noun telling
  starts the listener knows the clue
character enters room | noun entry
  ends the character is in any room
  starts the character is in the room
character leaves room | past left | noun departure
  ends the character is in the room
character sees animal or character with key | past saw | participle seen | noun sighting
character gives key to character | past gave | participle given | noun gift
animal poops | noun poop
character hides key in room | past hid | participle hidden | noun hiding
character wakes character | past woke | participle woken | noun waking
  starts the listener is awake
STATES
door is locked
character is awake
character is in room
key is in room
character knows clue | past knew | participle known
character believes that
FIXED
character has key
key fits door | past fitted
key is red
'''.replace('character wakes character | past woke', 'waker (character) wakes sleeper (character) | past woke').replace('the listener is awake', 'the sleeper is awake')
