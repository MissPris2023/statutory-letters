import unittest
from backend_contract import preflight,generation_boundary
class BoundaryTests(unittest.TestCase):
    def test_routes(self):
        for route,status in [('unsupported',422),('clarify',422),('review',409),('candidate',503),('unknown',503)]:
            decision={'route':{'route':route},'approval':'approved','releaseAllowed':True}
            self.assertEqual(preflight(decision)['status'],status)
            self.assertFalse(preflight(decision)['checkoutAllowed'])
            self.assertFalse(generation_boundary(decision)['generationAllowed'])
            self.assertFalse(generation_boundary(decision)['consumeAllowance'])
    def test_invalid(self):
        for value in (None,[],{}, {'route':True}):
            self.assertEqual(preflight(value)['status'],503)
