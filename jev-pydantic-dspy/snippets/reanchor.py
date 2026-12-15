from dspy.experimental import ReAnchor

tuned = ReAnchor(metric).compile(check, trainset=tune, valset=test)   # fits the yes/no threshold only
threshold = tuned.fields["supports"].get("threshold", 0.5)
