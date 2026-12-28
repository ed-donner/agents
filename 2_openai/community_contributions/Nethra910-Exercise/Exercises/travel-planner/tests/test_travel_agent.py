from agents import Runner, InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered 
from pydantic import ValidationError
import asyncio

from models import TravelRequest
from travel_agents import travel_planning_agent

async def main():

    request = TravelRequest(
            source="Delhi",
            destination="Manali",
            days=2,
            budget=20000,
            interests=["Nature", "Adventure"],
            travelers=2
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