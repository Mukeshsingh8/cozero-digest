import typer
import logging
from typing import Optional
from datetime import datetime, timedelta
from graph import run_digest_sync  # This is where the main processing happens
# from tools.store import StorageTool  # For database operations (COMMENTED OUT - deduplication disabled)
from config import config  # All application settings, single instance of the config object

# Configure logging for the entire application
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create the main CLI application using Typer
app = typer.Typer(
    name="cozero-digest",
    help="Carbon Accounting Daily Digest Generator",
    add_completion=False
)

@app.command()
def generate(
    date: Optional[str] = typer.Option(
        None, 
        "--date", 
        "-d", 
        help="Generate digest for specific date (YYYY-MM-DD). Defaults to yesterday."
    ),
    verbose: bool = typer.Option(
        False, 
        "--verbose", 
        "-v", 
        help="Enable verbose logging"
    )
):
    
    # create a main command and the flow would be : User Input → Date Validation → Call graph.py → Display Results → Save Files
    
    # Create a Debug Logger with the verbose flag 
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # STEP 1 would be to Validate and parse the target date
        target_date = None
        if date:
            try:
                # Convert string date to datetime object
                target_date = datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                typer.echo(f"Error: Invalid date format. Use YYYY-MM-DD")
                raise typer.Exit(1)
        else:
            # Try to catch an edge case: Default to yesterday if no date provided #very buggy
            target_date = datetime.now() - timedelta(days=1)
        
        # STEP 2 would be to Display startup information (some basic information about the run, #use AI to clean this....)
        typer.echo("🚀 Starting Carbon Accounting Digest Generation...")
        typer.echo(f"📅 Date: {target_date.strftime('%Y-%m-%d')}")
        typer.echo(f"🤖 Model: {config.OPENAI_MODEL}")  # this will come from config.py
        typer.echo(f"🔍 Search Results: {config.MAX_SEARCH_RESULTS}")  # will come from config.py
        typer.echo("─" * 50)
        
        # STEP 3 would be to Call the main processing pipeline
        # This is wheregraph.py runs the entire LangGraph workflow
        result = run_digest_sync(target_date)
        
        # STEP 4 Display results to user (clean using AI... hard to find emoticons!!!)
        if result.get('digest'):
            typer.echo("✅ Digest generated successfully!")
            typer.echo(f"📊 Articles processed: {result.get('summaries_count', 0)}")
            typer.echo(f"📁 Output files:")
            
            # Show what files were created
            output_files = result.get('output_files', {})
            for file_type, file_path in output_files.items():
                if file_path:
                    typer.echo(f"   • {file_type}: {file_path}")
            
            typer.echo("\n🎉 Done! Check the output files for your digest.")
        else:
            typer.echo("⚠️  No digest generated - no relevant articles found")
            typer.echo("💡 Try running again later or check the logs for details")
            
    except Exception as e:
        typer.echo(f"❌ Error: {e}")
        if verbose:
            logger.exception("Detailed error:")
        raise typer.Exit(1)

@app.command()
def status():
    """
    COMMAND: Show current status and statistics (DATABASE DISABLED)
    
    This command shows the current state of the system:
    - Database operations are disabled since deduplication is commented out
    
    CONNECTS TO: tools/store.py (database operations) - DISABLED
    """
    
    try:
        # Database operations disabled since deduplication is commented out
        # storage_tool = StorageTool()  # From tools/store.py
        # stats = storage_tool.get_article_count()  # Query the database
        
        typer.echo("📊 Carbon Accounting Digest Status")
        typer.echo("─" * 40)
        typer.echo("⚠️  Database operations disabled (deduplication commented out)")
        typer.echo("📚 Total Articles: N/A")
        typer.echo("✅ Processed: N/A")
        typer.echo("⏳ Unprocessed: N/A")
        typer.echo("📅 Last 24h: N/A")
        typer.echo("📈 Processing Rate: N/A")
        
    except Exception as e:
        typer.echo(f"❌ Error getting status: {e}")
        raise typer.Exit(1)

@app.command()
def config_info():
    """
    i want to display all the current settings from config.py.
    Useful for debugging and understanding what the system is configured to do.
    it would come fromconfig.py (all settings)
    """
    # looks good, Use AI to clean this up...
    typer.echo("⚙️  Carbon Accounting Digest Configuration")
    typer.echo("─" * 50)
    
    # Display core settings
    typer.echo(f"🤖 OpenAI Model: {config.OPENAI_MODEL}")
    typer.echo(f"🌍 Timezone: {config.TIMEZONE}")
    typer.echo(f"🔍 Max Search Results: {config.MAX_SEARCH_RESULTS}")
    typer.echo(f"⚡ Max Concurrent Requests: {config.MAX_CONCURRENT_REQUESTS}")
    typer.echo(f"⏱️  HTTP Timeout: {config.HTTP_TIMEOUT}s")
    typer.echo(f"🧠 Embeddings: {'Enabled' if config.USE_EMBEDDINGS else 'Disabled'}")
    typer.echo(f"📁 Output Directory: {config.OUTPUT_DIR}")
    typer.echo(f"💾 State Directory: {config.STATE_DIR}")
    
    # Display RSS sources (where we get news from)
    typer.echo(f"\n📡 RSS Sources ({len(config.RSS_SOURCES)}):")
    for source in config.RSS_SOURCES:
        typer.echo(f"   • {source}")
    
    # Display search queries (what we search for)
    typer.echo(f"\n🔍 Search Queries ({len(config.SEARCH_QUERIES)}):")
    for query in config.SEARCH_QUERIES[:5]:  # Show first 5
        typer.echo(f"   • {query}")
    if len(config.SEARCH_QUERIES) > 5:
        typer.echo(f"   ... and {len(config.SEARCH_QUERIES) - 5} more")

@app.command()
def setup():
    """
    bild something that basically checks if the application is set up correctly and if not, it will set it up.
    
    This should be run FIRST before using the application.
    
    CONNECTS TO: 
    - config.py (for settings)
    - tools/store.py (for database)
    - Creates directories for output and state
    """
    
    typer.echo("🔧 Carbon Accounting Digest Setup")
    typer.echo("─" * 40)
    
    # STEP 1: Check OpenAI API key (required for AI summarization)
    if not config.OPENAI_API_KEY:
        typer.echo("❌ OPENAI_API_KEY not found in environment")
        typer.echo("💡 Please set your OpenAI API key:")
        typer.echo("   export OPENAI_API_KEY='your-api-key-here'")
        raise typer.Exit(1)
    else:
        typer.echo("✅ OpenAI API key configured")
    
    # STEP 2: Test database connection (DISABLED - deduplication commented out)
    # try:
    #     storage_tool = StorageTool()  # From tools/store.py
    #     stats = storage_tool.get_article_count()  # This tests the database connection
    #     typer.echo("✅ Database initialized successfully")
    # except Exception as e:
    #     typer.echo(f"❌ Database initialization failed: {e}")
    #     raise typer.Exit(1)
    typer.echo("⚠️  Database operations disabled (deduplication commented out)")
    
    # STEP 3: Check and create output directories
    import os
    if os.path.exists(config.OUTPUT_DIR):
        typer.echo(f"✅ Output directory exists: {config.OUTPUT_DIR}")
    else:
        typer.echo(f"📁 Creating output directory: {config.OUTPUT_DIR}")
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    if os.path.exists(config.STATE_DIR):
        typer.echo(f"✅ State directory exists: {config.STATE_DIR}")
    else:
        typer.echo(f"📁 Creating state directory: {config.STATE_DIR}")
        os.makedirs(config.STATE_DIR, exist_ok=True)
    
    typer.echo("\n🎉 Setup completed successfully!")
    typer.echo("💡 Run 'cozero-digest generate' to create your first digest")

# This is the entry point when the script is run directly
if __name__ == "__main__":
    app()  # This starts the Typer CLI application
