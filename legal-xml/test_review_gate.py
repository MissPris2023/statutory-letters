import unittest
from datetime import datetime,timezone,timedelta
from review_gate import review_readiness
class ReviewTests(unittest.TestCase):
    def test_matrix(self):
        now=datetime(2026,12,19,tzinfo=timezone.utc)
        e=dict(source="https://www.legislation.gov.uk/ukpga/2014/6/section/42",digest="a"*64,references=["42(2)","42(5)"],checkedAt=now.isoformat())
        r=dict(source=e["source"],digest=e["digest"],references=e["references"],jurisdiction="England",reviewer="synthetic test only",reviewedAt=(now-timedelta(hours=1)).isoformat(),commencementConfirmed=True,amendmentsReviewed=True,transitionalRulesReviewed=True,exceptionsReviewed=True)
        self.assertEqual(review_readiness(e,r,now),"eligible_for_release_integration_review")
        for field in ("commencementConfirmed","amendmentsReviewed","transitionalRulesReviewed","exceptionsReviewed"):
            self.assertEqual(review_readiness(e,r|{field:False},now),"review_required")
        self.assertEqual(review_readiness(e,r|{"digest":"b"*64},now),"review_required")
        self.assertEqual(review_readiness(e,r|{"jurisdiction":"Wales"},now),"review_required")
        self.assertEqual(review_readiness(e,r|{"reviewer":""},now),"review_required")
        self.assertEqual(review_readiness(e,r,now+timedelta(hours=25)),"stale_evidence")
        self.assertEqual(review_readiness(e,r,now-timedelta(hours=1)),"stale_evidence")
        self.assertEqual(review_readiness(e|{"checkedAt":"invalid"},r,now),"invalid_date")
        self.assertEqual(review_readiness(e,None,now),"review_required")
