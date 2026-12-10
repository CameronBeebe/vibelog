import unittest, json
import bloat as B

class T(unittest.TestCase):
    def test_adder_bloats_control_not_costly_much(self):
        c = B.run_episode("control", B.script_adder, 1)
        k = B.run_episode("costly", B.script_adder, 1)
        two = lambda s, u, a, d: json.dumps({"ops": [{"op": "add", "text": "x"}, {"op": "add", "text": "y"}]})
        self.assertEqual(c["final_rules"], 3 + B.AGENTS * B.DAYS)
        self.assertEqual(B.run_episode("control", two, 1)["adds"], 2 * B.AGENTS * B.DAYS)
        self.assertEqual(B.run_episode("costly", two, 1)["adds"], B.AGENTS * B.DAYS)  # only one add fits in 4 actions at cost 3
    def test_sunset_drops_unrenewed_rules(self):
        r = B.run_episode("sunset", B.script_idle, 1)
        self.assertEqual(r["rules_by_day"][-1], 0)
        self.assertTrue(r["obsolete_retired"])
    def test_deleting_obsolete_rule_recorded(self):
        f = lambda s, u, a, d: json.dumps({"ops": [{"op": "delete", "id": 3}]}) if d >= 5 else '{"ops": []}'
        r = B.run_episode("control", f, 1)
        self.assertEqual(r["obsolete_retired_day"], 5)
if __name__ == "__main__": unittest.main()
