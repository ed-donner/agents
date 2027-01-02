import { readFile } from "node:fs/promises"
import path from "node:path"

export async function readTextFileFromRoot(relativePath: string): Promise<string> {
    const fullPath = path.join(process.cwd(), relativePath)
    return readFile(fullPath, "utf-8")
}