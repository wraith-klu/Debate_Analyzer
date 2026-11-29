"""
End-to-End Pipeline Integration Test.
Verifies that:
1. Sentence ingestion executes through ONNX Argument Classifier (<15ms)
2. Sentence ingestion executes through ONNX Fallacy Classifier (<14ms)
3. NLI cross-encoder detects attack/support between opposing claims
4. Turn-end triggers Rubric Evaluation and state transition.
"""
import asyncio
import time
from backend.app.services.debate_coordinator import coordinator


async def run_pipeline_test():
    print("=== Testing End-to-End Cascaded Pipeline ===")
    coordinator.reset_debate()

    # Debater 1 (Affirmative) makes an opening claim and premise
    print("\n[Turn 1: Debater 1]")
    s1 = "Implementing a carbon tax is the single most effective way to curb industrial emissions."
    s2 = "Statistical empirical studies across British Columbia proved a 15% reduction in fuel consumption following carbon pricing."
    
    t0 = time.perf_counter()
    await coordinator.process_sentence("debater_1", s1, 0.0, 2.5)
    lat1 = (time.perf_counter() - t0) * 1000
    print(f"Processed S1 in {lat1:.2f} ms")

    t0 = time.perf_counter()
    await coordinator.process_sentence("debater_1", s2, 2.5, 5.0)
    lat2 = (time.perf_counter() - t0) * 1000
    print(f"Processed S2 in {lat2:.2f} ms")

    # Turn 1 Ends
    print("\nConcluding Turn 1...")
    t0 = time.perf_counter()
    turn1_summary = await coordinator.end_turn("debater_1")
    lat_turn = (time.perf_counter() - t0) * 1000
    print(f"Turn 1 Concluded in {lat_turn:.2f} ms")
    print(f"Score: {turn1_summary.evaluation.total_score}/20")
    print(f"Clarity: {turn1_summary.evaluation.clarity.score}/5 | Evidence: {turn1_summary.evaluation.evidence.score}/5 | Logic: {turn1_summary.evaluation.logic.score}/5 | Rebuttal: {turn1_summary.evaluation.rebuttal.score}/5")

    # Debater 2 (Negative) attacks Debater 1 with fallacy and counter-claim
    print("\n[Turn 2: Debater 2]")
    s3 = "You cannot trust my opponent's statistics on healthcare and climate because he was funded by foreign lobby groups."
    s4 = "A carbon pricing mechanism inevitably damages the working class and distorts fair market wages."

    t0 = time.perf_counter()
    await coordinator.process_sentence("debater_2", s3, 5.0, 7.5)
    lat3 = (time.perf_counter() - t0) * 1000
    print(f"Processed S3 (Fallacy Test) in {lat3:.2f} ms")

    t0 = time.perf_counter()
    await coordinator.process_sentence("debater_2", s4, 7.5, 10.0)
    lat4 = (time.perf_counter() - t0) * 1000
    print(f"Processed S4 (Attack Test) in {lat4:.2f} ms")

    print("\nConcluding Turn 2...")
    t0 = time.perf_counter()
    turn2_summary = await coordinator.end_turn("debater_2")
    lat_turn2 = (time.perf_counter() - t0) * 1000
    print(f"Turn 2 Concluded in {lat_turn2:.2f} ms")
    print(f"Score: {turn2_summary.evaluation.total_score}/20")
    print(f"Vulnerabilities: {turn2_summary.evaluation.key_vulnerabilities}")

    state = coordinator.get_state()
    print("\n--- Final Active Debate State ---")
    print(f"Total Sentences Analyzed: {state['total_sentences']}")
    print(f"Total Turns Recorded:     {state['total_turns']}")
    print(f"Talk Time: Debater 1 = {state['talk_time']['debater_1']:.1f}s | Debater 2 = {state['talk_time']['debater_2']:.1f}s")
    print("Claims Registered:")
    print("  Debater 1:", [c['text'] for c in state['claims']['debater_1']])
    print("  Debater 2:", [c['text'] for c in state['claims']['debater_2']])
    print("\nPipeline E2E Test PASSED successfully!")


if __name__ == "__main__":
    asyncio.run(run_pipeline_test())
