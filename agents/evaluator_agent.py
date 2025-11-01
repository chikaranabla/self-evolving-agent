"""Evaluator Agent for assessing translation quality and suggesting MCP creation."""

import re
from typing import Optional, Dict, List, Any
from collections import Counter

from agents.gemini_provider import GeminiProvider
from utils.logger import setup_logger
from config import Config

logger = setup_logger(__name__)


class EvaluatorAgent:
    """Agent that evaluates translation quality and suggests MCP server creation."""
    
    def __init__(self, gemini_provider: GeminiProvider):
        """Initialize evaluator agent.
        
        Args:
            gemini_provider: Gemini API provider for AI-based evaluation
        """
        self.gemini = gemini_provider
        self.evaluation_history: List[Dict[str, Any]] = []
        self.error_patterns: Counter = Counter()
        
        logger.info("Initialized Evaluator Agent")
    
    async def evaluate(
        self,
        original: str,
        translation: str,
        method: str = "rule"
    ) -> float:
        """Evaluate translation quality.
        
        Args:
            original: Original Japanese text
            translation: Translated English text
            method: Evaluation method ("rule" or "gemini")
        
        Returns:
            Score between 0 and 1
        """
        if method == "rule":
            score = self._rule_based_evaluation(original, translation)
        else:
            score = await self._gemini_evaluation(original, translation)
        
        # Store in history
        self.evaluation_history.append({
            'original': original,
            'translation': translation,
            'score': score,
            'method': method
        })
        
        # Track error patterns
        self._track_error_patterns(original, translation, score)
        
        return score
    
    def _rule_based_evaluation(self, original: str, translation: str) -> float:
        """Rule-based evaluation of translation quality.
        
        Args:
            original: Original Japanese text
            translation: Translated English text
        
        Returns:
            Score between 0 and 1
        """
        score = 1.0
        details = {}
        
        # 1. Check if translation is not empty
        if not translation or len(translation.strip()) < 3:
            logger.debug("Translation is too short or empty")
            return 0.0
        
        # 2. Check English character ratio (should be mostly English)
        english_ratio = self._calculate_english_ratio(translation)
        details['english_ratio'] = english_ratio
        
        if english_ratio < 0.7:
            score -= 0.3
            logger.debug(f"Low English ratio: {english_ratio:.2f}")
        
        # 3. Check length appropriateness
        length_ratio = len(translation) / max(len(original), 1)
        details['length_ratio'] = length_ratio
        
        # Typical ja->en is 1.5-2.5x longer
        if length_ratio < 0.5 or length_ratio > 4.0:
            score -= 0.2
            logger.debug(f"Unusual length ratio: {length_ratio:.2f}")
        
        # 4. Check for proper punctuation
        has_punctuation = bool(re.search(r'[.!?]$', translation.strip()))
        details['has_punctuation'] = has_punctuation
        
        if not has_punctuation:
            score -= 0.1
            logger.debug("Missing ending punctuation")
        
        # 5. Check for katakana preservation (proper nouns)
        katakana_in_original = re.findall(r'[ァ-ヶー]+', original)
        if katakana_in_original:
            # These should be transliterated or translated
            details['katakana_terms'] = len(katakana_in_original)
            # Don't penalize, just track
        
        # 6. Check for Japanese characters remaining (shouldn't be there)
        japanese_in_translation = bool(re.search(r'[ぁ-んァ-ヶ一-龯]', translation))
        details['japanese_remaining'] = japanese_in_translation
        
        if japanese_in_translation:
            score -= 0.2
            logger.debug("Japanese characters found in translation")
        
        # 7. Check for error markers
        if '[' in translation or 'Error' in translation:
            score -= 0.5
            logger.debug("Error markers found in translation")
        
        # Ensure score is in [0, 1]
        score = max(0.0, min(1.0, score))
        
        logger.debug(f"Rule-based score: {score:.3f}, details: {details}")
        return score
    
    async def _gemini_evaluation(self, original: str, translation: str) -> float:
        """Gemini-based evaluation of translation quality.
        
        Args:
            original: Original Japanese text
            translation: Translated English text
        
        Returns:
            Score between 0 and 1
        """
        prompt = f"""以下の日本語から英語への翻訳を評価してください。

【原文（日本語）】
{original}

【翻訳（英語）】
{translation}

【評価基準】
1. 文法の正確性 (Grammar)
2. 自然さ・流暢さ (Fluency)
3. 意味の正確性 (Accuracy)

【出力形式】
スコア: 0.XX
理由: (1文で簡潔に)

スコアは0.00から1.00の間で、小数点2桁で出力してください。"""

        try:
            response = await self.gemini.generate(
                prompt,
                temperature=0.3,  # Lower temperature for consistent evaluation
                max_output_tokens=200
            )
            
            # Extract score from response
            score_match = re.search(r'スコア[：:]\s*([0-1]\.\d+)', response)
            if score_match:
                score = float(score_match.group(1))
                logger.debug(f"Gemini score: {score:.3f}")
                return max(0.0, min(1.0, score))
            
            # Fallback: try to find any decimal between 0 and 1
            decimal_match = re.search(r'([0-1]\.\d+)', response)
            if decimal_match:
                score = float(decimal_match.group(1))
                return max(0.0, min(1.0, score))
            
            logger.warning(f"Could not extract score from Gemini response: {response}")
            # Fallback to rule-based
            return self._rule_based_evaluation(original, translation)
            
        except Exception as e:
            logger.error(f"Gemini evaluation error: {e}")
            # Fallback to rule-based
            return self._rule_based_evaluation(original, translation)
    
    def _calculate_english_ratio(self, text: str) -> float:
        """Calculate ratio of English characters in text.
        
        Args:
            text: Text to analyze
        
        Returns:
            Ratio of English characters (0 to 1)
        """
        if not text:
            return 0.0
        
        english_chars = sum(1 for c in text if c.isascii() and c.isalpha())
        total_chars = sum(1 for c in text if c.isalpha())
        
        if total_chars == 0:
            return 0.0
        
        return english_chars / total_chars
    
    def _track_error_patterns(self, original: str, translation: str, score: float):
        """Track error patterns for MCP suggestion.
        
        Args:
            original: Original text
            translation: Translated text
            score: Evaluation score
        """
        # Track patterns only for low scores
        if score < 0.6:
            # Check for specific issues
            if re.search(r'[ァ-ヶー]{3,}', original):
                self.error_patterns['proper_noun_issues'] += 1
            
            if len(translation) < len(original) * 0.5:
                self.error_patterns['too_short'] += 1
            
            if re.search(r'[ぁ-んァ-ヶ一-龯]', translation):
                self.error_patterns['untranslated_japanese'] += 1
    
    def suggest_mcp_creation(self) -> Optional[Dict[str, Any]]:
        """Suggest MCP server creation based on evaluation history.
        
        Returns:
            MCP suggestion dict or None if no suggestion
        """
        # Need at least 3 evaluations to suggest
        if len(self.evaluation_history) < 3:
            return None
        
        # Check recent performance
        recent_scores = [e['score'] for e in self.evaluation_history[-5:]]
        avg_recent_score = sum(recent_scores) / len(recent_scores)
        
        # Don't suggest if performance is good
        if avg_recent_score > 0.75:
            return None
        
        # Check error patterns
        if self.error_patterns['proper_noun_issues'] >= 2:
            return {
                'name': 'dictionary_lookup',
                'description': '固有名詞・専門用語の辞書検索機能',
                'tools': [
                    {
                        'name': 'lookup_word',
                        'description': '英単語の意味を検索',
                        'parameters': {'word': 'str'},
                        'returns': 'str'
                    },
                    {
                        'name': 'get_synonyms',
                        'description': '類義語を取得',
                        'parameters': {'word': 'str'},
                        'returns': 'str'
                    }
                ]
            }
        
        if self.error_patterns['untranslated_japanese'] >= 2:
            return {
                'name': 'translation_memory',
                'description': '過去の翻訳例を検索して一貫性を保つ',
                'tools': [
                    {
                        'name': 'search_translation',
                        'description': '過去の翻訳例を検索',
                        'parameters': {'term': 'str', 'limit': 'int'},
                        'returns': 'list[dict]'
                    }
                ]
            }
        
        # Check for stagnation
        if len(self.evaluation_history) >= 6:
            last_6_scores = [e['score'] for e in self.evaluation_history[-6:]]
            score_variance = max(last_6_scores) - min(last_6_scores)
            
            if score_variance < 0.05 and avg_recent_score < 0.7:
                # Scores are stagnant and low, suggest general improvement
                return {
                    'name': 'grammar_checker',
                    'description': '英語文法チェック機能',
                    'tools': [
                        {
                            'name': 'check_grammar',
                            'description': '文法エラーをチェック',
                            'parameters': {'text': 'str'},
                            'returns': 'str'
                        }
                    ]
                }
        
        return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get evaluation statistics.
        
        Returns:
            Statistics dict
        """
        if not self.evaluation_history:
            return {
                'count': 0,
                'avg_score': 0.0,
                'best_score': 0.0,
                'worst_score': 0.0
            }
        
        scores = [e['score'] for e in self.evaluation_history]
        
        return {
            'count': len(scores),
            'avg_score': sum(scores) / len(scores),
            'best_score': max(scores),
            'worst_score': min(scores),
            'recent_avg': sum(scores[-5:]) / min(len(scores), 5),
            'error_patterns': dict(self.error_patterns)
        }
    
    def reset_history(self):
        """Reset evaluation history."""
        self.evaluation_history = []
        self.error_patterns = Counter()
        logger.info("Reset evaluation history")

