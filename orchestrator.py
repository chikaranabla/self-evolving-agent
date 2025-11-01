"""Orchestrator for managing the evolution loop and MCP integration."""

import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
import time

from config import Config
from database import Database
from agents.gemini_provider import GeminiProvider
from agents.worker_agent import WorkerAgent
from agents.evaluator_agent import EvaluatorAgent
from agents.prompt_manager_agent import PromptManagerAgent
from mcp.mcp_manager import MCPManager
from mcp.mcp_generator import MCPGenerator
from mcp.mcp_validator import MCPValidator
from utils.logger import setup_logger
from utils.display import display

logger = setup_logger(__name__)


class Orchestrator:
    """Main orchestrator for the self-evolving agent system."""
    
    def __init__(self):
        """Initialize orchestrator and all components."""
        logger.info("Initializing Orchestrator...")
        
        # Initialize database
        self.db = Database()
        
        # Initialize Gemini provider
        self.gemini = GeminiProvider()
        
        # Initialize MCP components
        self.mcp_manager = MCPManager(Config.MCP_GENERATED_DIR, self.db)
        self.mcp_validator = MCPValidator()
        self.mcp_generator = MCPGenerator(self.gemini, self.mcp_validator)
        
        # Initialize agents
        self.worker = WorkerAgent(self.gemini, self.mcp_manager)
        self.evaluator = EvaluatorAgent(self.gemini)
        self.prompt_manager = PromptManagerAgent()
        
        # State tracking
        self.current_generation = 0
        self.mcp_servers_created = []
        self.last_mcp_generation = 0
        self.best_score_history = []
        
        logger.info("Orchestrator initialized successfully")
    
    async def run_evolution(
        self,
        input_text: str,
        max_generations: Optional[int] = None
    ) -> Dict[str, Any]:
        """Run the evolutionary optimization loop.
        
        Args:
            input_text: Japanese text to translate
            max_generations: Maximum number of generations to run
        
        Returns:
            Final results dict
        """
        max_generations = max_generations or Config.MAX_GENERATIONS
        
        display.show_info(f"Starting evolution for {max_generations} generations")
        logger.info(f"Starting evolution loop: max_generations={max_generations}")
        
        try:
            for generation in range(1, max_generations + 1):
                self.current_generation = generation
                
                # Show generation header
                display.show_generation_header(generation, max_generations)
                
                # Run generation
                results = await self._run_generation(input_text, generation)
                
                # Display results
                display.show_results_table(results)
                
                # Get best prompt and score
                best_result = max(results, key=lambda x: x['score'])
                best_score = best_result['score']
                best_prompt = best_result['prompt']
                best_prompt_id = best_result['prompt_id']
                
                display.show_best_prompt(generation, best_prompt, best_score)
                
                # Save best prompt to database
                self.db.save_best_prompt(generation, best_prompt_id, best_score)
                
                # Track best score
                self.best_score_history.append(best_score)
                
                # Check for MCP creation opportunity
                if await self._should_create_mcp(generation):
                    await self._create_mcp_if_needed()
                
                # Show MCP servers status
                if self.mcp_manager.active_servers:
                    servers_info = [
                        {
                            'name': name,
                            'status': 'active',
                            'tools': server['tools']
                        }
                        for name, server in self.mcp_manager.active_servers.items()
                    ]
                    display.show_mcp_servers_panel(servers_info)
                
                # Check convergence
                if self._check_convergence():
                    display.show_success(f"Converged at generation {generation}")
                    break
                
                # Prepare for next generation (unless it's the last one)
                if generation < max_generations:
                    # Evolve prompts based on scores
                    scores = [(r['idx'], r['score']) for r in results]
                    self.prompt_manager.evolve(scores)
            
            # Get final results
            final_results = await self._get_final_results()
            
            # Display final results
            display.show_final_results(
                best_prompt=final_results['best_prompt'],
                best_translation=final_results['best_translation'],
                best_score=final_results['best_score'],
                generation=self.current_generation,
                mcp_servers=self.mcp_servers_created
            )
            
            return final_results
            
        finally:
            # Cleanup: stop all MCP servers
            await self.mcp_manager.stop_all()
            logger.info("Evolution loop completed, MCP servers stopped")
    
    async def _run_generation(
        self,
        input_text: str,
        generation: int
    ) -> List[Dict[str, Any]]:
        """Run a single generation.
        
        Args:
            input_text: Input text to translate
            generation: Generation number
        
        Returns:
            List of result dictionaries
        """
        results = []
        
        # Save prompts to database
        prompt_ids = []
        for prompt_data in self.prompt_manager.population:
            prompt_id = self.db.save_prompt(
                generation=generation,
                content=prompt_data['content'],
                temperature=prompt_data['temperature'],
                max_tokens=prompt_data['max_tokens']
            )
            prompt_ids.append(prompt_id)
        
        # Execute translations in parallel
        tasks = []
        for idx, (prompt_data, prompt_id) in enumerate(zip(self.prompt_manager.population, prompt_ids)):
            task = self._execute_translation(
                idx=idx,
                prompt_id=prompt_id,
                prompt_data=prompt_data,
                input_text=input_text,
                generation=generation
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        valid_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Translation task failed: {result}")
            else:
                valid_results.append(result)
        
        return valid_results
    
    async def _execute_translation(
        self,
        idx: int,
        prompt_id: int,
        prompt_data: Dict[str, Any],
        input_text: str,
        generation: int
    ) -> Dict[str, Any]:
        """Execute a single translation.
        
        Args:
            idx: Prompt index in population
            prompt_id: Database prompt ID
            prompt_data: Prompt data dict
            input_text: Input text
            generation: Generation number
        
        Returns:
            Result dict
        """
        start_time = time.time()
        
        try:
            # Translate
            translation = await self.worker.translate(
                text=input_text,
                prompt_template=prompt_data['content'],
                temperature=prompt_data['temperature'],
                max_tokens=prompt_data['max_tokens']
            )
            
            # Save run
            run_id = self.db.save_run(
                generation=generation,
                prompt_id=prompt_id,
                input_text=input_text,
                output_text=translation
            )
            
            # Evaluate
            score = await self.evaluator.evaluate(
                original=input_text,
                translation=translation,
                method=Config.EVAL_METHOD
            )
            
            # Save evaluation
            self.db.save_evaluation(
                run_id=run_id,
                score=score,
                method=Config.EVAL_METHOD
            )
            
            elapsed = time.time() - start_time
            logger.debug(f"Prompt {idx} completed in {elapsed:.2f}s, score: {score:.4f}")
            
            return {
                'idx': idx,
                'prompt_id': prompt_id,
                'prompt': prompt_data['content'],
                'translation': translation,
                'score': score,
                'elapsed': elapsed
            }
            
        except Exception as e:
            logger.error(f"Error executing translation for prompt {idx}: {e}")
            return {
                'idx': idx,
                'prompt_id': prompt_id,
                'prompt': prompt_data['content'],
                'translation': f"[Error: {str(e)}]",
                'score': 0.0,
                'elapsed': time.time() - start_time
            }
    
    async def _should_create_mcp(self, generation: int) -> bool:
        """Check if we should attempt to create an MCP server.
        
        Args:
            generation: Current generation
        
        Returns:
            True if should attempt MCP creation
        """
        # Don't create too many MCPs
        if len(self.mcp_servers_created) >= Config.MAX_MCP_SERVERS:
            return False
        
        # Respect cooldown period
        if generation - self.last_mcp_generation < Config.MCP_GENERATION_COOLDOWN:
            return False
        
        # Need some history to make decision
        if generation < 3:
            return False
        
        return True
    
    async def _create_mcp_if_needed(self):
        """Create MCP server if evaluator suggests it."""
        # Ask evaluator for suggestion
        suggestion = self.evaluator.suggest_mcp_creation()
        
        if not suggestion:
            logger.debug("No MCP creation suggested")
            return
        
        # Check if this MCP already exists
        if suggestion['name'] in self.mcp_servers_created:
            logger.debug(f"MCP '{suggestion['name']}' already created")
            return
        
        logger.info(f"Creating MCP server: {suggestion['name']}")
        display.show_mcp_generation(suggestion['name'], suggestion['description'])
        
        try:
            # Generate MCP server code
            code = await self.mcp_generator.generate_server(
                capability_description=suggestion['description'],
                tool_specs=suggestion['tools']
            )
            
            if not code:
                display.show_mcp_validation(suggestion['name'], False, "Code generation failed")
                return
            
            # Validate code
            is_valid, error_msg = self.mcp_validator.validate(code)
            if not is_valid:
                display.show_mcp_validation(suggestion['name'], False, error_msg)
                return
            
            display.show_mcp_validation(suggestion['name'], True)
            
            # Save code to file
            file_path = Config.MCP_GENERATED_DIR / f"{suggestion['name']}_server.py"
            file_path.write_text(code, encoding='utf-8')
            
            logger.info(f"Saved MCP server code to: {file_path}")
            
            # Start MCP server
            success = await self.mcp_manager.start_server(
                name=suggestion['name'],
                file_path=file_path
            )
            
            if success:
                display.show_mcp_started(suggestion['name'])
                
                # Save to database
                self.db.save_mcp_server(
                    name=suggestion['name'],
                    description=suggestion['description'],
                    file_path=str(file_path),
                    status='active'
                )
                
                # Track creation
                self.mcp_servers_created.append(suggestion['name'])
                self.last_mcp_generation = self.current_generation
                
                logger.info(f"MCP server '{suggestion['name']}' started successfully")
            else:
                display.show_error(f"Failed to start MCP server: {suggestion['name']}")
                
        except Exception as e:
            logger.error(f"Error creating MCP server: {e}")
            display.show_error(f"MCP creation error: {str(e)}")
    
    def _check_convergence(self) -> bool:
        """Check if evolution has converged.
        
        Returns:
            True if converged
        """
        # Need enough history
        if len(self.best_score_history) < Config.CONVERGENCE_GENERATIONS:
            return False
        
        # Check recent improvement
        recent_scores = self.best_score_history[-Config.CONVERGENCE_GENERATIONS:]
        max_recent = max(recent_scores)
        min_recent = min(recent_scores)
        improvement = max_recent - min_recent
        
        if improvement < Config.CONVERGENCE_THRESHOLD:
            logger.info(f"Convergence detected: improvement={improvement:.4f} < {Config.CONVERGENCE_THRESHOLD}")
            return True
        
        return False
    
    async def _get_final_results(self) -> Dict[str, Any]:
        """Get final results summary.
        
        Returns:
            Results dict
        """
        # Get all best prompts from database
        best_prompts = self.db.get_all_best_prompts()
        
        if not best_prompts:
            # Get from current evaluation
            best_idx = max(range(len(self.prompt_manager.population)), 
                          key=lambda i: self.best_score_history[-1] if self.best_score_history else 0)
            best_prompt_data = self.prompt_manager.population[best_idx]
            best_score = self.best_score_history[-1] if self.best_score_history else 0.0
            
            return {
                'best_prompt': best_prompt_data['content'],
                'best_translation': '',
                'best_score': best_score,
                'generations': self.current_generation,
                'mcp_servers': self.mcp_servers_created,
                'score_history': self.best_score_history
            }
        
        # Find overall best
        overall_best = max(best_prompts, key=lambda x: x['score'])
        
        # Get the run for this prompt
        runs = self.db.get_runs_by_generation(overall_best['generation'])
        best_run = next((r for r in runs if r['prompt_id'] == overall_best['prompt_id']), None)
        
        return {
            'best_prompt': overall_best['content'],
            'best_translation': best_run['output_text'] if best_run else '',
            'best_score': overall_best['score'],
            'generations': self.current_generation,
            'mcp_servers': self.mcp_servers_created,
            'score_history': self.best_score_history,
            'evaluator_stats': self.evaluator.get_statistics(),
            'prompt_manager_stats': self.prompt_manager.get_statistics()
        }

