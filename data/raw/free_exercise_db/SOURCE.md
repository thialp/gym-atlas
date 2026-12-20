# free-exercise-db

exercises.json is free-exercise-db by yuhonas, https://github.com/yuhonas/free-exercise-db, released under the Unlicense, pulled from https://raw.githubusercontent.com/yuhonas/free-exercise-db/30632a74c833842351bf7297010836ad34a04a09/dist/exercises.json at commit 30632a74c833842351bf7297010836ad34a04a09 on 2026-12-19; images not included.

As free-exercise-db's README states, its exercise data is adapted and re-worked from the upstream project wrkout/exercises.json, https://github.com/wrkout/exercises.json. Credit for the original exercise list goes to that project. The images, which free-exercise-db says are not to be assumed public domain, are never downloaded here.

- sha256: b273edc6a0297b12ea599112b22b384f947be3434649bc9202fb7a8f75c60a55
- Rows: 897 exercises.
- Refresh: change FEDB_COMMIT in gym_atlas/fetch.py, set FEDB_SHA256 to "" for one run of `python -m gym_atlas.fetch`, then write the printed sha256 back into FEDB_SHA256 and this file.
