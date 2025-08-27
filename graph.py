import logging
import asyncio
from typing import Dict, Any
from datetime import datetime, timedelta
from langgraph.graph import StateGraph, END

# Import all the processing nodes
from nodes.planner import plan_queries          # Step 1: Generate search queries
from nodes.searcher import gather_candidates    # Step 2: Find articles
from nodes.fetcher import fetch_and_extract     # Step 3: Extract content
# from nodes.dedupe import dedupe_and_cluster     # Step 4: Remove duplicates (COMMENTED OUT)
from nodes.summarizer import summarize_and_format  # Step 5: AI summarization

# Configure logging for the workflow
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def build_graph() -> StateGraph:
    
    # Create the graph with a dictionary state
    workflow = StateGraph(Dict[str, Any])
    
    # Add all the processing nodes to the graph
    workflow.add_node("plan", plan_queries)           # Generate search queries
    workflow.add_node("search", gather_candidates)    # Find articles from RSS + web
    workflow.add_node("fetch", fetch_and_extract)     # Extract content from URLs
    # workflow.add_node("dedupe", dedupe_and_cluster)   # Remove duplicates & cluster (COMMENTED OUT) too strict...
    workflow.add_node("summarize", summarize_and_format)  # AI summarization
    
    # Set the entry point (where the workflow starts)
    workflow.set_entry_point("plan")
    
    # Define the flow - how data moves between nodes
    workflow.add_edge("plan", "search")      # plan → search
    workflow.add_edge("search", "fetch")     # search → fetch
    # workflow.add_edge("fetch", "dedupe")     # fetch → dedupe (COMMENTED OUT) too strict...
    # workflow.add_edge("dedupe", "summarize") # dedupe → summarize (COMMENTED OUT)
    workflow.add_edge("fetch", "summarize")  # fetch → summarize (SKIP DEDUPE)
    workflow.add_edge("summarize", END)      # summarize → END (workflow complete)
    
    # Compile the graph into an executable workflow
    return workflow.compile()

async def run_digest(target_date: datetime = None) -> Dict[str, Any]: # try expect block to catch early....
    
    try:
        # Build the workflow graph
        graph = build_graph()
        
        logger.info("Starting carbon accounting digest generation...")
        
        # Initialize the state with the target date
        # This is what gets passed to the first node (plan)
        initial_state = {
            'target_date': target_date or (datetime.now() - timedelta(days=1))
        }
        
        # Run the entire workflow
        # This will execute: plan → search → fetch → dedupe → summarize # worried about the dedupe...
        result = graph.invoke(initial_state)
        
        logger.info("Digest generation completed successfully!")
        
        # Log summary of what was generated
        if result.get('digest'):
            logger.info(f"Generated digest for {result['date']} with {result['summaries_count']} articles")
            if result.get('output_files'):
                logger.info(f"Output files: {result['output_files']}")
        else:
            logger.warning("No digest generated - no articles found")
        
        return result
        
    except Exception as e:
        logger.error(f"Error running digest pipeline: {e}")
        raise

def run_digest_sync(target_date: datetime = None) -> Dict[str, Any]: #Synchronous wrapper for run_digest
    return asyncio.run(run_digest(target_date))

# This allows the file to be run directly for testing
if __name__ == "__main__":
    run_digest_sync()
