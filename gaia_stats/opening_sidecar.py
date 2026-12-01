"""Offline optional backfill for releases predating Round 1 evidence.

Called under the data refresh lock. Never modifies the immutable release, its
manifest, the raw archive, or the current release pointer. Interrupted work is
resumable, and the WSGI worker can only read a fully completed atomic sidecar.
"""
from collections import defaultdict
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time

from .identifiers import valid_slug
from .openings import OPENING_REVISION, reconstruct, sidecar_version

BATCH = 128
MAX_EXPORT_BYTES = 4 * 1024 * 1024


def reader(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True, timeout=.5)


def build(root, release, archive, budget=90):
    deadline = time.monotonic() + max(0, budget)
    root, release, archive = map(Path, (root, release, archive))
    manifest = json.loads((release/'manifest.json').read_text())
    if manifest.get('inputs', {}).get('opening_revision') == OPENING_REVISION:
        return {'state': 'native'}
    target = root/'round-one-cache.sqlite3'
    identity = release.name + ':' + manifest['sha256']['base.sqlite'] + ':' + str(OPENING_REVISION)
    if sidecar_version(target, identity):
        return {'state': 'ready'}
    if not (archive/'archive.sqlite3').is_file():
        return {'state': 'unavailable', 'reason': 'No accepted raw archive'}

    stage = root/'.round-one-cache-stage.sqlite3'
    # A single derived staging file, not an archive/release; discard stale work.
    if stage.exists():
        try:
            with closing(reader(stage)) as old:
                previous = old.execute("SELECT value FROM meta WHERE key='identity'").fetchone()
            if previous != (identity,):
                stage.unlink()
        except sqlite3.Error:
            stage.unlink()
    with closing(sqlite3.connect(stage)) as output, closing(reader(archive/'archive.sqlite3')) as index, \
            closing(reader(release/'base.sqlite')) as published:
        output.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        output.execute('''CREATE TABLE IF NOT EXISTS openings (
            game_id TEXT NOT NULL, faction TEXT NOT NULL, profile TEXT NOT NULL,
            PRIMARY KEY(game_id,faction)) WITHOUT ROWID''')
        output.execute("INSERT OR IGNORE INTO meta VALUES ('identity',?),('cursor','')", (identity,))
        cursor = output.execute("SELECT value FROM meta WHERE key='cursor'").fetchone()[0]
        output.commit()
        while time.monotonic() < deadline:
            chunk = index.execute('''SELECT slug,sha256 FROM exports
                WHERE mode='base' AND status='accepted' AND slug>? ORDER BY slug LIMIT ?''',
                                  (cursor, BATCH)).fetchall()
            if not chunk:
                output.execute("INSERT OR REPLACE INTO meta VALUES ('ready',?)", (identity,))
                output.commit()
                records = output.execute('SELECT count(*) FROM openings').fetchone()[0]
                break
            marks = ','.join('?' for _ in chunk)
            expected = defaultdict(dict)
            for slug, faction, score in published.execute(
                    "SELECT game_id,faction,json_extract(payload,'$.score') FROM observations "
                    f"WHERE game_id IN ({marks})", [slug for slug, _ in chunk]):
                expected[slug][faction] = score
            records_to_write = []
            for slug, sha in chunk:
                if time.monotonic() >= deadline:
                    break
                cursor = slug
                if slug not in expected or not valid_slug(slug):
                    continue
                try:
                    with (archive/'base'/'raw'/(slug+'.json')).open('rb') as stream:
                        raw = stream.read(MAX_EXPORT_BYTES + 1)
                    if len(raw) > MAX_EXPORT_BYTES or hashlib.sha256(raw).hexdigest() != sha:
                        continue
                    game = json.loads(raw)
                    players = {p['faction']: p['score'] for p in game['players']}
                    if game.get('slug') != slug or players != expected[slug] or game.get('status') != 'ended':
                        continue
                    profiles = reconstruct(game['data'], tuple(players), False)
                    records_to_write.extend((slug, faction, json.dumps(profile, separators=(',', ':')))
                                            for faction, profile in profiles.items())
                except (OSError, TypeError, ValueError, KeyError, AttributeError, IndexError):
                    # Unverified evidence is simply not exposed.
                    continue
            with output:
                output.executemany('INSERT OR REPLACE INTO openings VALUES (?,?,?)', records_to_write)
                output.execute("UPDATE meta SET value=? WHERE key='cursor'", (cursor,))
        else:
            return {'state': 'building', 'release': release.name}
    os.replace(stage, target)
    return {'state': 'ready', 'release': release.name, 'records': records, 'bytes': target.stat().st_size}
