const ALERT_CONFIG = Object.freeze({
  spreadsheetId: "1Q6Nz14ts-4hh2-KkqIPp_mCuVIpqHedHBMNU1UCvRe8",
  sheetId: 935378781,
  stateProperty: "TELEGRAM_SIGNAL_SNAPSHOT",
  signalHeaders: [
    "Anniversary High",
    "Anniversary Low",
  ],
});

function setupTelegramSignalAlerts() {
  const properties = PropertiesService.getScriptProperties();
  if (!properties.getProperty("TELEGRAM_BOT_TOKEN") ||
      !properties.getProperty("TELEGRAM_CHAT_ID")) {
    throw new Error(
      "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in Apps Script project properties."
    );
  }

  const sheet = getAlertSheet_();
  properties.setProperty(
    ALERT_CONFIG.stateProperty,
    JSON.stringify(readSignalSnapshot_(sheet))
  );

  ScriptApp.getProjectTriggers()
    .filter((trigger) => trigger.getHandlerFunction() === "pollSignalChanges")
    .forEach((trigger) => ScriptApp.deleteTrigger(trigger));

  ScriptApp.newTrigger("pollSignalChanges")
    .timeBased()
    .atHour(16)
    .nearMinute(0)
    .everyDays(1)
    .inTimezone("Asia/Kolkata")
    .create();
}

function sendTelegramTestAlert() {
  sendTelegramAlert_(
    "Test notification from the Google Sheets signal alert script. " +
    "No spreadsheet values were changed."
  );
}

function pollSignalChanges() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) {
    return;
  }

  try {
    const properties = PropertiesService.getScriptProperties();
    const current = readSignalSnapshot_(getAlertSheet_());
    const saved = properties.getProperty(ALERT_CONFIG.stateProperty);
    if (saved === null) {
      properties.setProperty(
        ALERT_CONFIG.stateProperty,
        JSON.stringify(current)
      );
      return;
    }

    const previous = JSON.parse(saved);
    const changes = [];
    Object.keys(current).forEach((key) => {
      const oldSignal = previous[key] && previous[key].signal;
      const newSignal = current[key].signal;
      if ((oldSignal === "BUY" && newSignal === "SELL") ||
          (oldSignal === "SELL" && newSignal === "BUY")) {
        changes.push(
          `${current[key].symbol} - ${current[key].column}: ` +
          `${oldSignal} -> ${newSignal}\n` +
          `Anniversary Date: ${current[key].anniversaryDate}`
        );
      }
    });

    if (changes.length > 0) {
      sendTelegramAlert_(changes.join("\n"));
    }
    properties.setProperty(
      ALERT_CONFIG.stateProperty,
      JSON.stringify(current)
    );
  } finally {
    lock.releaseLock();
  }
}

function getAlertSheet_() {
  const spreadsheet = SpreadsheetApp.openById(ALERT_CONFIG.spreadsheetId);
  const sheet = spreadsheet.getSheetById(ALERT_CONFIG.sheetId);
  if (!sheet) {
    throw new Error(`Could not find worksheet gid ${ALERT_CONFIG.sheetId}.`);
  }
  return sheet;
}

function readSignalSnapshot_(sheet) {
  const values = sheet.getDataRange().getDisplayValues();
  if (values.length === 0) {
    throw new Error("The target worksheet is empty.");
  }

  const headers = values[0].map((header) => header.trim().toUpperCase());
  const symbolIndex = headers.findIndex(
    (header) => header === "NSE:SYMBOL" || header === "SYMBOL"
  );
  if (symbolIndex === -1) {
    throw new Error("Could not find the NSE:SYMBOL column.");
  }
  const anniversaryDateIndex = headers.indexOf("ANNIVERSARY DATE");
  if (anniversaryDateIndex === -1) {
    throw new Error('Could not find the "Anniversary Date" column.');
  }

  const signalColumns = ALERT_CONFIG.signalHeaders.map((name) => {
    const index = headers.indexOf(name.toUpperCase());
    if (index === -1) {
      throw new Error(`Could not find the "${name}" column.`);
    }
    return { name, index };
  });

  const snapshot = {};
  values.slice(1).forEach((row) => {
    const symbol = (row[symbolIndex] || "").trim();
    if (!symbol) {
      return;
    }
    signalColumns.forEach(({ name, index }) => {
      const key = `${symbol}|${name}`;
      snapshot[key] = {
        symbol,
        column: name,
        signal: (row[index] || "").trim().toUpperCase(),
        anniversaryDate: (row[anniversaryDateIndex] || "").trim(),
      };
    });
  });
  return snapshot;
}

function sendTelegramAlert_(changes) {
  const properties = PropertiesService.getScriptProperties();
  const token = properties.getProperty("TELEGRAM_BOT_TOKEN");
  const chatId = properties.getProperty("TELEGRAM_CHAT_ID");
  if (!token || !chatId) {
    throw new Error("Telegram bot token and chat ID must be configured.");
  }

  const response = UrlFetchApp.fetch(
    `https://api.telegram.org/bot${token}/sendMessage`,
    {
      method: "post",
      contentType: "application/json",
      payload: JSON.stringify({
        chat_id: chatId,
        text: `Google Sheets signal change\n${changes}`,
      }),
      muteHttpExceptions: true,
    }
  );
  const body = JSON.parse(response.getContentText());
  if (response.getResponseCode() < 200 ||
      response.getResponseCode() >= 300 ||
      body.ok !== true) {
    throw new Error(
      `Telegram delivery failed: ${body.description || response.getResponseCode()}`
    );
  }
}
