"""Run the course MAF worker using stateless Chat Completions for gateway tool calls."""
import asyncio
import os
import sys
from pathlib import Path


def main():
    # The launcher sets cwd to the course worker directory. Import its board too.
    sys.path.insert(0, str(Path.cwd()))
    import maf_worker
    from agent_framework.openai import OpenAIChatCompletionClient

    maf_worker.client = OpenAIChatCompletionClient(
        model=os.environ["WORKER_MODEL"],
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
    )
    asyncio.run(maf_worker.main())


if __name__ == "__main__":
    main()
