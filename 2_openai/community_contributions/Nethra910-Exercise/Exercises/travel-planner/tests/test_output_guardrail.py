from agents import Runner
import asyncio

from models import TravelRequest, TravelResponse
from checker_agents import output_checker_agent



async def main():

    # Original travel request
    request = TravelRequest(
            source="Delhi",
            destination="Manali",
            days=2,
            budget=20000,
            interests=["Nature", "Adventure"],
            travelers=2
        )

    # Sample generated travel plan
    travel_plan = TravelResponse(
            trip_summary="A two-day trip to Manali.",
            destination="Manali",
            total_days=2,
            daily_itinerary=[
                {
                    "day": 1,
                    "location": "Manali",
                    "activities": [
                        "Visit Hadimba Temple",
                        "Explore Mall Road"
                    ],
                    "food_recommendations": [
                        "Local Himachali food"
                    ],
                    "estimated_cost": 5000
                },
                {
                    "day": 2,
                    "location": "Solang Valley",
                    "activities": [
                        "Enjoy the mountain scenery",
                        "Explore the valley"
                    ],
                    "food_recommendations": [
                        "Local restaurants"
                    ],
                    "estimated_cost": 6000
                }
            ],
            total_estimated_cost=11000,
            travel_tips=[
                "Carry warm clothes",
                "Check weather conditions"
            ]
        )

    # Run Output Checker Agent
    result = await Runner.run(
            output_checker_agent,
            f"""
            Original Travel Request:
            {request.model_dump_json()}

            Generated Travel Plan:
            {travel_plan.model_dump_json()}
            """
        )

    print("\nOUTPUT CHECKER RESULT:")
    print(result.final_output.model_dump())


if __name__ == "__main__":
    asyncio.run(main())

