import asyncio
import os
from pathlib import Path

from claude_agent_sdk import (
    AgentDefinition,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
)
from dotenv import load_dotenv

from research_agent.utils.message_handler import process_assistant_message
from research_agent.utils.subagent_tracker import SubagentTracker
from research_agent.utils.transcript import TranscriptWriter, setup_session

# Load environment variables
load_dotenv()

# Paths to prompt files
PROMPTS_DIR = Path(__file__).parent / "prompts"


def load_prompt(filename: str) -> str:
    """Load a prompt from the prompts directory."""
    prompt_path = PROMPTS_DIR / filename
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read().strip()


async def chat():
    """Start interactive chat with the trading strategy development agent."""

    # Check API key first, before creating any files
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\nError: ANTHROPIC_API_KEY not found.")
        print("Set it in a .env file or export it in your shell.")
        print("Get your key at: https://console.anthropic.com/settings/keys\n")
        return

    # Setup session directory and transcript
    transcript_file, session_dir = setup_session()

    # Create transcript writer
    transcript = TranscriptWriter(transcript_file)

    # Load prompts
    lead_agent_prompt = load_prompt("lead_agent.md")
    academic_researcher_prompt = load_prompt("academic_researcher.md")
    web_researcher_prompt = load_prompt("web_researcher.md")
    code_researcher_prompt = load_prompt("code_researcher.md")
    research_synthesizer_prompt = load_prompt("research_synthesizer.md")
    backtest_planner_prompt = load_prompt("backtest_planner.md")
    backtest_developer_prompt = load_prompt("backtest_developer.md")
    backtest_tester_prompt = load_prompt("backtest_tester.md")
    implementation_planner_prompt = load_prompt("implementation_planner.md")
    strategy_implementer_prompt = load_prompt("strategy_implementer.md")

    # Initialize subagent tracker with transcript writer and session directory
    tracker = SubagentTracker(transcript_writer=transcript, session_dir=session_dir)

    # Define specialized subagents for trading strategy development
    agents = {
        # Research Phase Agents
        "academic-researcher": AgentDefinition(
            description="Search academic papers on trading strategies (SSRN, arXiv, journals).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=academic_researcher_prompt,
            model="sonnet",
        ),
        "web-researcher": AgentDefinition(
            description="Search web resources on trading strategies (blogs, forums, QuantConnect).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=web_researcher_prompt,
            model="sonnet",
        ),
        "code-researcher": AgentDefinition(
            description="Search code implementations of trading strategies (GitHub, Kaggle).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=code_researcher_prompt,
            model="sonnet",
        ),
        # Synthesis Agent
        "research-synthesizer": AgentDefinition(
            description="Synthesize research into unified document with performance benchmarks.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=research_synthesizer_prompt,
            model="opus",
        ),
        # Backtest Planning and Development Agents
        "backtest-planner": AgentDefinition(
            description="Create VBT Pro implementation plan from research synthesis.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=backtest_planner_prompt,
            model="opus",
        ),
        "backtest-developer": AgentDefinition(
            description="Write VBT Pro backtest code from implementation plan.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=backtest_developer_prompt,
            model="sonnet",
        ),
        "backtest-tester": AgentDefinition(
            description="Execute, validate, and debug VBT Pro backtests against benchmarks.",
            tools=["Glob", "Read", "Write", "Bash"],
            prompt=backtest_tester_prompt,
            model="opus",
        ),
        # IB_insync Implementation Agents
        "implementation-planner": AgentDefinition(
            description="Plan IB_insync implementation from validated backtest.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=implementation_planner_prompt,
            model="sonnet",
        ),
        "strategy-implementer": AgentDefinition(
            description="Write production-ready IB_insync live trading code.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=strategy_implementer_prompt,
            model="sonnet",
        ),
    }

    hooks = {
        "PreToolUse": [
            HookMatcher(
                matcher=None,
                hooks=[tracker.pre_tool_use_hook],
            )
        ],
        "PostToolUse": [
            HookMatcher(
                matcher=None,
                hooks=[tracker.post_tool_use_hook],
            )
        ],
    }

    options = ClaudeAgentOptions(
        permission_mode="bypassPermissions",
        setting_sources=["project"],
        system_prompt=lead_agent_prompt,
        allowed_tools=["Task"],
        agents=agents,
        hooks=hooks,
        model="sonnet",
    )

    print("\n" + "=" * 60)
    print("  Trading Strategy Development Agent")
    print("=" * 60)
    print("\nDevelop trading strategies from research to live implementation.")
    print("\nDescribe a trading strategy. Type 'exit' to quit.\n")

    try:
        async with ClaudeSDKClient(options=options) as client:
            while True:
                # Get input
                try:
                    user_input = input("\nYou: ").strip()
                except (EOFError, KeyboardInterrupt):
                    break

                if not user_input or user_input.lower() in ["exit", "quit", "q"]:
                    break

                # Write user input to transcript (file only, not console)
                transcript.write_to_file(f"\nYou: {user_input}\n")

                # Send to agent
                await client.query(prompt=user_input)

                transcript.write("\nAgent: ", end="")

                # Stream and process response
                async for msg in client.receive_response():
                    if type(msg).__name__ == "AssistantMessage":
                        process_assistant_message(msg, tracker, transcript)

                transcript.write("\n")
    finally:
        transcript.write("\n\nGoodbye!\n")
        transcript.close()
        tracker.close()
        print(f"\nSession logs saved to: {session_dir}")
        print(f"  - Transcript: {transcript_file}")
        print(f"  - Tool calls: {session_dir / 'tool_calls.jsonl'}")


if __name__ == "__main__":
    asyncio.run(chat())
