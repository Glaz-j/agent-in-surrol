"""Fixed one-case contract. Importing this file never starts a service or reads secrets."""
from pathlib import Path
REPO=Path('/mnt/e/so101/project_trials/pyrua-surrol')
ROOT=REPO/'_internal/native_codex_live'
PYTHON='/home/robotics/projects/pyrua-surrol-compatible-env/bin/python'
CODEX='/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1/package/bin/codex'
CATALOG=REPO/'resources/external/PyRUA-Lean-main/src/pyrualean/codex-catalog-gpt-6-astra-fallback.json'
WINDOWS_PYTHON='/mnt/e/anaconda3/python.exe'
WINDOWS_EXE=r'E:\anaconda3\python.exe'
WINDOWS_CONFIG=r'C:\Users\Administrator\Downloads\EasyCLIProxyAPI-v0.3.12\EasyCLIProxyAPI-v0.3.12-Windows-amd64\cpa-core\config.yaml'
BRIDGE=REPO/'scripts/codex_proxy_bridge.py'
PROOF=REPO/'results/environment/codex-worker-cancel-20261107.json'
PROTOCOL=REPO/'docs/native-codex-surrol-preflight-plan-20261107.md'
CONTRACT=dict(task='NeedleReach',seed=0,robot='surrol',arm='cells',runtime='codex',model='gpt-6-astra',reasoning_effort='high',
    budget_s=180,outer_s=210,max_turns=4,max_attempts=1,max_http_attempts=8,max_episode_steps=50,
    guard_timeout_s=180,stream_idle_timeout_ms=300000,mcp_startup_timeout_s=20,mcp_tool_timeout_s=180,
    provider_retries=0,feedback='pure',images='on-demand',primitives='full',guides=False,
    memory_max_bytes=1610612736,memory_swap_max_bytes=0,tasks_max=128,heartbeat_stale_s=3,
    windows_admission_bytes=int(3.5*2**30),wsl_admission_bytes=int(2.5*2**30),
    windows_stop_bytes=int(1.5*2**30),wsl_stop_bytes=2**30,bridge_port=18318,
    request_cap_bytes=4*1024**2,response_cap_bytes=16*1024**2,
    credential_mode='fresh_local_random_token_on_explicit_run_only',credential_env='PYRUA_NATIVE_BRIDGE_CREDENTIAL')
FROZEN_GUARD_SHA='95f850ff1031d8e9a7e9c2ce78a161ef4b4213f66772d964a32ea032cbc8d2ee'
CODEX_SHA='0753dfe1d8b87a52436deb13eb1c549661ef4c84fee2c5aa688385eebeccb761'
CATALOG_SHA='6cc8df067068c77a87752fb2d5bbbb592f773bf0333736ffa3b6e64728a0454b'

def codex_config(guard_port):
    if not isinstance(guard_port,(int,str)):raise TypeError('guard port/template required')
    return f'''model="gpt-6-astra"
model_provider="pyrualean"
model_reasoning_effort="high"
model_auto_compact_token_limit=945000
model_catalog_json="{CATALOG}"
approval_policy="never"
project_doc_max_bytes=0
web_search="disabled"
[features]
memories=false
shell_snapshot=false
shell_tool=false
multi_agent=false
apps=false
plugins=false
hooks=false
browser_use=false
computer_use=false
view_image=false
goals=false
api_key_model_discovery=false
enable_request_compression=false
[model_providers.pyrualean]
name="pyrualean"
base_url="http://127.0.0.1:{guard_port}/v1"
wire_api="responses"
env_key="PYRUA_NATIVE_BRIDGE_CREDENTIAL"
requires_openai_auth=false
supports_websockets=false
request_max_retries=0
stream_max_retries=0
stream_idle_timeout_ms=300000
[mcp_servers.pyrualean]
startup_timeout_sec=20
tool_timeout_sec=180
'''

def clean_environment(out):
    out=Path(out)
    return dict(PATH=str(Path(PYTHON).parent)+':/usr/bin:/bin',HOME=str(out/'home'),USER='robotics',LOGNAME='robotics',LANG='C.UTF-8',
        PYTHONPATH=str(REPO)+':'+str(REPO/'resources/external/PyRUA-Lean-main/src'),PYTHONDONTWRITEBYTECODE='1',
        OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='',
        XDG_CACHE_HOME=str(out/'cache'),NO_PROXY='127.0.0.1,localhost,::1',no_proxy='127.0.0.1,localhost,::1')

def bridge_command(worker_script,token_file,audit_dir):
    return [PYTHON,str(BRIDGE),'--windows-python',WINDOWS_PYTHON,'--windows-script',worker_script,
        '--config',WINDOWS_CONFIG,'--token-file',str(token_file),'--port','18318','--request-timeout','180',
        '--audit-dir',str(audit_dir),'--audit-max-bytes',str(CONTRACT['response_cap_bytes'])]
