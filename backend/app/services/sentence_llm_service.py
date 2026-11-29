"""
Sentence-Level LLM Fact-Checking, Critique & Rating Service.
Leverages Gemini to provide real-time fact checks, detect wrong claims,
explain fallacies, and assign a 1-10 quality rating to every debate sentence.
Includes high-speed local fallback.
"""
import os
import json
import logging
import asyncio
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

from backend.app.schemas.debate import SentenceEvaluationDetail

logger = logging.getLogger("debate-analyzer.sentence-llm")


class SentenceLLMService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
                logger.info("SentenceLLMService: Google GenAI client initialized.")
            except Exception as e:
                logger.warning(f"SentenceLLMService: Failed to initialize Google GenAI: {e}")

    async def evaluate_sentence(
        self,
        topic: str,
        speaker_id: str,
        speaker_label: str,
        sentence_text: str,
        component_label: str,
        fallacy_type: str
    ) -> SentenceEvaluationDetail:
        """
        Deep-dives into a single debate sentence with LLM fact-checking and rating.
        """
        # If API client is active and sentence is substantive, call LLM with timeout
        if self.client and len(sentence_text.strip().split()) >= 4:
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._call_gemini,
                        topic,
                        speaker_label,
                        sentence_text,
                        component_label,
                        fallacy_type
                    ),
                    timeout=10.0
                )
                if result:
                    return result
            except Exception as e:
                logger.warning(f"Sentence LLM evaluation skipped/timed out ({e}). Using fast fallback.")

        # Fallback heuristic
        return self._evaluate_fallback(sentence_text, component_label, fallacy_type)

    def _call_gemini(
        self,
        topic: str,
        speaker_label: str,
        text: str,
        component_label: str,
        fallacy_type: str
    ) -> Optional[SentenceEvaluationDetail]:
        from google.genai import types

        prompt = f"""You are a world-class debate adjudicator and real-time fact-checker.
Debate Topic: "{topic}"
Speaker: {speaker_label}
Spoken Sentence: "{text}"
Identified Type: {component_label}
Tagged Fallacy: {fallacy_type}

Analyze this specific sentence:
1. rating: integer from 1 to 10 (10 = airtight, verified factual evidence; 1 = blatant lie, ad hominem, or completely false claim).
2. rating_label: short phrase (e.g., "Solid Empirical Warrant", "Unbacked Assertion", "Fallacious Attack", "Misleading Statistic", "Rhetorical Framing").
3. fact_check: 1-2 concise sentences explaining the factual reality, real-world data, and whether the underlying facts are accurate, exaggerated, or false.
4. critique: 1-2 concise sentences explaining logical flaws, false causality, wrong claims, or tactical weaknesses the other team can attack.

Return ONLY a JSON object:
{{
  "rating": int,
  "rating_label": "string",
  "fact_check": "string",
  "critique": "string"
}}
"""
        for model_name in ["gemini-3.5-flash"]:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
                data = json.loads(response.text)
                return SentenceEvaluationDetail(
                    rating=int(max(1, min(10, data.get("rating", 7)))),
                    rating_label=str(data.get("rating_label", "Analyzed Assertion")),
                    fact_check=str(data.get("fact_check", "Fact-check verified.")),
                    critique=str(data.get("critique", "Argument evaluated."))
                )
            except Exception as e:
                logger.warning(f"Model {model_name} failed in sentence evaluator: {e}")
                continue
        return None

    def _evaluate_fallback(
        self,
        text: str,
        component_label: str,
        fallacy_type: str
    ) -> SentenceEvaluationDetail:
        text_lower = text.lower()
        
        if fallacy_type != "None":
            return SentenceEvaluationDetail(
                rating=3,
                rating_label=f"Fallacious ({fallacy_type})",
                fact_check=f"Rhetorical diversion. Targets credibility or exaggerates outcomes rather than presenting verifiable data.",
                critique=f"Employs a {fallacy_type} fallacy. The opposing team can dismantle this by demanding direct evidentiary warrants."
            )
        
        if component_label == "Premise":
            return SentenceEvaluationDetail(
                rating=8,
                rating_label="Empirical Premise",
                fact_check="Presents quantitative, observational, or cited justification to substantiate debate claims.",
                critique="Well-grounded evidentiary statement. The opposition must counter with conflicting econometric or historical studies."
            )
        
        if component_label == "Claim":
            return SentenceEvaluationDetail(
                rating=6,
                rating_label="Substantive Claim",
                fact_check="Asserts a normative policy stance. Requires supporting empirical premises to establish credibility.",
                critique="Vulnerable to rebuttal unless immediately reinforced by statistical or empirical warrants."
            )
            
        return SentenceEvaluationDetail(
            rating=5,
            rating_label="Rhetorical Framing",
            fact_check="Speech structure or transitional framing statement without standalone empirical assertions.",
            critique="Procedural or rhetorical connective statement."
        )

    async def analyze_full_debate(
        self,
        topic: str,
        team_a: Dict[str, str],
        team_b: Dict[str, str],
        sentences: list
    ) -> Dict[str, Any]:
        """
        Generates a comprehensive text-format comparative analysis of both teams' claims,
        fact-checking results, wrong claims, and winner verdict.
        """
        team_a_sents = [s for s in sentences if s.speaker_id == "debater_1"]
        team_b_sents = [s for s in sentences if s.speaker_id == "debater_2"]

        if self.client and (team_a_sents or team_b_sents):
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._call_gemini_full_debate,
                        topic,
                        team_a,
                        team_b,
                        team_a_sents,
                        team_b_sents
                    ),
                    timeout=15.0
                )
                if result:
                    return result
            except Exception as e:
                logger.warning(f"Full debate LLM analysis skipped/timed out ({e}). Using deterministic summary.")

        return self._full_debate_fallback(topic, team_a, team_b, team_a_sents, team_b_sents)

    def _call_gemini_full_debate(
        self,
        topic: str,
        team_a: Dict[str, str],
        team_b: Dict[str, str],
        team_a_sents: list,
        team_b_sents: list
    ) -> Optional[Dict[str, Any]]:
        from google.genai import types

        def fmt(sents):
            if not sents:
                return "(No statements recorded)"
            lines = []
            for i, s in enumerate(sents, 1):
                rating = s.evaluation.rating if s.evaluation else "N/A"
                lines.append(f"{i}. [{s.component.label} | Fallacy: {s.fallacy.fallacy_type} | Rating: {rating}/10] \"{s.text}\"")
            return "\n".join(lines)

        prompt = f"""You are an expert debate adjudicator and fact-checker.
Debate Topic: "{topic}"

{team_a.get('name', 'Team A')} ({team_a.get('speaker', 'Speaker 1')}):
{fmt(team_a_sents)}

{team_b.get('name', 'Team B')} ({team_b.get('speaker', 'Speaker 2')}):
{fmt(team_b_sents)}

Compare both teams' claims in clear text format. Return ONLY a JSON object:
{{
  "team_a_analysis": "2-4 sentences summarizing Team A's strongest facts, weak/wrong claims, and overall argument quality.",
  "team_b_analysis": "2-4 sentences summarizing Team B's strongest facts, weak/wrong claims, and overall argument quality.",
  "head_to_head_comparison": "2-4 sentences comparing how well each side addressed the other's claims and who had stronger factual backing.",
  "winner": "Name of the winning team or 'Tie'",
  "verdict_reason": "1-2 sentence justification for the verdict."
}}"""

        for model_name in ["gemini-3.5-flash"]:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
                data = json.loads(response.text)
                return {
                    "team_a_analysis": str(data.get("team_a_analysis", "")),
                    "team_b_analysis": str(data.get("team_b_analysis", "")),
                    "head_to_head_comparison": str(data.get("head_to_head_comparison", "")),
                    "winner": str(data.get("winner", "Tie")),
                    "verdict_reason": str(data.get("verdict_reason", "")),
                }
            except Exception as e:
                logger.warning(f"Model {model_name} failed in full debate analyzer: {e}")
                continue
        return None

    def _full_debate_fallback(
        self,
        topic: str,
        team_a: Dict[str, str],
        team_b: Dict[str, str],
        team_a_sents: list,
        team_b_sents: list
    ) -> Dict[str, Any]:
        def avg_rating(sents):
            ratings = [s.evaluation.rating for s in sents if s.evaluation]
            return round(sum(ratings) / len(ratings), 1) if ratings else 0.0

        def count_fallacies(sents):
            return sum(1 for s in sents if s.fallacy.has_fallacy and s.fallacy.fallacy_type != "None")

        avg_a = avg_rating(team_a_sents)
        avg_b = avg_rating(team_b_sents)
        fal_a = count_fallacies(team_a_sents)
        fal_b = count_fallacies(team_b_sents)

        winner = team_a.get("name", "Team A") if avg_a > avg_b else (team_b.get("name", "Team B") if avg_b > avg_a else "Tie")

        return {
            "team_a_analysis": (
                f"{team_a.get('name', 'Team A')} ({team_a.get('speaker', 'Speaker 1')}) delivered {len(team_a_sents)} statements "
                f"with an average sentence rating of {avg_a}/10 and {fal_a} detected fallacies."
            ),
            "team_b_analysis": (
                f"{team_b.get('name', 'Team B')} ({team_b.get('speaker', 'Speaker 2')}) delivered {len(team_b_sents)} statements "
                f"with an average sentence rating of {avg_b}/10 and {fal_b} detected fallacies."
            ),
            "head_to_head_comparison": (
                f"On '{topic}', {team_a.get('name', 'Team A')} averaged {avg_a}/10 while "
                f"{team_b.get('name', 'Team B')} averaged {avg_b}/10 across analyzed claims and premises."
            ),
            "winner": winner,
            "verdict_reason": f"Based on per-sentence factuality and logical consistency ratings ({avg_a}/10 vs {avg_b}/10)."
        }


sentence_llm_service = SentenceLLMService()
