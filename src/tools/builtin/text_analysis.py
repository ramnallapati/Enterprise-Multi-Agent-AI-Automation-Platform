
import re

from src.tools.base import BaseTool
from src.tools.schemas import TextAnalysisInput, ToolCategory


class TextAnalysisTool(BaseTool):
    tool_id = "text_analysis"
    name = "Text Analysis"
    description = (
        "Analyze supplied text and return character count, "
        "word count, sentence count, and most frequent words."
    )
    category = ToolCategory.TEXT_PROCESSING
    input_schema = TextAnalysisInput

    async def execute(self, arguments):
        validated = self.validate_arguments(arguments)
        text = validated["text"]

        words = re.findall(r"\b[\w']+\b", text.lower())
        sentences = [
            sentence
            for sentence in re.split(r"[.!?]+", text)
            if sentence.strip()
        ]

        frequencies = {}

        for word in words:
            frequencies[word] = frequencies.get(word, 0) + 1

        most_frequent = sorted(
            frequencies.items(),
            key=lambda item: (-item[1], item[0]),
        )[:10]

        return {
            "character_count": len(text),
            "word_count": len(words),
            "sentence_count": len(sentences),
            "unique_word_count": len(frequencies),
            "most_frequent_words": [
                {
                    "word": word,
                    "count": count,
                }
                for word, count in most_frequent
            ],
        }
