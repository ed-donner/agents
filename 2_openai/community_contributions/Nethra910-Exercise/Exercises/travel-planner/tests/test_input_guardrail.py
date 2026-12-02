from agents import Runner, InputGuardrailTripwireTriggered
import asyncio

from travel_agents import travel_planning_agent
from models import TravelRequest


async def main():

    print("\nTEST 1: Valid Request")

    valid_request = TravelRequest(
        source="Delhi",
        destination="Manali",
        days=3,
        budget=15000,
        interests=["Nature", "Adventure"],
        travelers=2
    )

    try:
        result = await Runner.run(
            travel_planning_agent,
            valid_request.model_dump_json()
        )
        print("Guardrail Passed: Valid request accepted!")

    except InputGuardrailTripwireTriggered:
        print("Unexpected: Valid request was rejected!")

    print("\nTEST 2: Invalid Request")

    invalid_request = "Tell me a joke about programming."

    try:
        result = await Runner.run(
            travel_planning_agent,
            invalid_request
        )
        print("Unexpected: Guardrail allowed the request.")

    except InputGuardrailTripwireTriggered:
        print("Guardrail Passed: Invalid request blocked!")


if __name__ == "__main__":
    asyncio.run(main())