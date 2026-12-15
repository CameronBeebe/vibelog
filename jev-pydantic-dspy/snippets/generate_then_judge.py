import json
from pydantic_ai import Agent
from pydantic_ai.models.typesafe import TypeSafeModel

extractor = Agent("openrouter:deepseek/deepseek-v4.1-flash", output_type=Extraction,
                  instructions="Extract action items and decisions. Do not invent any.", retries=2)
extraction = (await extractor.run(note)).output            # Pydantic-validated shape
judge = Agent(TypeSafeModel("jev-latest"), output_type=ExtractionCheck)
check = (await judge.run(json.dumps({"note": note, "extraction": extraction.model_dump()}))).output
flag = min(check.items_in_note, check.owners_correct, check.nothing_missed, check.decisions_real) < 0.7
