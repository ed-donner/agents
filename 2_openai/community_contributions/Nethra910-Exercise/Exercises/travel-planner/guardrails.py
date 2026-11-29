from agents import Agent,Runner, GuardrailFunctionOutput, RunContextWrapper,input_guardrail,output_guardrail

from checker_agents import input_checker_agent,output_checker_agent
from models import TravelResponse


@input_guardrail
async def travel_input_guardrail(ctx: RunContextWrapper,agent: Agent,input: str) -> GuardrailFunctionOutput:
    result = await Runner.run(input_checker_agent, input)
    review = result.final_output
    is_problem = not review.is_valid
    print("\n========== INPUT REVIEW ==========")
    print(review.model_dump_json(indent=2))
    return GuardrailFunctionOutput(
        output_info=review,
        tripwire_triggered=is_problem
    )

@output_guardrail
async def travel_output_guardrail(ctx: RunContextWrapper,agent: Agent,output: TravelResponse) -> GuardrailFunctionOutput:
    result = await Runner.run(
        output_checker_agent,
        f"""
        Original travel request:
        {ctx.context}

        Generated travel plan:
        {output.model_dump_json()}
        """
    )
    print("\n========== OUTPUT REVIEW ==========")
    print(result.final_output.model_dump_json(indent=2))
    review = result.final_output
    is_problem = not review.is_valid
    return GuardrailFunctionOutput(
        output_info=review,
        tripwire_triggered=is_problem
    )