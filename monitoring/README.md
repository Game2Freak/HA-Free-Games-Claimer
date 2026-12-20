# HA reporting preview — development only

Experimental independent GPL-3.0-only overlay for [Free Game Claimer](https://github.com/spin311/epic-free-games-claim), created by [spin311](https://github.com/spin311) and contributors. [Support the original developer](https://github.com/sponsors/spin311).

This branch is for compatibility checks and local tests, not a released Home Assistant update. The official extension and stable add-on remain unchanged. The overlay uses an independent extension identity and an opt-in reporting preference. It reports only visible store status, timestamps, confirmed count and library history (which includes previously owned games), using local browser native messaging. It does not change store authentication or claiming logic.

Do not install the preview on a production profile. Do not run two claiming extensions simultaneously. The native host and Home Assistant dashboard integration still need end-to-end testing. No live store logins or claims run in CI.

The workflow checks upstream compatibility and prepares a candidate without automatically replacing a working version. Full upstream licence and modified sources must accompany any future distribution.
