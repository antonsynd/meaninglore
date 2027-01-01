"""Word lists for the tests."""
import os
CPUS = int(os.environ.get('PROCS') or os.cpu_count())        # how many processes a test may use
def show(bad, why, most=3):     # the shortest few for each reason
    one = {}
    for b in sorted(bad, key=lambda b: len(str(b))): one.setdefault(why(b), []).append(b)
    for b in [b for bs in one.values() for b in bs[:most]]: print('-', *b, sep='\n    ')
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
ZONE
Europe/Berlin
'''
HOUSE = '''KINDS
character: person
guard: character
animal
dog: animal
door
key
clue
treasure
room: place
story night: lasting event
siren call: lasting event
NAMES
the baker, the thief: character
Ana: guard
the vault, the kitchen: room
the letter: clue
the kettle: animal
the coin: treasure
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
character hears opening | noun hearing
  starts the character knows of the opening
character broods | noun brooding
  starts the character knows of every opening
waker (character) wakes sleeper (character) | past woke | participle woken | noun waking
  starts the sleeper is awake
payer (character) pays payee (character) | noun payment
  lowers the purse of the payer by the worth of the payment
  raises the purse of the payee by the worth of the payment
character finds treasure in room | noun find
  raises the purse of the character by 2 euros
character squanders treasure | noun squandering
  sets the purse of the character to 1 euro
character heats room | noun heating
  raises the warmth of the room by 1.5 °C
character airs room | noun airing
  lowers the warmth of the room by 5 °C
STATES
door is locked
character is awake
character is in room
key is in room
character knows clue | past knew | participle known
character knows opening
character knows of opening
character believes that
character knows that
FIXED
character has key
key fits door | past fitted
key is red
AMOUNTS
character or door has height in cm | more taller | less shorter
key has weight in g | verb weighs | more heavier | less lighter
room has temperature in °C | more warmer | less colder | can be negative
door has price in euros
character has purse in euros | more richer | less poorer
payment has worth in euros
room has warmth in °C | more cosier | less chillier | can be negative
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
# an amount that changes
BANK = '''KINDS
client: person
bank: person
NAMES
Ana: client
the bank: bank
EVENTS
client pays bank | noun payment
  lowers the balance of the client by the size of the payment
bank charges client | noun charge
  lowers the balance of the client by 5 euros
bank asks client | noun request
AMOUNTS
client has balance in euros | more richer | less poorer
payment has size in euros
'''
