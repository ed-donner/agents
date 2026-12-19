from agents import InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered,Runner
from pydantic import ValidationError
import asyncio

from models import TravelRequest
from travel_agents import travel_planning_agent

async def main():
    print("----> Travel Agent ----->")
    source = input("Enter your source location: ")
    destination = input("Enter your destination: ")
    days = int(input("Enter number of days for the trip: "))
    budget = float(input("Enter your budget for the trip: "))
    interests = input("Enter your interests (comma-separated): ").split(",")
    travelers = int(input("Enter number of travelers: "))

    request = TravelRequest(
        source = source,
        destination= destination,
        days = days,
        budget = budget,
        interests = [interest.strip() for interest in interests],
        travelers = travelers
    )

    try:
        result = await Runner.run(
            travel_planning_agent,
            request.model_dump_json(),
            context = request
        )
        print("\n -----> Travel Plan  <-----")
        print(result.final_output.model_dump_json(indent=2))
    except InputGuardrailTripwireTriggered:
        print("\nYour travel request was rejected by the Input Guardrail.")
    except OutputGuardrailTripwireTriggered:
        print("\nThe generated travel plan was rejected by the Output Guardrail.")
    except ValidationError as e:
        print("\nValidation Error:", e)
    except Exception as e:
        print("\nAn unexpected error occurred:", e)

if __name__ == "__main__":
    asyncio.run(main())

