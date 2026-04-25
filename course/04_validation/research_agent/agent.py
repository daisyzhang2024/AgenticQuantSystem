import asyncio
import os
from pathlib import Path

from claude_agent_sdk import (
    AgentDefinition,
    ClaudeAgentOptions,
    ClaudeSDKClient,
)
from dotenv import load_dotenv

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

    claude_md = load_claude_md()
    lead_prompt = load_prompt("lead_agent.md")
    if claude_md:
        lead_prompt = f"{lead_prompt}\n\n<project_context>\n{claude_md}\n</project_context>"

    agents = {
        "researcher": AgentDefinition(
            description="Research trading strategies using academic papers, blogs, and code repositories.",
            tools=["WebSearch", "WebFetch", "Write", "Skill"],
            prompt=load_prompt("researcher.md"),
            model="sonnet",
        ),
        "backtest-developer": AgentDefinition(
            description="Write VBT Pro backtest code from research findings.",
            tools=["Read", "Write", "Bash", "Skill"],
            prompt=load_prompt("backtest_developer.md"),
            model="sonnet",
        ),
        "backtest-tester": AgentDefinition(
            description="Execute, validate, and debug VBT Pro backtests against benchmarks.",
            tools=["Glob", "Read", "Write", "Bash"],
            prompt=load_prompt("backtest_tester.md"),
            model="sonnet",
        ),
        "live-code-generator": AgentDefinition(
            description="Translate VBT Pro backtest code to IB_insync live trading code.",
            tools=["Read", "Write"],
            prompt=load_prompt("live_code_generator.md"),
            model="sonnet",
        ),
    }

    options = ClaudeAgentOptions(
        permission_mode="bypassPermissions",
        setting_sources=["project"],
        system_prompt=lead_prompt,
        allowed_tools=["Task"],
        agents=agents,
        model="sonnet",
    )

    print("\n" + "=" * 60)
    print("  Trading Strategy Development Agent")
    print("=" * 60)
    print("\nDescribe a trading strategy. Type 'exit' to quit.\n")

    async with ClaudeSDKClient(options=options) as client:
        while True:
            try:
                user_input = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                break

            if not user_input or user_input.lower() in ["exit", "quit", "q"]:
                break

            await client.query(prompt=user_input)

            async for msg in client.receive_response():
                if type(msg).__name__ == "AssistantMessage":
                    for block in msg.content:
                        if type(block).__name__ == "TextBlock":
                            print(block.text, end="", flush=True)
            print()

    print("\nGoodbye!")


if __name__ == "__main__":
    asyncio.run(chat())
