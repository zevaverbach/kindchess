# Purpose
A chess server built from scratch (except the board itself). It supports playing via web browser, 
and later it will be playable via command line/TUI or messaging.

I'm interested in this because a) I like chess and b) I want to learn more about system design and
related topics.

# Requirements

## Production
- Python 3.11 or newer
- `./requirements.txt`

Finished games and games in progress are both kept in one SQLite file; there is no database server.

## Development 
- all of the above, substituting `requirements-dev.txt` for `requirements.txt`.
- For testing the websocket server, use `websocat` or another websocket client (`> brew install websocat`)
  - for testing: `> websocat localhost:8001`

## Environment Variables
- KINDCHESS_ENVIRONMENT ("prod"/"local")
- KINDCHESS_DB (path of the SQLite file, default `kindchess.db`)

# Local Dev Environment
1) activate the virtual environment (`cd kindchess && source env/bin/activate`)
1) first time: `$ python init_db.py`
1) run tests: `$ python -m pytest`
1) `$ flask run`
1) open another tab, activate the venv and `$ python ws_server.py`

# Deployment

It runs on zev-app (Hetzner) at https://chess.averba.ch, checked out at `/opt/kindchess` with its venv in `env/`:
- `kindchess.service`: the web API, `gunicorn -w 2 -b 127.0.0.1:8982 app:application`
- `kindchess-ws.service`: the websocket server, `python ws_server.py`, on 127.0.0.1:8081
- both run as the user `kindchess` and share `/var/lib/kindchess/kindchess.db` (`python init_db.py` makes the tables)
- the Cloudflare tunnel sends `/ws` to the websocket server and everything else to the web API

## Code Updates
- `sudo git -C /opt/kindchess pull --rebase`, then `sudo systemctl restart kindchess kindchess-ws` (this ends games in progress)

### Schema Changes
- if there's a change to `zevchess.GameState.to_db_dict()`'s keys, make sure to re-initialize the DB in order to add those fields. However, once the server is truly in 'production' with more than a few users, it'd be better to a) use DB migrations and b) make sure not to break ongoing games.

- since the ongoing games' states are stored as key/value rows (`LiveGames` in `zevchess/db.py`), there aren't any changes needed for attribute changes on `GameState` which don't appear in `to_db_dict()`'s output. Nevertheless, it will be important not to break ongoing games with such changes.

# Testing
- load testing (TODO as of March 3 2023)
- unit testing (see `tests/`)

# Cost
- nothing beyond the box it shares ($382/year on hosted servers, as of feb 27 2023)

# Roadmap
Once there's a functional, not-too-buggy web API and web client, I'll load test and profile it 
to see what might be optimized. When nearing the "end of the road" of optimizations in Python, 
I'll explore porting to another language.

My initial thought has been to port it to Go, but it looks like for websockets there are some 
better-performing choices:

Node, [Bun](https://twitter.com/jarredsumner/status/1562121275945803776?lang=en) or even 
[socketify](https://raw.githubusercontent.com/cirospaciari/socketify.py/main/misc/ws-bar-graph.png) 
seem like great choices as they're able to send hundreds of thousands of messages per second.

I'm excited about writing it in a language other than Python, though, and I'm wondering if 
the gains in websocket performance will be offset by the slowness of the engine. 

The point here is "the journey", as I want to learn to measure and improve performance, 
including strategies beyond code.

# Possible Directions

Collaborative chess-playing? For example, if you have the functionality described below where 
you can save possible moves for the current position, you could give the option for a game's watchers
to present possible moves, including possibly some annotation/speech about why it might be a good idea.

## UX
- super low-friction to jumping into a game with people you know, or maybe who are part of a trusted group
- friendliness, zero tolerance for jerks

## UI 
- super minimal, fewer widgets than chess.com/lichess
- emphasis on socializing, including voice
- thoughtful chess playing, possibly including an optional "minimum time to move"
- ability to jump ahead and imagine moves by both sides while a) waiting for opponent to move or b) figuring out how to move.
  - store moves in a list and choose from them when ready
    - only for the very next move at first, not multiple
- optional subtle, playful animations

# Resources Used
- [generate FEN from board](http://www.netreal.de/Forsyth-Edwards-Notation/index.php)
- [generate board from FEN](http://www.ee.unb.ca/cgi-bin/tervo/fen.pl)
- [the board](https://github.com/shaack/cm-chessboard)
