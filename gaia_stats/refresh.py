"""Bounded, locked archive refresh and atomic release publication; no service mutation."""
import argparse
import json
from pathlib import Path
import signal
import time

from .archive import ArchiveClient,collect
from .__main__ import atomic_json
from .releases import publish,release_lock,utc,current


class RefreshDeadline(BaseException):pass


def run(root,seed_base,archive,legacy=None,*,client=None,max_pages=4,max_downloads=24,max_seconds=720,dry_run=False,pagination='cursor',include_history=True):
    if not 1<=max_pages<=100 or not 0<=max_downloads<=500 or not 1<=max_seconds<=900:
        raise ValueError('Refresh limits exceed release policy')
    # Bound each timer cycle even when an older installed unit passes larger limits.
    max_pages, max_downloads = min(max_pages, 4), min(max_downloads, 24)
    root=Path(root)
    with release_lock(root):
        status_path=root/'refresh-status.json'
        previous=json.loads(status_path.read_text()) if status_path.exists() else {}
        status={'state':'running','started_at':utc(),'last_success':previous.get('last_success'),
                'last_successful_release':previous.get('last_successful_release'),
                'last_publication':previous.get('last_publication'),
                'last_publication_release':previous.get('last_publication_release'),
                'error':None,'passes':{},'warnings':[],
                'historical_scan_enabled':include_history}
        if not dry_run:atomic_json(status_path,status)
        old_handler=signal.getsignal(signal.SIGALRM)
        def timeout(*_):raise RefreshDeadline('Data refresh exceeded maximum runtime')
        signal.signal(signal.SIGALRM,timeout);signal.alarm(max_seconds)
        started=time.monotonic()
        try:
            if not dry_run:
                prior_openings_release = current(root)
                if prior_openings_release and max_seconds >= 30:
                    try:
                        from .opening_sidecar import build as derive_openings
                        status['openings_derivation'] = derive_openings(
                            root, prior_openings_release, archive, budget=min(90, max_seconds / 6))
                    except Exception:
                        # This is disposable derivative work; do not turn its
                        # failure into a failed collection or change the pointer.
                        status['openings_derivation'] = {'state': 'unavailable'}
            if not dry_run:
                client=client or ArchiveClient(interval=2.0,attempts=3)
                # Base collection is stopped; retain its archive and published rows.
                # The separate static-CSV transition does not happen in this refresh.
                for mode in ('lost-fleet',):
                    # Always inspect the newest entries, without moving the historical cursor.
                    head=collect(archive,mode,client=client,max_pages=2,max_downloads=min(10,max_downloads),head_only=True,pagination=pagination)
                    status['passes'][mode+'-head']=head
                    if head.get('rate_limit'):
                        status['warnings'].append(mode+' newest scan paused by upstream; coverage incomplete')
                        break  # No further upstream calls in a cycle that observes a refusal.
                    if head['listing_error'] or head['retry']:raise ValueError(mode+' head scan did not complete cleanly')
                    if not include_history:
                        continue  # Preserve the historical cursor and skip its requests.
                    remaining=max_downloads-head['accepted']-head['rejected']-head['retry']
                    result=collect(archive,mode,client=client,max_pages=max_pages,max_downloads=remaining,pagination=pagination)
                    status['passes'][mode]=result
                    if result.get('rate_limit') or result.get('history_deferred_until'):
                        status['warnings'].append(mode+' historical scan paused by upstream; coverage incomplete')
                    elif result['listing_error'] and result.get('listing_error_detail',{}).get('http_status')==400 and not result['retry']:
                        # Discovery failure cannot invalidate independently verified exports.
                        # Retain the checkpoint/error; never interpret HTTP 400 as EOF.
                        status['warnings'].append(mode+' historical discovery failed; history remains incomplete')
                    elif result['listing_error'] or result['retry']:
                        raise ValueError(mode+' collector did not complete cleanly')
            prior_release=current(root)
            manifest=publish(root,seed_base,archive,legacy,dry_run=dry_run)
            status['publication_changed']=not dry_run and (prior_release is None or prior_release.name!=manifest['release'])
            degraded=bool(status['warnings'])
            status.update(state='dry-run' if dry_run else ('degraded' if degraded else 'ok'),finished_at=utc(),elapsed_seconds=round(time.monotonic()-started,3),release=manifest['release'])
            if not dry_run:
                if status['publication_changed']:
                    status.update(last_publication=utc(),last_publication_release=manifest['release'])
                if degraded:
                    status['error']='; '.join(status['warnings'])
                else:
                    status.update(last_success=utc(),last_successful_release=manifest['release'])
                atomic_json(status_path,status)
            return status
        except BaseException as error:
            status.update(state='error',finished_at=utc(),error=str(error),elapsed_seconds=round(time.monotonic()-started,3))
            if not dry_run:atomic_json(status_path,status)
            raise
        finally:
            signal.alarm(0);signal.signal(signal.SIGALRM,old_handler)


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--seed-base',required=True);p.add_argument('--archive',required=True);p.add_argument('--legacy');p.add_argument('--max-pages',type=int,default=4);p.add_argument('--max-downloads',type=int,default=24);p.add_argument('--max-seconds',type=int,default=720);p.add_argument('--dry-run',action='store_true')
    p.add_argument('--include-history',action='store_true',
                   help='also resume the historical listing and export queue (off by default)')
    a=p.parse_args();result=run(a.root,a.seed_base,a.archive,a.legacy,max_pages=a.max_pages,max_downloads=a.max_downloads,max_seconds=a.max_seconds,dry_run=a.dry_run,include_history=a.include_history)
    print(json.dumps(result,indent=2))
    if result['state']=='degraded':raise SystemExit(1)

if __name__=='__main__':main()
