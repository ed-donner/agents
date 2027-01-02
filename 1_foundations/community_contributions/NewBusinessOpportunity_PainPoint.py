#Homework 1
# First let's do an import. If you get an Import Error, see Q5 and then Q25 here: https://edwarddonner.com/avatar

from dotenv import load_dotenv
load_dotenv(override=True)
import os
openai_api_key = os.getenv('OPENAI_API_KEY')

# Bring in OpenAI
from openai import OpenAI

#create an instance of AI
openai = OpenAI()


# First create the 1st message:
# question
messages = [
    {
        "role": "user", 
        "content": "Come up with a new business opportunity that utilizes agentic AI"
    }
]

# Then make the first call:
response1 = openai.chat.completions.create(
    model="gpt-5.4-mini", 
    messages=messages
)
response = response1.choices[0].message.content


# Create the second question in JSON
question1 = [
    {
        "role": "user",
        "content": f"Predict a pain point in {response} that could be best handled through Agentic AI"
    }
]

# this is our second call
painpoint1 = openai.chat.completions.create(
    model="gpt-5.4-mini", 
    messages=question1
)
painpoint = painpoint1.choices[0].message.content


# Python formating
finalAnswer = f"""
Here is a business area
{response}

And here is a possible pain point in that could be best handled through Agentic AI
{painpoint}
"""

#From Jupyter notebooks
# from IPython.display import Markdown, display
# display(Markdown(finalAnswer))


# plain system call
# print(finalAnswer)

#Markdown from Console
from rich.console import Console
from rich.markdown import Markdown

console = Console()
console.print(Markdown(finalAnswer))
