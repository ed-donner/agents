from agents import function_tool
from tavily import TavilyClient
from configurations import TAVILY_API_KEY,RESEND_API_KEY
import resend

tavily_client = TavilyClient( api_key = TAVILY_API_KEY )
resend.api_key = RESEND_API_KEY

@function_tool
def web_search_tool(query : str) -> str:
    """ 
    Search the web using Tavily and return revelant results.
    """
    response = tavily_client.search(
        query = query,
        search_depth = "basic",
        max_results=2
    )
    return str(response)


@function_tool
def send_email_tool(subject: str, text_body: str, html_body: str ) -> str:
    """ 
    Send out an email with the given subject and body to all sales prospects
    
    Args:
        subject: The subject of the email
        text_body: The body of the email as plain text
        html_body: The HTML body of the email
    """
    send_email(subject, text_body, html_body)
    return "Email sent successfully!"




def send_email(subject: str, text_body: str, html_body: str = None) -> str:
    if html_body is None:
        escaped_text = html.escape(text_body)
        formatted_html = f"<html><body><p>{escaped_text.replace(chr(10), '<br>\n')}</p></body></html>"
    else:
        formatted_html = html_body

    params = {
        "from": "Nethra <onboarding@resend.dev>",
        "to": "kodurunirmaln@gmail.com",
        "subject": subject,
        "text": text_body,      
        "html": formatted_html,  
    }

    resend.Emails.send(params)
    return "Email sent successfully!"
