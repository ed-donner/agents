export interface ContactSubmissionRow {
    timestamp: string
    name: string
    email: string
    note: string
}

async function postToSheetsWebhook(payload: Record<string, string>): Promise<void> {
    const webhookUrl = process.env.GOOGLE_SHEETS_WEBHOOK_URL
    if (!webhookUrl) {
        throw new Error("GOOGLE_SHEETS_WEBHOOK_URL is not configured")
    }

    const res = await fetch(webhookUrl, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(15_000) // 15 seconds
    })
    const text = await res.text()
    if (!res.ok) {
        const text = await res.text()
        throw new Error(`Google Sheets webhook failed (${res.status}): ${text}`)
    }
    try {
        const json = JSON.parse(text) as {ok?: Boolean; error?: string}
        if (json.ok === false) {
            throw new Error(`Apps Script returned error: ${json.error ?? text}`)
        } 
    } catch {
        throw new Error(`Unexpected non-JSON response from App Script: ${text.slice(0, 200)}`)
    }
}

export async function appendMessageToSheet(row: ContactSubmissionRow): Promise<void> {
    await postToSheetsWebhook({
        type: "message",
        timestamp: row.timestamp,
        name: row.name,
        email: row.email,
        note: row.note,
    })
}

export async function appendQuestionToSheet(question: string): Promise<void> {
    await postToSheetsWebhook({
        type: "question",
        timestamp: new Date().toISOString(),
        question: question.replace(/\r?\n/g, ' ').trim(),
    })
}
