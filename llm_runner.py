"""
LLM runner for OpenAI API inference.
"""

import json
import logging
import os
import re
from typing import Dict, List

from openai import OpenAI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def chunk_text(text: str, max_chars: int = 12000) -> List[str]:
    """
    Chunk text into smaller pieces for processing.

    Args:
        text (str): The text to chunk.
        max_chars (int): Maximum characters per chunk.

    Returns:
        List[str]: List of text chunks.
    """
    if len(text) <= max_chars:
        return [text]

    chunks = []
    words = text.split()
    current_chunk = ""

    for word in words:
        if len(current_chunk) + len(word) + 1 > max_chars:  # +1 for space
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = word
            else:
                # Word itself is too long, add it anyway
                chunks.append(word)
                current_chunk = ""
        else:
            current_chunk += " " + word if current_chunk else word

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


class LLMSummarizer:
    """Handles LLM-based summarization using OpenAI API."""

    def __init__(self, test_mode: bool = False):
        self.test_mode = test_mode
        self.client = None
        self.prompt = self._load_prompt()
        if not test_mode:
            self._initialize_client()

    def _load_prompt(self) -> str:
        """Load the summarization prompt."""
        try:
            with open("summarizer_prompt.txt", "r") as f:
                return f.read().strip()
        except FileNotFoundError:
            logger.warning("Prompt file not found, using default")
            return """Please summarize the following research paper text in JSON format with these exact fields:
{
  "title": "Extracted or inferred title of the paper",
  "abstract_summary": "Brief summary of the abstract or introduction",
  "methods": "Description of methods used",
  "results": "Key results and findings",
  "limitations": "Limitations of the study",
  "key_insights": "Main insights and contributions"
}
Only output valid JSON, no additional text."""

    def _initialize_client(self):
        """Initialize OpenAI client."""
        load_dotenv()
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        self.client = OpenAI(api_key=api_key)
        logger.info("OpenAI client initialized")

    def summarize_paper(self, paper_text: str, max_retries: int = 3) -> Dict:
        """
        Summarize the paper text using OpenAI API.

        Args:
            paper_text (str): The extracted text from the PDF.
            max_retries (int): Number of retries if JSON parsing fails.

        Returns:
            Dict: Parsed JSON summary.
        """
        if self.test_mode:
            logger.info("Test mode: Returning mock summary")
            return {
                "title": "Test Paper Title",
                "abstract_summary": "This is a test summary of the paper abstract.",
                "methods": "Test methods used in the paper.",
                "results": "Test results from the study.",
                "limitations": "Test limitations of the research.",
                "key_insights": "Test key insights gained."
            }

        # Chunk the text if too long (OpenAI has token limits)
        chunks = chunk_text(paper_text, max_chars=12000)  # Conservative limit for GPT-3.5
        if len(chunks) > 1:
            logger.info(f"Text chunked into {len(chunks)} parts")
            chunk_summaries = []
            for i, chunk in enumerate(chunks):
                logger.info(f"Summarizing chunk {i+1}/{len(chunks)}")
                summary = self._summarize_chunk(chunk, max_retries)
                chunk_summaries.append(summary)
            # Merge summaries
            return self._merge_summaries(chunk_summaries)
        else:
            return self._summarize_chunk(paper_text, max_retries)

    def _summarize_chunk(self, text: str, max_retries: int) -> Dict:
        """Summarize a single chunk using OpenAI API."""
        full_prompt = f"{self.prompt}\n\n{text}"

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that summarizes research papers in JSON format."},
                        {"role": "user", "content": full_prompt}
                    ],
                    max_tokens=1000,
                    temperature=0.1  # Low temperature for consistent output
                )

                content = response.choices[0].message.content.strip()

                # Extract JSON from response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    summary = json.loads(json_str)
                    # Validate required fields
                    required_fields = ["title", "abstract_summary", "methods", "results", "limitations", "key_insights"]
                    if all(field in summary for field in required_fields):
                        return summary
                    else:
                        logger.warning(f"Missing fields in summary: {summary}")
                else:
                    logger.warning("No JSON found in response")
                    logger.debug(f"Full response: {content[:1000]}")  # Debug: show first 1000 chars

            except json.JSONDecodeError as e:
                logger.warning(f"JSON decode error on attempt {attempt + 1}: {e}")
            except Exception as e:
                logger.error(f"Error during summarization on attempt {attempt + 1}: {e}")

        # Return empty summary if all retries fail
        logger.error("Failed to get valid summary after retries")
        return {
            "title": "",
            "abstract_summary": "",
            "methods": "",
            "results": "",
            "limitations": "",
            "key_insights": ""
        }

    def _merge_summaries(self, summaries: List[Dict]) -> Dict:
        """Merge multiple chunk summaries into one."""
        if not summaries:
            return {
                "title": "",
                "abstract_summary": "",
                "methods": "",
                "results": "",
                "limitations": "",
                "key_insights": ""
            }

        # Simple merge: take first non-empty for each field
        merged = {}
        for field in ["title", "abstract_summary", "methods", "results", "limitations", "key_insights"]:
            for summary in summaries:
                if summary.get(field, "").strip():
                    merged[field] = summary[field]
                    break
            else:
                merged[field] = ""

        # For title, take the first one
        merged["title"] = summaries[0].get("title", "")

        return merged