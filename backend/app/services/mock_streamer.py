"""
Automated Mock Debate Simulator & Streamer (Week 4, 7, 8).
Simulates alternating realistic debate turns between Debater 1 and Debater 2.
Streams sentences through the live cascading ML pipeline and triggers turn evaluations.
"""
import asyncio
import time
import logging
from typing import List, Dict

from backend.app.services.debate_coordinator import coordinator

logger = logging.getLogger("debate-analyzer.mock-streamer")

MOCK_DEBATE_SCRIPT = [
    # Turn 1: Debater 1 (Affirmative) Constructive Speech
    {
        "speaker": "debater_1",
        "sentences": [
            "Good evening honorable judges and esteemed members of the opposition.",
            "Implementing an economy-wide carbon tax is the single most effective policy to curtail greenhouse gas emissions.",
            "Statistical studies across British Columbia proved a 15% reduction in industrial fuel consumption following carbon pricing.",
            "Investing revenues into clean energy infrastructure accelerates solar and wind deployment across developing regions."
        ],
        "pause_between_sentences": 1.2
    },
    # Turn 2: Debater 2 (Negative) Rebuttal Speech
    {
        "speaker": "debater_2",
        "sentences": [
            "Thank you everyone, I rise today to strongly oppose this affirmative motion.",
            "My opponent wants to impose punitive taxes on working families, which will completely devastate our regional manufacturing economy.",
            "You cannot trust my opponent's statistics on carbon pricing because he is funded by international green energy lobby groups.",
            "A carbon pricing mechanism inevitably leads to extreme energy poverty and rampant consumer inflation across our nation."
        ],
        "pause_between_sentences": 1.2
    },
    # Turn 3: Debater 1 (Affirmative) Rebuttal
    {
        "speaker": "debater_1",
        "sentences": [
            "The opposition engages in an ad hominem attack rather than confronting the empirical econometric data.",
            "Targeted dividend rebates ensure that the bottom sixty percent of households receive more income back than they pay in taxes.",
            "Without a clear market price on carbon, private industry will continue to emit unpriced externalities at the public's expense."
        ],
        "pause_between_sentences": 1.2
    }
]


async def run_mock_debate_simulation(delay_factor: float = 1.0):
    """
    Executes an end-to-end simulated live debate.
    Broadcasts each sentence through ONNX classification, fallacy detection, and NLI links,
    then automatically triggers turn-end rubric evaluations.
    """
    logger.info("Starting live mock debate simulation...")
    await coordinator.setup_debate(
        topic="Universal Carbon Taxation and Clean Energy Transition",
        team_a_name="Team A (Affirmative)",
        team_a_speaker="Speaker 1",
        team_b_name="Team B (Negative)",
        team_b_speaker="Speaker 2"
    )
    
    total_start = time.time()
    
    for turn_idx, turn_data in enumerate(MOCK_DEBATE_SCRIPT, 1):
        speaker = turn_data["speaker"]
        logger.info(f"\n>>> Starting Mock Turn {turn_idx}: {speaker.upper()} <<<")
        
        for sent_idx, sentence_text in enumerate(turn_data["sentences"], 1):
            t_now = time.time()
            await coordinator.process_sentence(
                speaker_id=speaker,
                text=sentence_text,
                start_time=t_now,
                end_time=t_now + 2.5
            )
            await asyncio.sleep(turn_data["pause_between_sentences"] * delay_factor)
            
        # Conclude turn and trigger rubric scoring
        logger.info(f"Signaling Turn End for {speaker}...")
        summary = await coordinator.end_turn(speaker)
        logger.info(f"Turn {turn_idx} Score: {summary.evaluation.total_score}/20 | Vulnerabilities: {summary.evaluation.key_vulnerabilities}")
        await asyncio.sleep(2.0 * delay_factor)
        
    logger.info(f"\n=== Mock Debate Simulation Completed in {time.time() - total_start:.2f} seconds ===")


if __name__ == "__main__":
    asyncio.run(run_mock_debate_simulation(delay_factor=0.5))
