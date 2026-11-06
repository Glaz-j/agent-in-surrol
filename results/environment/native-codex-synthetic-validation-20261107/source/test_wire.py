import copy,unittest
from wire import inspect_tools,sse,response_for,EXTRAS
from audit import inspect_sse
class Tests(unittest.TestCase):
    def request(self):return {'tools':[{'type':'function','name':n} for n in sorted(EXTRAS)]+[{'type':'namespace','name':'mcp__pyrualean','tools':[{'type':'function','name':'python'},{'type':'function','name':'finish'}]}]}
    def test_native_schema(self):self.assertEqual(set(inspect_tools(self.request())['native']),{'python','finish'})
    def test_extra_execute_tool_rejected(self):
        for item in ({'type':'function','name':'shell'},{'type':'web_search'},{'type':'function','name':'read_file'}):
            r=self.request();r['tools'].append(item)
            with self.assertRaises(ValueError):inspect_tools(r)
    def test_wrong_namespace_rejected(self):
        r=self.request();r['tools'][-1]['name']='mcp__other'
        with self.assertRaises(ValueError):inspect_tools(r)
    def test_duplicate_rejected(self):
        r=self.request();r['tools'].append(r['tools'][0])
        with self.assertRaises(ValueError):inspect_tools(r)
    def test_synthetic_valid(self):
        r=self.request();v=response_for(r,1,'success',inspect_tools(r));self.assertEqual(inspect_sse(sse(v))['errors'],[])
    def test_all_bad_metadata(self):
        for case,err in [('wrong_model','response_model_mismatch'),('missing_usage','missing_usage'),('invalid_usage','invalid_usage')]:
            r=self.request();self.assertIn(err,inspect_sse(sse(response_for(r,1,case,inspect_tools(r))))['errors'])
    def test_bad_and_truncated_sse(self):
        self.assertIn('malformed_sse',inspect_sse(b'event: response.completed\ndata: {bad\n\n')['errors'])
        r=self.request();raw=sse(response_for(r,1,'success',inspect_tools(r)))
        self.assertIn('missing_or_duplicate_completed',inspect_sse(raw[:raw.index(b'event: response.completed')])['errors'])
if __name__=='__main__':unittest.main()
