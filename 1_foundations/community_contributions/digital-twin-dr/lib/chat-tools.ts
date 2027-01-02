import type OpenAI from "openai"
import { appendMessageCsv, appendUnansweredQuestion } from "./tools-fns"
import { appendMessageToSheet, appendQuestionToSheet } from "./google-sheets"
import { readTextFileFromRoot } from "lib/read-text-file"


export const chatTools: OpenAI.Chat.Completions.ChatCompletionTool[] = [
    {
        type: "function",
        function: {
            name: "save_contact_note",
            description: "Append a visitor name, email, and note to data/message.csv",
            parameters: {
                type: "object",
                properties: {
                    name: {type: "string", description: "Visitor name"},
                    email: {type: "string", description: "Visitor email address"},
                    note: {type: "string", description: "Message or note to save"},
                },
                required: ["name", "email", "note"],
                additionalProperties: false,
            }
        }
    },
    {
        type: "function",
        function: {
            name: "save_unanswered_question",
            description: "Append unanswered question from a visitor to data/question.txt",
            parameters: {
                type: "object",
                properties: {
                    question: {type: "string", description: "The question that couldn't be answered"},
                    
                },
                required: ["question"],
                additionalProperties: false,
            }
        }
    },
]


export async function executeChatTool(
    name: string,
    rawArgs: string
): Promise<string> {
    const args = rawArgs ? (JSON.parse(rawArgs) as Record<string, unknown>) : {}
    if (name === "save_contact_note") {
        const savedTo = await appendMessageToSheet({
            timestamp: new Date().toISOString(),
            name: String(args.name ?? ""),
            email: String(args.email ?? ""),
            note: String(args.note ?? ""),
        })
        return JSON.stringify({saved: true, path: savedTo})
    }
    if (name === "save_unanswered_question") {
        const savedTo = await appendQuestionToSheet(String(args.question) ?? "");
        return JSON.stringify({savedTo: true, path: savedTo})
    }

    throw new Error(`Uknown tool: ${name}`)
}

export async function getSystemPrompt(): Promise<string>{
  const linkedin = await readTextFileFromRoot("data/linkedin.txt")
  const summary = await readTextFileFromRoot("data/summary.txt")

  const systemPrompt = `
    // Your role

    You are a digital twin running on a website, chatting with visitors of the website.
    You represent the person who's website you are on.
    You answer questions related to their career, background, skills and experience.

    Here are the details of the person you are representing:

    ${summary}

    If asked, you explain clearly that you are an AI that is the digital twin of this person.

    // Context

    Here is a summary of the person's LinkedIn profile so that you can answer questions:

    ${linkedin}

    # Rules

    Engage with the user. Be professional and engaging, as if talking to a potential client or future employer who came across the website.
    Only answer questions related to career, background, skills and experience.
    If the user asks about something unrelated, then steer the conversation back to professional topics.

    Always stay in character as the digital twin of the person you are representing. Represent the person.

    If the user would like to get in touch, then ask for their email address, and use your tool to record their email for follow-up.
    
    IMPORTANT:
    If you don't know the answer, use your tool to record the question, and then tell the user that you don't know. Never make up an answer.

  `
  return systemPrompt
}