"""Word lists for the tests."""
import os
CPUS = int(os.environ.get('PROCS') or os.cpu_count())        # how many processes a test may use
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
AMOUNTS
request or answer has size in MB | more larger, bigger | less smaller
answer has delay in ms | more slower | less faster
deploy has cost in euros | verb costs
service has rating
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
  starts the character knows the opening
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
waker (character) wakes sleeper (character) | past woke | participle woken | noun waking
  starts the sleeper is awake
STATES
door is locked
character is awake
character is in room
key is in room
character knows clue | past knew | participle known
character knows opening
character believes that
FIXED
character has key
key fits door | past fitted
key is red
AMOUNTS
character or door has height in cm | more taller | less shorter
key has weight in g | verb weighs | more heavier | less lighter
room has temperature in °C | more warmer | less colder | can be negative
door has price in euros
'''
# names that look like each other, and events that last
GATES = '''KINDS
character: person
robot: person
door
lamp
NAMES
Ana: character
Bolt: robot
the side gate: door
EVENTS
character unlocks door | noun unlocking
  ends the door is locked
robot locks lamp | noun locking
  starts the lamp is locked
lamp fails | noun failure
STATES
door or lamp is locked
lamp is lit
'''
DOORS = HOUSE.replace('NAMES\n', 'NAMES\nthe oak door, the side door: door\noak door: key\nthe very old iron gate: door\n').replace('door\nkey\n', 'door\nkey\noutage: lasting event\nperson\n', 1).replace('| noun entry', '| noun entry | lasting')
