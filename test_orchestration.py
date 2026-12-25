import unittest
from unittest.mock import Mock
from orchestration import strategy, parse_plan, planned


class Planner(unittest.TestCase):
    def test_adaptive(self):
        q = "Compare SQLite and Postgres, then recommend one."
        self.assertEqual(strategy(q,4,"adaptive")[0],"plan")
        self.assertEqual(strategy("Define a transaction.",4,"adaptive")[0],"direct")
        self.assertEqual(strategy(q,1,"plan")[0],"direct")
        self.assertEqual(strategy(q,4,"direct")[0],"direct")

    def test_invalid(self):
        for text in ['["a","A"]','[1, 2]','["a"]','{}','bad','["a","b","c","d","e"]']:
            self.assertEqual(parse_plan(text),[])
        fn = Mock(side_effect=["invalid","draft"])
        self.assertEqual(planned("x",fn,2)[:2],("draft",[]))

    def test_passing_review_stops(self):
        fn = Mock(side_effect=['["a","b"]',"draft","PASS"])
        self.assertEqual(planned("q",fn,4)[0],"draft")
        self.assertEqual(fn.call_count,3)

    def test_repair(self):
        fn = Mock(side_effect=['["a","b"]',"draft",'{"issue":"missing example"}',"improved"])
        self.assertEqual(planned("q",fn,4)[0],"improved")
        self.assertEqual([c.args[1] for c in fn.call_args_list],["planner","writer","critic","revision"])

    def test_never_executes_plans(self):
        fn=Mock(side_effect=['["search web","write file"]',"answer",'{"tool":"delete"}'])
        self.assertEqual(planned("q",fn,4)[0],"answer")
        self.assertEqual(fn.call_count,3)

class Controller(unittest.TestCase):
    def test_model_dispatch(self):
        import json, httpx, tempfile
        from gateway import Session
        from engine import solve
        replies=iter(['["constraints","architecture"]','first','{"issue":"cost"}','corrected'])
        models=[]
        def respond(request):
            model=json.loads(request.content)["model"]
            models.append(model)
            return httpx.Response(200,json=dict(model=model,provider=model.split("/")[0],
                choices=[dict(message=dict(content=next(replies)))],usage=dict(cost=0,total_tokens=5)))
        with tempfile.TemporaryDirectory() as d, httpx.Client(transport=httpx.MockTransport(respond)) as client:
            s=Session(client,"fixture","one/a:free",d,interval=0,reviewer="two/b:free")
            r=solve("Design a database under a budget",session=s)
            self.assertEqual(r["answer"],"corrected")
            self.assertEqual(r["tokens"],20)
            self.assertEqual(models,["one/a:free","one/a:free","two/b:free","one/a:free"])
            self.assertEqual(s.remaining,8)
            self.assertEqual(r["model"],"one/a:free")
            self.assertEqual([e["role"] for e in r["usage"]],["planner","writer","critic","revision"])

    def test_no_paid_reviewer(self):
        from gateway import Session
        with self.assertRaises(ValueError):
            Session(None,"fixture","one/m:free","unused",reviewer="two/paid")

    def test_budget_and_local_priority(self):
        from test_policy import session
        from engine import solve
        for n in range(5):
            s=session("raw",'["a","b"]',"draft","PASS")
            r=solve("Compare X and Y then summarize",session=s,compare=True,max_calls=n)
            self.assertLessEqual(r["calls"],n)
            self.assertEqual(len(r["usage"]),r["calls"])
        s=session("unused")
        self.assertEqual(solve("2+2",mode="plan",session=s)["answer"],"4")
        s.ask.assert_not_called()

    def test_direct_mode(self):
        from test_policy import session
        from engine import solve
        s=session("answer","extra")
        r=solve("Compare cities then rank",session=s,mode="direct")
        self.assertEqual(r["calls"],1)

    def test_general_direct_request(self):
        from test_policy import session
        from engine import solve
        self.assertEqual(solve("What is a CPU?",session=session("a","b","c","d"))["calls"],1)
