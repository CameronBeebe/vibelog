import dspy
from dspy.experimental import Noul

class ClaimCheck(dspy.Signature):
    """Judge a passage against a claim."""
    claim: str = dspy.InputField()
    passage: str = dspy.InputField()
    supports: Noul = dspy.OutputField(desc="Does the `passage` support the `claim`?")
    undercuts: Noul = dspy.OutputField(desc="Does the `passage` argue against the `claim`?")

dspy.configure(lm=dspy.LM("typesafe:jev-latest"))
check = dspy.Predict(ClaimCheck)
check.set_criteria("supports", SUPPORTS_CRITERIA)
check.set_criteria("undercuts", UNDERCUTS_CRITERIA)
out = check(claim=state["claim"], passage=state["passage"])
p = out.supports.probability
