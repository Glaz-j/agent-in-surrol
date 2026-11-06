"""Append-only half-second host memory publication; never renames a shared file."""
import argparse,ctypes,json,os,subprocess,time
from pathlib import Path
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in
        ('total_phys','avail_phys','total_pagefile','avail_pagefile','total_virtual','avail_virtual','avail_extended')]
def main():
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--cases',nargs='+',required=True);a=p.parse_args()
    base=Path(__file__).resolve().parent;root=base/a.run;root.mkdir()
    linux='/mnt/e/so101/project_trials/pyrua-surrol/_internal/native_codex_fake'
    command=['wsl','-d','Ubuntu-22.04','--','python3','-B',linux+'/buffered_supervisor.py','--out','/tmp/pyrua-native-fake-'+a.run,
        '--host',linux+'/'+a.run+'/windows.jsonl','--unit-suffix',a.run,'--cases']+a.cases
    child=None;start=time.monotonic();seq=0
    with (root/'windows.jsonl').open('x',encoding='utf-8') as f,(root/'supervisor.log').open('xb') as log:
        while child is None or child.poll() is None:
            m=Memory();m.length=ctypes.sizeof(m)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise OSError('memory_status_failed')
            f.write(json.dumps(dict(seq=seq,time_unix=time.time(),avail_phys_bytes=m.avail_phys,avail_pagefile_bytes=m.avail_pagefile))+'\n');f.flush()
            if child is None:child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            if time.monotonic()-start>600:raise TimeoutError('owner_deadline')
            seq+=1;time.sleep(.5)
    result=dict(supervisor_exit_code=child.returncode,samples=seq,wall_s=time.monotonic()-start)
    (root/'owner-result.json').write_text(json.dumps(result),encoding='utf-8');print(json.dumps(result))
if __name__=='__main__':main()
