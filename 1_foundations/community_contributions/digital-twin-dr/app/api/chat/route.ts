import { NextRequest, NextResponse } from "next/server"
import OpenAI from "openai"
import { chatTools, executeChatTool, getSystemPrompt } from "lib/chat-tools"

const openai = new OpenAI()

export async function POST(req: NextRequest) {
  try {
    const { messages } = await req.json()
    const systemPrompt = await getSystemPrompt()

    const conversation: OpenAI.Chat.Completions.ChatCompletionMessageParam[] = [
      {
        role: "system",
        content: systemPrompt,
      },
      ...(Array.isArray(messages) ? messages : []),
    ]

    for (let step=0; step < 4; step++) {
      const completion = await openai.chat.completions.create({
        model: "gpt-6-luna",
        messages: conversation,
        tools: chatTools,
        reasoning_effort: "none",
      })

      const assistantMessage = completion.choices[0]?.message
      if(!assistantMessage) {
        return NextResponse.json(
          {error: "Empty model response"},
          {status: 500}
        )
      }

      conversation.push(assistantMessage)
      const toolCalls = assistantMessage.tool_calls ?? []
      if(toolCalls.length === 0) {
        return NextResponse.json({
          reply: assistantMessage.content ?? "",
          messages: conversation,
        })
      }

      for (const call of toolCalls) {
        if (call.type !== "function") continue
        const output = await executeChatTool(
          call.function.name,
          call.function.arguments
        )
        conversation.push({
          role: "tool",
          tool_call_id: call.id,
          content: output
        })
      }
    }

    return NextResponse.json(
      {error: "Exceeded maximum tool call iterations"},
      {status: 500}
    )

  } catch (err){
    return NextResponse.json(
      {error: err instanceof Error ? err.message : "Chat request failed"},
      {status: 500}
    )
  }
}

/*
export async function POST(req: NextRequest) {
  try {
    const { messages } = await req.json();
    const system_prompt = await getSystemPrompt();


    const response = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${process.env.OPENAI_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: "gpt-4o-mini",
        messages: [
          { role: "system", content: system_prompt},
          ...(Array.isArray(messages) ? messages.slice(-12) : []),
        ],
        temperature: 0.4,
      }),
    });

    if (!response.ok) {
      const errText = await response.text();
      return NextResponse.json({ error: errText }, { status: response.status });
    }

    const data = await response.json();
    const reply = data.choices?.[0]?.message?.content ?? "No response generated.";
    return NextResponse.json({ reply });
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Chat request failed" },
      { status: 500 }
    );
  }
}*/