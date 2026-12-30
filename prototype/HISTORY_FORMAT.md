# A history (python dict)
Keys server, client, admin, service, owner, token, span: lists of {id}.
Keys request, deploy, failure, answer, log, retry, approval: lists of events {id, t (ms)} plus:
 request.sender = client id; failure.of = the request that failed;
 answer / log / retry: of = request id, by = who did it (server or client id); approval: of = deploy id, by = admin id.
maintenance: {id, t = start, end}.
has: list of (holder id, thing id) pairs, for service-owner, service-token, request-token.
covers: list of (span id, token id) pairs.
Times are arbitrary: an answer may even be recorded before its request.
