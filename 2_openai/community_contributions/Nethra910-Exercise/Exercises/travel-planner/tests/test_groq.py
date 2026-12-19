from agents import Runner 
import asyncio
from travel_agents import testing_agent1

async def main():
    result = await Runner.run(
                testing_agent1,
                "Hello, How are you ?"
            )
    print(result.final_output)

if __name__ == "__main__":
    asyncio.run(main())