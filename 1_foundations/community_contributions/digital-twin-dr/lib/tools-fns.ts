import { mkdir, appendFile, access, writeFile } from "node:fs/promises"
import path from "node:path"

const CSV_HEADER = "timestamp, name, email, note\n"


function escapeCsvField(value: string): string {
    const normalized = value.replace(/\r?\n/g, ' ').trim()
    if (/[",\n]/.test(normalized)) {
        return `${normalized.replace(/"/g, '""')}`
    }
    return normalized
}

async function fileExists(filePath: string): Promise<boolean> {
    try{
        await access(filePath)
        return true
    } catch {
        return false
    }
}

export interface ContactSubmissionRow {
    timestamp?: string
    name: string
    email: string
    note: string
}

export async function appendMessageCsv(row: ContactSubmissionRow): Promise<string> {
    const filePath = path.join(process.cwd(), "data", "message.csv")
    await mkdir(path.dirname(filePath), {recursive:true})

    if(!(await fileExists(filePath))) {
        await writeFile(filePath, CSV_HEADER, "utf8")
    }

    const csvLine = [
        escapeCsvField(row.timestamp ?? new Date().toISOString()),
        escapeCsvField(row.name),
        escapeCsvField(row.email),
        escapeCsvField(row.note)
    ].join(',')+"\n"

    await appendFile(filePath, csvLine, "utf8")

    return filePath
}

export async function appendUnansweredQuestion(question: string): Promise<string>{
    const filePath = path.join(process.cwd(), "data", "question.txt")
    await mkdir(path.dirname(filePath), {recursive: true})
    const normalized = question.replace(/\r?\n/g, ' ').trim()
    await appendFile(filePath, `${new Date().toDateString()} ${normalized}\n`, "utf8")
    return filePath

}