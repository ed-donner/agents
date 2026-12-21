function doPost(e) {
  try {
    const rawBody = e && e.postData ? e.postData.contents : "{}";
    const payload = JSON.parse(rawBody);
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    if (payload.type === "message") {
      const sheet = ss.getSheetByName("Messages");
      if (!sheet) {
        throw new Error('Sheet tab "Message" not found');
      }

      sheet.appendRow([
        payload.timestamp || new Date().toISOString(),
        payload.name || "",
        payload.email || "",
        payload.note || "",
      ]);
    } else if (payload.type === "question") {
      const sheet = ss.getSheetByName("Questions");
      if (!sheet) {
        throw new Error('Sheet tab "Questions" not found');
      }

      const question = payload.question || "";
      sheet.appendRow([
        payload.timestamp || new Date().toISOString(),
        question,
      ]);
      Logger.log(`appended question: ${question}`);
    } else {
      throw new Error(`Unsupported payload.type: ${String(payload.type)}`);
    }

    return ContentService.createTextOutput(
      JSON.stringify({ ok: true }),
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    Logger.log(`doPost error: ${message}`);

    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: message }),
    ).setMimeType(ContentService.MimeType.JSON);
  }
}
