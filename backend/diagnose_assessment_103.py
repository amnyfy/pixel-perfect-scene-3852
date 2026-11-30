import asyncio
import json
import time

from unittest.mock import patch

import main as engine

from benchmark_assessment_103 import (
    JD,
    QUESTION,
    CASES,
)


original_generate = engine.generate


def show(label, value):

    print(f"\n--- {label} ---")

    print(json.dumps(
        value,
        indent=2,
        ensure_ascii=False,
        default=str,
    ))


async def traced_generate(
    schema, instruction, data
):

    name = schema.__name__

    print(f"\nMODEL CALL: {name}")

    if name in {
        "ReferenceAnswer",
        "IntelligentGrade",
    }:
        show("MODEL INPUT", data)

    started = time.perf_counter()

    result = await original_generate(
        schema, instruction, data
    )

    elapsed = time.perf_counter() - started

    print(
        "Inference time:",
        round(elapsed, 2),
        "seconds"
    )

    if hasattr(result, "model_dump"):
        show(
            "MODEL OUTPUT",
            result.model_dump()
        )

    return result


async def run():

    selected = {
        "Irrelevant",
        "Incorrect",
        "Partial",
        "Correct concise",
        "Strong",
    }

    with patch.object(
        engine,
        "generate",
        side_effect=traced_generate
    ):

        for name, answer, low, high in CASES:

            if name not in selected:
                continue

            print("\n" + "=" * 70)
            print("CASE:", name)
            print("ANSWER:", answer)

            try:

                result = await engine.report(
                    engine.Session(
                        jd=JD,
                        history=[
                            engine.Turn(
                                question=QUESTION,
                                answer=answer,
                            )
                        ],
                        difficulty="Intermediate",
                        interview_type="Technical",
                    )
                )

                show(
                    "FINAL REPORT",
                    result.model_dump()
                )

            except Exception as exc:

                print(
                    "ERROR:",
                    type(exc).__name__,
                    str(exc)
                )


if __name__ == "__main__":
    asyncio.run(run())
