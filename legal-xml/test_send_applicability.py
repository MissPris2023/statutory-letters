import unittest
from send_applicability import assess
class TestRouting(unittest.TestCase):
    def test_matrix(self):
        base=dict(jurisdiction="England",maintainedPlan=True,specifiedProvision=True,notDelivered=True,provisionKind="education",alternativeArrangements=False)
        cases=[({}, "candidate"),({"jurisdiction":"Wales"},"unsupported"),({"jurisdiction":None},"unsupported"),({"maintainedPlan":False},"clarify"),({"maintainedPlan":None},"clarify"),({"specifiedProvision":False},"clarify"),({"notDelivered":None},"clarify"),({"provisionKind":"health"},"candidate"),({"provisionKind":"unknown"},"clarify"),({"alternativeArrangements":True},"review"),({"alternativeArrangements":None},"review")]
        for changes,route in cases:
            with self.subTest(changes=changes):
                result=assess(base|changes)
                self.assertEqual(result["route"],route)
                self.assertFalse(result["releaseAllowed"])
                self.assertEqual(result["approval"],"pending")
        self.assertIn("42(2)",assess(base)["references"])
        self.assertIn("42(3)",assess(base|{"provisionKind":"health"})["references"])
if __name__=="__main__": unittest.main()
