"""Independent service main: heartbeat/memory/deadline failure stops owned descendants."""
import hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path

def latest(path):
    for raw in reversed(Path(path).read_bytes().splitlines()):
        try:return json.loads(raw)
        except ValueError:pass
    raise ValueError('no_complete_heartbeat')

def available_memory():
    return int(next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')).split()[1])*1024

def main():
    spec=json.loads(Path(sys.argv[1]).read_text());out=Path(spec['out']);received=[]
    signal.signal(signal.SIGTERM,lambda n,f:received.append(n));signal.signal(signal.SIGINT,lambda n,f:received.append(n))
    started=time.monotonic();reason=None
    cgroup=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    with (out/'launch-permit.json').open('x') as f:json.dump(dict(guard_pid=os.getpid(),cgroup=cgroup,
        deadline_monotonic=spec['deadline_monotonic'],command=spec['command'],
        spec_sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()),f)
    with (out/'runner.log').open('xb') as log:
        child=subprocess.Popen(spec['command'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        with (out/'service-start.json').open('x') as f:json.dump(dict(pid=os.getpid(),child_pid=child.pid,deadline_monotonic=spec['deadline_monotonic']),f)
        try:
            while child.poll() is None:
                if received:reason='service_signal_'+str(received[-1])
                if time.monotonic()>=spec['deadline_monotonic']:reason='external_deadline'
                if available_memory()<spec['wsl_stop_bytes']:reason='wsl_available_low'
                for key in ('host_heartbeat','monitor_heartbeat'):
                    try:
                        row=latest(spec[key])
                        if time.time()-row['time_unix']>spec['heartbeat_stale_s']:reason=key+'_stale'
                        if key=='host_heartbeat' and row['avail_phys_bytes']<spec['windows_stop_bytes']:reason='windows_physical_low'
                    except (OSError,ValueError,KeyError):reason=key+'_missing'
                if reason:break
                time.sleep(.1)
        finally:
            if child.poll() is None:
                try:os.killpg(child.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    child.wait(timeout=3)
            # The runner/guard socket closes first; allow the live bridge to observe EOF.
            # Independent-session processes are then stopped by systemd KillMode=control-group.
            if reason:time.sleep(.25)
            with (out/'service-finish.json').open('x') as f:json.dump(dict(reason=reason,runner_exit_code=child.returncode,
                runner_reaped=True,wall_s=time.monotonic()-started),f)
    return 2 if reason else child.returncode

if __name__=='__main__':raise SystemExit(main())
