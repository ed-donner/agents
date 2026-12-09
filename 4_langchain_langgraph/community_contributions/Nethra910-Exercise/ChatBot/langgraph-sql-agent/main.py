import gradio as gr
from langchain.messages import HumanMessage 
from graph import graph

def chat(user_input,history):
    result = graph.invoke({
        "messages": [HumanMessage(content=user_input)],
    })
    assistant_message = result["messages"][-1].content
    return assistant_message 


demo = gr.ChatInterface(
    fn=chat,
    title="SQL Database Assistant",
    description="Ask questions about your MySQL student database.",
    examples=[
        "Show me all available tables.",
        "Who scored the highest marks?",
        "Calculate the average marks of all students.",
        "Show all AIML students.",
        "Count the number of students in each department."
    ],
    textbox=gr.Textbox(
        placeholder="Ask something about your database...",
        container=False
    )
)

if __name__ == "__main__":
    demo.launch()