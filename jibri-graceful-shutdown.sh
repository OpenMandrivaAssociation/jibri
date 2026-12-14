#!/bin/bash
# Ask Jibri to finish the current session. The internal API port is the
# reference.conf default. A missing process is not a stop failure.
curl -fsS -m 10 -X POST \
	http://127.0.0.1:3333/jibri/api/internal/v1.0/gracefulShutdown \
	|| true
