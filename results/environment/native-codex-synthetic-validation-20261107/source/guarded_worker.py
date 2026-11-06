"""Native worker through a buffering guard and a wholly local fake upstream."""
import json
from pathlib import Path
import worker,wire,buffered_guard

original_response=wire.response_for
upstreams=[]
def guarded_start(root,case):
    upstream_root=root/'fake-upstream';upstream_root.mkdir()
    defect=case.removeprefix('guard_')
    def response(request,number,unused,tools):
        value=original_response(request,number,'success',tools)
        if number==1 and defect!='success':
            value['output'][0]['arguments']=json.dumps({'code':'robo.move_to([0.2, 0.3, 0.4], gripper=1, max_steps=1)'})
            if defect=='wrong_model':value['model']='WRONG_SYNTHETIC_MODEL'
            if defect=='missing_usage':value['usage']=None
            if defect=='invalid_usage':value['usage']['input_tokens']=True
            if defect=='auxiliary_call':value['output'][0].update(name='read_mcp_resource',namespace=None)
        return value
    wire.response_for=response
    upstream,thread=wire.start(upstream_root,'incomplete_sse' if defect=='incomplete_sse' else 'success')
    upstreams.append((upstream,thread))
    wire.save(root/'upstream-endpoint.json',wire.encoded({'port':upstream.server_port,'forwarding':False}))
    return buffered_guard.start(root,upstream.server_port,'FAKE_ONLY_NOT_A_REAL_CREDENTIAL',timeout_s=5)

if __name__=='__main__':
    worker.start=guarded_start
    original_config=worker.config
    worker.config=lambda port:original_config(port).replace('stream_idle_timeout_ms=3000','stream_idle_timeout_ms=8000')
    try:worker.main()
    finally:
        for server,thread in upstreams:server.shutdown();server.server_close();thread.join(2)
