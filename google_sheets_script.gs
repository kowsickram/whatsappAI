/**
 * ================================================
 *  Backero Private Limited — WhatsApp CRM
 *  Google Apps Script → Google Sheets Logger
 *  
 *  HOW TO DEPLOY:
 *  1. Open Google Sheets → Extensions → Apps Script
 *  2. Paste this entire script
 *  3. Click Deploy → New Deployment → Web App
 *  4. Set "Execute as" = Me, "Who has access" = Anyone
 *  5. Copy the Web App URL → paste as SHEETS_WEBHOOK_URL in Render
 * ================================================
 */

function doPost(e) {
  try {
    var data = JSON.parse(e.postData.contents);
    var ss   = SpreadsheetApp.getActiveSpreadsheet();

    if (data.type === "LEAD") {
      logLead(ss, data);
    } else if (data.type === "APPOINTMENT") {
      logAppointment(ss, data);
    }

    return ContentService
      .createTextOutput(JSON.stringify({ status: "success" }))
      .setMimeType(ContentService.MimeType.JSON);

  } catch (err) {
    return ContentService
      .createTextOutput(JSON.stringify({ status: "error", message: err.message }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}


// ── Log Lead to "Leads" sheet ──────────────────
function logLead(ss, data) {
  var sheet = ss.getSheetByName("Leads");
  if (!sheet) {
    sheet = ss.insertSheet("Leads");
    sheet.appendRow([
      "Timestamp", "Phone Number", "Lead Summary",
      "Status", "Follow-up Date", "Notes"
    ]);
    // Format header row
    sheet.getRange(1, 1, 1, 6).setBackground("#1a73e8").setFontColor("white").setFontWeight("bold");
  }

  sheet.appendRow([
    data.timestamp,
    data.phone,
    data.summary,
    "New",       // Status — change to Contacted / Closed etc.
    "",          // Follow-up date — fill manually
    ""           // Notes
  ]);

  // Highlight new row
  var lastRow = sheet.getLastRow();
  sheet.getRange(lastRow, 4).setBackground("#fce8b2"); // Yellow = New
}


// ── Log Appointment to "Appointments" sheet ────
function logAppointment(ss, data) {
  var sheet = ss.getSheetByName("Appointments");
  if (!sheet) {
    sheet = ss.insertSheet("Appointments");
    sheet.appendRow([
      "Timestamp", "Phone Number", "Appointment Details",
      "Status", "Confirmed By", "Notes"
    ]);
    sheet.getRange(1, 1, 1, 6).setBackground("#0f9d58").setFontColor("white").setFontWeight("bold");
  }

  sheet.appendRow([
    data.timestamp,
    data.phone,
    data.summary,
    "Pending",   // Status
    "",
    ""
  ]);
}


// ── Dashboard summary (optional — run manually) ─
function updateDashboard() {
  var ss         = SpreadsheetApp.getActiveSpreadsheet();
  var leadsSheet = ss.getSheetByName("Leads");
  var apptSheet  = ss.getSheetByName("Appointments");
  var dashSheet  = ss.getSheetByName("Dashboard");

  if (!dashSheet) dashSheet = ss.insertSheet("Dashboard");

  dashSheet.clearContents();

  var totalLeads = leadsSheet ? leadsSheet.getLastRow() - 1 : 0;
  var totalAppts = apptSheet  ? apptSheet.getLastRow()  - 1 : 0;

  dashSheet.getRange("A1").setValue("Backero Pvt Ltd — WhatsApp CRM Dashboard");
  dashSheet.getRange("A1").setFontSize(16).setFontWeight("bold");

  dashSheet.getRange("A3").setValue("Total Leads Captured");
  dashSheet.getRange("B3").setValue(totalLeads);

  dashSheet.getRange("A4").setValue("Total Appointments Booked");
  dashSheet.getRange("B4").setValue(totalAppts);

  dashSheet.getRange("A5").setValue("Last Updated");
  dashSheet.getRange("B5").setValue(new Date().toLocaleString());
}
