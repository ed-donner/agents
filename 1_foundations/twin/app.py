from openai import OpenAI
from context import TWIN_SYSTEM_PROMPT
from tools import tools, handle_tool_calls
from styles import CSS, JS, EXAMPLES
from dotenv import load_dotenv
import gradio as gr
import os

load_dotenv(override=True)

MODEL_NAME = "gemini-flash-lite-latest"

gemini_api_key=os.getenv('GEMINI_API_KEY')
gemini_base_url=os.getenv('GEMINI_BASE_URL')
#openai = OpenAI()
ollama_base_url = "http://localhost:11964/v1"
ollama_model_name = "gpt-oss:latest"
openai = OpenAI(api_key=gemini_api_key, base_url=os.getenv('GEMINI_BASE_URL'), timeout=60)
ollama = OpenAI( api_key="ollama", base_url=ollama_base_url)
system = [{"role": "system", "content": TWIN_SYSTEM_PROMPT}]


def chat(message, history):
    messages = system + history + [{"role": "user", "content": message}]
    response = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
    # response = ollama.chat.completions.create(model=ollama_model_name, messages=messages, tools=tools)
    print(response.choices[0].finish_reason, response.choices[0].message.content)
    while response.choices[0].finish_reason=="tool_calls":
        message = response.choices[0].message
        tool_calls = message.tool_calls
        results = handle_tool_calls(tool_calls)
        messages.append(message)
        messages.extend(results)
        print(f"messages {messages}")
        response = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
        print(f"messages {messages}")
        # response = ollama.chat.completions.create(model=ollama_model_name, messages=messages, tools=tools)
        print(f"AFTER reason :{response.choices[0].finish_reason}, content: {response.choices[0].message.content}")

    reply = response.choices[0].message.content
    print(f"reply: {reply}") 
    evaluation_messages = [
        {"role": "system", "content": "You are a strict content evaluator. Your job is to determine if a given message is strictly related to work topics only. Respond with only 'WORK_RELATED' if the message is strictly about work, or 'NOT_WORK_RELATED' if it contains any non-work content."},
        {"role": "user", "content": f"Evaluate the following message:\n\n{reply}"}
    ]
    evaluation_response = openai.chat.completions.create(model=MODEL_NAME, messages=evaluation_messages)
    #response = openai.chat.completions.create(model=MODEL_NAME, messages=evaluation_messages, tools=tools)
    evaluation_result = evaluation_response.choices[0].message.content.strip()
    print(f"evaluation result: {evaluation_result}")

    if evaluation_result != "WORK_RELATED":
        return "I'm sorry, I can only assist with work-related topics."

    return reply
   # return response.choices[0].message.content

# def chat(message, history):
#     messages = system + history + [{"role": "user", "content": message}]
#     # response = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
#     response = ollama.chat.completions.create(model=ollama_model_name, messages=messages, tools=tools)
#     while response.choices[0].finish_reason == "tool_calls":
#         message = response.choices[0].message
#         tool_calls = message.tool_calls
#         results = handle_tool_calls(tool_calls)
#         messages.append(message)
#         messages.extend(results)
#         # response: ChatCompletion = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
#         response: ChatCompletion = ollama.chat.completions.create(model=ollama_model_name, messages=messages, tools=tools)
#     return response.choices[0].message.content



if __name__ == "__main__":
    gr.ChatInterface(
        chat,
        examples=EXAMPLES,
        title="Digital Twin",
        description="Talk to my AI twin about my career",
        chatbot=gr.Chatbot(show_label=False),
    ).launch(inline=True, inbrowser=False, css=CSS, js=JS, theme=gr.themes.Base() )

