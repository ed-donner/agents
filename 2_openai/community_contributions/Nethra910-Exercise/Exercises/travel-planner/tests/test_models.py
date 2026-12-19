from models import TravelRequest, TravelResponse, input_review, output_review
from pydantic import ValidationError
request1 = TravelRequest(
    source = "Delhi",
    destination= "Manali",
    days = 5,
    budget = 20000,
    interests = ["mountains", "Nature", "adventure"],
    travelers = 2
)

print("test1 : TravelRequest")
print(request1.model_dump())

print("\n")
print("test2 : Invalid TravelRequest")
try:
    request2 = TravelRequest(
        source = "Delhi",
        destination= "Manali",
        days = 0,  # Invalid value
        budget = -100,  # Invalid value
        interests = ["mountains", "Nature", "adventure"],
        travelers = 2
    )
    print(request2.model_dump())
except ValidationError as e:
    print(e) 



# TEST 3: Input review
review = input_review(
    is_valid=True,
    reasoning="All required travel information is available."
)
print("\nTEST 3: Input Review")
print(review.model_dump())


output = output_review(
    is_valid=True,
    reasoning="The itinerary is valid."
)

print("\nTEST 4: Output Review")
print(output.model_dump())

# TEST 5: Travel response
response = TravelResponse(
    trip_summary="A five-day trip to Manali.",
    destination="Manali",
    total_days=5,
    daily_itinerary=[
        {
            "day": 1,
            "location": "Manali",
            "activities": ["Explore Mall Road"],
            "food_recommendations": ["Local cuisine"],
            "estimated_cost": 2000
        }
    ],
    total_estimated_cost=2000,
    travel_tips=["Carry warm clothes."]
)
print("\nTEST 5: Travel Response")
print(response.model_dump())
