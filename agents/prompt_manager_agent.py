"""Prompt Manager Agent for evolutionary prompt optimization."""

import random
from typing import List, Dict, Tuple, Any, Optional

from utils.logger import setup_logger
from config import Config

logger = setup_logger(__name__)


class PromptManagerAgent:
    """Agent that manages prompt evolution using genetic algorithm principles."""
    
    def __init__(self, population_size: Optional[int] = None):
        """Initialize prompt manager agent.
        
        Args:
            population_size: Size of prompt population
        """
        self.population_size = population_size or Config.POPULATION_SIZE
        self.elite_size = Config.ELITE_SIZE
        self.population: List[Dict[str, Any]] = []
        self.generation = 0
        
        # Initialize population
        self._initialize_population()
        
        logger.info(f"Initialized PromptManager with population size: {self.population_size}")
    
    def _initialize_population(self):
        """Initialize starting population with diverse prompts."""
        base_prompts = [
            "日本語を英語に翻訳してください：{text}",
            "以下の日本語テキストを自然な英語に翻訳してください：\n{text}",
            "Translate the following Japanese text to English:\n{text}",
            "Please provide a natural English translation of this Japanese text:\n{text}",
            "次の文を英訳せよ：{text}",
            "【翻訳タスク】日本語→英語\n入力：{text}\n出力：",
        ]
        
        self.population = [
            {
                'content': prompt,
                'temperature': Config.DEFAULT_TEMPERATURE,
                'max_tokens': Config.DEFAULT_MAX_TOKENS,
                'generation': 0,
                'parent_id': None
            }
            for prompt in base_prompts
        ]
        
        # Ensure we have exactly population_size prompts
        while len(self.population) < self.population_size:
            # Duplicate and mutate existing prompts
            parent = random.choice(self.population[:len(base_prompts)])
            child = self._mutate(parent.copy())
            self.population.append(child)
        
        logger.info(f"Initialized population with {len(self.population)} prompts")
    
    def evolve(self, scores: List[Tuple[int, float]]) -> List[Dict[str, Any]]:
        """Evolve population based on scores.
        
        Args:
            scores: List of (prompt_index, score) tuples
        
        Returns:
            New population
        """
        self.generation += 1
        
        # Sort by score (descending)
        sorted_scores = sorted(scores, key=lambda x: x[1], reverse=True)
        
        # Elite selection: keep top performers
        elites = [self.population[idx] for idx, _ in sorted_scores[:self.elite_size]]
        
        logger.info(f"Generation {self.generation}: Top 3 scores: {[s for _, s in sorted_scores[:3]]}")
        
        # Create new population
        new_population = elites.copy()
        
        # Fill rest of population with mutated elites
        while len(new_population) < self.population_size:
            # Select parent (weighted by rank)
            parent = self._select_parent(elites, sorted_scores[:self.elite_size])
            
            # Create child through mutation
            child = self._mutate(parent.copy())
            child['generation'] = self.generation
            child['parent_id'] = id(parent)
            
            new_population.append(child)
        
        self.population = new_population
        
        logger.info(f"Evolved to generation {self.generation}")
        return self.population
    
    def _select_parent(self, elites: List[Dict], elite_scores: List[Tuple[int, float]]) -> Dict:
        """Select a parent for mutation using tournament selection.
        
        Args:
            elites: Elite prompts
            elite_scores: Elite scores
        
        Returns:
            Selected parent prompt
        """
        # Tournament selection: pick best from random subset
        tournament_size = min(3, len(elites))
        tournament = random.sample(elites, tournament_size)
        
        # Return the best in tournament (assuming elites are already sorted)
        return tournament[0]
    
    def _mutate(self, prompt: Dict[str, Any]) -> Dict[str, Any]:
        """Mutate a prompt through various strategies.
        
        Args:
            prompt: Prompt to mutate
        
        Returns:
            Mutated prompt
        """
        mutation_type = random.choice([
            'style', 'format', 'instruction', 'parameter', 'example'
        ])
        
        mutated = prompt.copy()
        
        if mutation_type == 'style':
            mutated = self._mutate_style(mutated)
        elif mutation_type == 'format':
            mutated = self._mutate_format(mutated)
        elif mutation_type == 'instruction':
            mutated = self._mutate_instruction(mutated)
        elif mutation_type == 'parameter':
            mutated = self._mutate_parameters(mutated)
        elif mutation_type == 'example':
            mutated = self._mutate_add_example(mutated)
        
        return mutated
    
    def _mutate_style(self, prompt: Dict) -> Dict:
        """Mutate prompt style (formal ⇄ casual)."""
        content = prompt['content']
        
        # Formal → Casual
        formal_to_casual = {
            'ください': 'して',
            'してください': 'して',
            '以下の': 'この',
            'Please provide': 'Translate',
            'Please': '',
        }
        
        # Casual → Formal
        casual_to_formal = {
            'して': 'してください',
            'この': '以下の',
            'Translate': 'Please translate',
            '英訳せよ': '英訳してください',
        }
        
        # Randomly choose direction
        mapping = random.choice([formal_to_casual, casual_to_formal])
        
        for old, new in mapping.items():
            if old in content:
                content = content.replace(old, new, 1)
                prompt['content'] = content
                break
        
        return prompt
    
    def _mutate_format(self, prompt: Dict) -> Dict:
        """Mutate prompt format structure."""
        content = prompt['content']
        
        formats = [
            "{text}\n\nAbove text in English:",
            "Japanese: {text}\nEnglish:",
            "「{text}」を英語にすると：",
            "翻訳対象：{text}\n翻訳結果：",
        ]
        
        # If current format is simple, try a structured one
        if '{text}' in content and content.count('\n') < 2:
            prompt['content'] = random.choice(formats)
        
        return prompt
    
    def _mutate_instruction(self, prompt: Dict) -> Dict:
        """Mutate instruction words."""
        content = prompt['content']
        
        instruction_variants = {
            '翻訳': ['訳', '英訳', '変換', '英語化'],
            'translate': ['convert', 'render', 'transform'],
            'Translate': ['Convert', 'Render', 'Transform'],
        }
        
        for original, variants in instruction_variants.items():
            if original in content:
                variant = random.choice(variants)
                content = content.replace(original, variant, 1)
                prompt['content'] = content
                break
        
        return prompt
    
    def _mutate_parameters(self, prompt: Dict) -> Dict:
        """Mutate generation parameters (temperature, max_tokens)."""
        # Mutate temperature
        if random.random() < 0.5:
            delta = random.uniform(-0.1, 0.1)
            new_temp = prompt['temperature'] + delta
            prompt['temperature'] = max(0.0, min(2.0, new_temp))
        
        # Mutate max_tokens
        if random.random() < 0.3:
            delta = random.randint(-50, 50)
            new_max = prompt['max_tokens'] + delta
            prompt['max_tokens'] = max(100, min(1000, new_max))
        
        return prompt
    
    def _mutate_add_example(self, prompt: Dict) -> Dict:
        """Add an example to the prompt."""
        content = prompt['content']
        
        # Only add example if not already present
        if 'Example' not in content and '例' not in content:
            examples = [
                "\n\n例：「こんにちは」 → \"Hello\"",
                "\n\nExample: 「ありがとう」 → \"Thank you\"",
                "\n\n※ 自然で正確な翻訳を心がけてください。",
            ]
            
            example = random.choice(examples)
            # Insert example before {text}
            if '{text}' in content:
                parts = content.split('{text}')
                content = parts[0] + example + '\n{text}' + parts[1] if len(parts) > 1 else parts[0] + example + '\n{text}'
                prompt['content'] = content
        
        return prompt
    
    def get_best_prompt(self, scores: List[Tuple[int, float]]) -> Dict[str, Any]:
        """Get the best performing prompt.
        
        Args:
            scores: List of (prompt_index, score) tuples
        
        Returns:
            Best prompt dict
        """
        best_idx, best_score = max(scores, key=lambda x: x[1])
        return self.population[best_idx]
    
    def get_population_diversity(self) -> float:
        """Calculate population diversity.
        
        Returns:
            Diversity score (0-1)
        """
        # Simple diversity: unique prompt count / total
        unique_prompts = len(set(p['content'] for p in self.population))
        return unique_prompts / len(self.population)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get population statistics.
        
        Returns:
            Statistics dict
        """
        return {
            'generation': self.generation,
            'population_size': len(self.population),
            'diversity': self.get_population_diversity(),
            'avg_temperature': sum(p['temperature'] for p in self.population) / len(self.population),
            'avg_max_tokens': sum(p['max_tokens'] for p in self.population) / len(self.population)
        }


from typing import Optional

