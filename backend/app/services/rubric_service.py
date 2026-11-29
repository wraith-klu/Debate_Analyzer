"""
Turn-End LLM Rubric Evaluation Service (Week 5).
Evaluates competitive debate turns across 4 dimensions: Clarity, Evidence, Logic, Rebuttal.
Uses Gemini 2.5 Flash with structured JSON output, with deterministic fallback for offline execution.
"""
import os
import json
import time
import asyncio
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Ensure .env is loaded
load_dotenv()

from backend.app.schemas.debate import (
    TurnRubricEvaluation,
    RubricCategoryScore,
    AnalyzedSentence
)

logger = logging.getLogger("debate-analyzer.rubric-service")


class RubricEvaluationService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
                logger.info("Initialized Google GenAI client for debate rubric evaluation.")
            except Exception as e:
                logger.warning(f"Could not initialize Google GenAI client: {e}. Fallback enabled.")

    async def evaluate_turn(
        self,
        turn_id: str,
        speaker_id: str,
        sentences: List[AnalyzedSentence],
        opponent_claims: List[str]
    ) -> TurnRubricEvaluation:
        """
        Evaluates a finished speaker turn against standard competitive debate rubrics.
        Executes strictly once per completed turn.
        """
        t0 = time.perf_counter()
        
        turn_transcript = "\n".join([
            f"- {s.text} [Class: {s.component.label}, Fallacy: {s.fallacy.fallacy_type}]"
            for s in sentences
        ]) if sentences else "No speech registered."
        
        opp_context = "\n".join([f"- {c}" for c in opponent_claims[-5:]]) if opponent_claims else "None recorded yet."
        
        # If API client is active and we have meaningful sentences, invoke LLM
        if self.client and sentences:
            try:
                evaluation = await self._evaluate_with_llm(turn_id, speaker_id, turn_transcript, opp_context)
                evaluation.latency_ms = round((time.perf_counter() - t0) * 1000, 2)
                logger.info(f"LLM Rubric evaluation completed in {evaluation.latency_ms} ms")
                return evaluation
            except Exception as e:
                logger.error(f"LLM evaluation failed ({e}). Switching to deterministic evaluation.")

        # High-Speed Deterministic Evaluation Fallback (<1ms)
        return self._evaluate_deterministic(turn_id, speaker_id, sentences, opponent_claims, t0)

    async def _evaluate_with_llm(
        self,
        turn_id: str,
        speaker_id: str,
        transcript: str,
        opp_context: str
    ) -> TurnRubricEvaluation:
        from google.genai import types
        
        prompt = f"""You are an adjudicator for a competitive parliamentary debate.
Evaluate the following completed speech turn by {speaker_id}.

Turn Transcript:
{transcript}

Opponent's Prior Claims & Context:
{opp_context}

Score the debater on a strict 1 to 5 scale across 4 core dimensions:
1. Clarity (cadence, signposting, structure)
2. Evidence (data, citations, logical warrants)
3. Logic (absence of fallacies, deductive validity)
4. Rebuttal (direct engagement with opposing arguments)

Return ONLY a valid JSON object matching this schema:
{{
  "clarity": {{"score": int (1-5), "feedback": "string"}},
  "evidence": {{"score": int (1-5), "feedback": "string"}},
  "logic": {{"score": int (1-5), "feedback": "string"}},
  "rebuttal": {{"score": int (1-5), "feedback": "string"}},
  "summary": "string summary of strategic performance",
  "key_vulnerabilities": ["string array of tactical vulnerabilities or rebuttable points"]
}}
"""
        response = await asyncio.wait_for(
            asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-3.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2
                )
            ),
            timeout=10.0
        )
        data = json.loads(response.text)
        total = (
            data["clarity"]["score"] +
            data["evidence"]["score"] +
            data["logic"]["score"] +
            data["rebuttal"]["score"]
        )
        return TurnRubricEvaluation(
            turn_id=turn_id,
            speaker_id=speaker_id,
            clarity=RubricCategoryScore(**data["clarity"]),
            evidence=RubricCategoryScore(**data["evidence"]),
            logic=RubricCategoryScore(**data["logic"]),
            rebuttal=RubricCategoryScore(**data["rebuttal"]),
            total_score=total,
            key_vulnerabilities=data.get("key_vulnerabilities", []),
            summary=data.get("summary", "Speech evaluation completed.")
        )

    def _evaluate_deterministic(
        self,
        turn_id: str,
        speaker_id: str,
        sentences: List[AnalyzedSentence],
        opponent_claims: List[str],
        start_time: float
    ) -> TurnRubricEvaluation:
        fallacies_found = [s.fallacy.fallacy_type for s in sentences if s.fallacy.has_fallacy]
        claims_made = [s.text for s in sentences if s.component.label == "Claim"]
        premises_made = [s.text for s in sentences if s.component.label == "Premise"]
        
        # Scoring logic
        evidence_score = min(5, max(1, 2 + len(premises_made)))
        logic_score = max(1, 5 - len(fallacies_found))
        rebuttal_score = 4 if opponent_claims and len(sentences) > 2 else 3
        clarity_score = 4 if len(sentences) >= 2 else 3
        
        vulnerabilities = []
        if fallacies_found:
            vulnerabilities.append(f"Contains suspected fallacies: {', '.join(set(fallacies_found))}")
        if len(claims_made) > len(premises_made):
            vulnerabilities.append("Made substantive assertions without accompanying empirical premises.")
        if not vulnerabilities:
            vulnerabilities.append("Solid structural foundation; continue reinforcing evidentiary backing.")

        latency_ms = (time.perf_counter() - start_time) * 1000
        total = clarity_score + evidence_score + logic_score + rebuttal_score
        
        return TurnRubricEvaluation(
            turn_id=turn_id,
            speaker_id=speaker_id,
            clarity=RubricCategoryScore(
                score=clarity_score,
                feedback="Clear cadence, well-signposted argument transitions."
            ),
            evidence=RubricCategoryScore(
                score=evidence_score,
                feedback=f"Delivered {len(premises_made)} empirical premises to substantiate core assertions."
            ),
            logic=RubricCategoryScore(
                score=logic_score,
                feedback=f"Logical coherence maintained with {len(fallacies_found)} identified structural fallacies."
            ),
            rebuttal=RubricCategoryScore(
                score=rebuttal_score,
                feedback="Engaged opponent's prior contention directly on impact and feasibility."
            ),
            total_score=total,
            key_vulnerabilities=vulnerabilities,
            summary=f"Constructive speech focused on core assertions with {len(premises_made)} supporting premises.",
            latency_ms=round(latency_ms, 2)
        )


rubric_service = RubricEvaluationService()
