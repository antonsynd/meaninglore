# the same thing for software: an account that locks
THINGS
user / users: the admin, the customer
account / accounts: the wallet

FACTS
locked: account is locked

EVENTS
lock / locks / locked / lockout: user locks account
    starts  the account is locked
unlock / unlocks / unlocked / unlocking: user unlocks account
    needs   the account is locked
    ends    the account is locked
open / opens / opened / login: user opens account

RULES
When a user opens an account, the account must not already be locked.

STEPS
1  the customer opens the wallet
2  the admin locks the wallet
3  the customer opens the wallet
4  the admin unlocks the wallet
5  the customer opens the wallet
6  the admin unlocks the wallet
