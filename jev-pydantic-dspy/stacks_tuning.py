"""DSPy ReAnchor: fit the yes/no threshold of the `supports` Noul on the tune split.

ReAnchor changes only how the probability is read (the threshold), not the question, so the
probabilities are the same as the DSPy stack's. Answers are cached by DSPy between candidates.
"""
import dspy
from dspy.experimental import ReAnchor

import rubric
import stacks


def fit_threshold(train_cases: list[dict], val_cases: list[dict]) -> dict:
    predict = stacks._dspy_predict()
    lm = dspy.settings.lm
    lm.cache = True  # ReAnchor requires caching so candidates reuse answers

    def examples(cases):
        return [dspy.Example(claim=rubric.CLAIMS[c["claim"]], passage=c["passage"], supports=bool(c["label"])).with_inputs("claim", "passage")
                for c in cases]

    def metric(gold, pred, trace=None):
        return float(bool(pred.supports.value) == bool(gold.supports))

    opt = ReAnchor(metric, num_threads=8)
    tuned = opt.compile(predict, trainset=examples(train_cases), valset=examples(val_cases))
    thr = tuned.fields.get("supports", {}).get("threshold", 0.5)
    return {"threshold": float(thr), "report": opt.report, "predictor": tuned}
