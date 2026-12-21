import { mkdir, readFile, writeFile } from "node:fs/promises"
import path from "node:path"
import { extractText, getDocumentProxy } from "unpdf"

async function main() {
    const pdfPath = path.join(process.cwd(), "data", "linkedin.pdf")
    const outDir = path.join(process.cwd(), "data")
    const outPath = path.join(outDir, "linkedin.txt")
    
    const buffer = await readFile(pdfPath)
    const pdf = await getDocumentProxy(new Uint8Array(buffer))
    const { text }  = await extractText(pdf, {mergePages: true})
    const cleanText = (Array.isArray(text)) ? text.join('\n') : text.trim()
    
    await mkdir(outDir, {recursive: true})
    await writeFile(outPath, cleanText, "utf8")

    console.log(`Wrote ${text.trim().length} characters to ${outPath}`)
}
main()


