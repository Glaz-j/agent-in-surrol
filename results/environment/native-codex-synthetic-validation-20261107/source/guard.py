"""Small main process; leaving it stops all independent sessions in its systemd cgroup."""
import json,os,signal,subprocess,sys,time
from pathlib import Path

def latest(path):
    lines=Path(path).read_bytes().splitlines()
    for raw in reversed(lines):
        try: return json.loads(raw)
        except ValueError: pass
    raise ValueError('No complete heartbeat')

def main():
    spec=json.loads(Path(sys.argv[1]).read_text());out=Path(spec['out']);start=time.monotonic()
    with (out/'child.log').open('xb') as log:
        child=subprocess.Popen(spec['command'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        (out/'guard-start.json').write_text(json.dumps({'pid':os.getpid(),'child_pid':child.pid}))
        reason=None
        try:
            while child.poll() is None:
                now=time.time()
                for key in ('host','monitor'):
                    try:
                        row=latest(spec[key]); age=now-row['time_unix']
                        if age>3: reason=key+'_heartbeat_lost'
                        if key=='host' and row['avail_phys_bytes']<1.5*2**30: reason='windows_physical_low'
                        if key=='host' and row['avail_pagefile_bytes']<4*2**30: reason='windows_commit_low'
                    except (OSError,ValueError,KeyError):
                        if time.monotonic()-start>3: reason=key+'_heartbeat_missing'
                if time.monotonic()-start>=spec['timeout_s']: reason='deadline'
                if reason: break
                time.sleep(.1)
        finally:
            if child.poll() is None:
                try: os.killpg(child.pid,signal.SIGTERM)
                except ProcessLookupError: pass
                try: child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    try: os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    child.wait(timeout=2)
            (out/'guard-result.json').write_text(json.dumps(dict(reason=reason,exit_code=child.returncode,
                child_reaped=True,wall_s=time.monotonic()-start)))
    return 1 if reason else child.returncode

if __name__=='__main__': raise SystemExit(main())
