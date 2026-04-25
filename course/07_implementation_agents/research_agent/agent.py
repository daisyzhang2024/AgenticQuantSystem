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

load_dotenv()

PROMPTS_DIR = Path(__file__).parent / "prompts"
PROJECT_ROOT = Path(__file__).parent.parent


def load_prompt(filename: str) -> str:
    with open(PROMPTS_DIR / filename, "r", encoding="utf-8") as f:
        return f.read().strip()


def load_claude_md() -> str:
    claude_md_path = PROJECT_ROOT / "CLAUDE.md"
    if claude_md_path.exists():
        with open(claude_md_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


async def chat():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\nError: ANTHROPIC_API_KEY not found.")
        print("Set it in a .env file or export it in your shell.")
        print("Get your key at: https://console.anthropic.com/settings/keys\n")
        return

    transcript_file, session_dir = setup_session()
    transcript = TranscriptWriter(transcript_file)
    tracker = SubagentTracker(transcript_writer=transcript, session_dir=session_dir)

    claude_md = load_claude_md()
    lead_prompt = load_prompt("lead_agent.md")
    if claude_md:
        lead_prompt = f"{lead_prompt}\n\n<project_context>\n{claude_md}\n</project_context>"

    agents = {
        "academic-researcher": AgentDefinition(
            description="Search academic papers on trading strategies (SSRN, arXiv, journals).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=load_prompt("academic_researcher.md"),
            model="sonnet",
        ),
        "web-researcher": AgentDefinition(
            description="Search web resources on trading strategies (blogs, forums, QuantConnect).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=load_prompt("web_researcher.md"),
            model="sonnet",
        ),
        "code-researcher": AgentDefinition(
            description="Search code implementations of trading strategies (GitHub, Kaggle).",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=load_prompt("code_researcher.md"),
            model="sonnet",
        ),
        "research-synthesizer": AgentDefinition(
            description="Synthesize research into unified document with performance benchmarks.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=load_prompt("research_synthesizer.md"),
            model="opus",
        ),
        "backtest-planner": AgentDefinition(
            description="Create VBT Pro implementation plan from research synthesis.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=load_prompt("backtest_planner.md"),
            model="opus",
        ),
        "backtest-developer": AgentDefinition(
            description="Write VBT Pro backtest code from implementation plan.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=load_prompt("backtest_developer.md"),
            model="sonnet",
        ),
        "backtest-tester": AgentDefinition(
            description="Execute, validate, and debug VBT Pro backtests against benchmarks.",
            tools=["Glob", "Read", "Write", "Bash"],
            prompt=load_prompt("backtest_tester.md"),
            model="opus",
        ),
        "implementation-planner": AgentDefinition(
            description="Plan IB_insync implementation from validated backtest.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=load_prompt("implementation_planner.md"),
            model="sonnet",
        ),
        "strategy-implementer": AgentDefinition(
            description="Write production-ready IB_insync live trading code.",
            tools=["Glob", "Read", "Write", "Skill"],
            prompt=load_prompt("strategy_implementer.md"),
            model="sonnet",
        ),
    }

    hooks = {
        "PreToolUse": [HookMatcher(matcher=None, hooks=[tracker.pre_tool_use_hook])],
        "PostToolUse": [HookMatcher(matcher=None, hooks=[tracker.post_tool_use_hook])],
    }

    options = ClaudeAgentOptions(
        permission_mode="bypassPermissions",
        setting_sources=["project"],
        system_prompt=lead_prompt,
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
                try:
                    user_input = input("\nYou: ").strip()
                except (EOFError, KeyboardInterrupt):
                    break

                if not user_input or user_input.lower() in ["exit", "quit", "q"]:
                    break

                transcript.write_to_file(f"\nYou: {user_input}\n")
                await client.query(prompt=user_input)
                transcript.write("\nAgent: ", end="")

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
