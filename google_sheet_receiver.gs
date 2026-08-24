/**
 * JC Facets Streamlit survey -> Google Sheets receiver.
 * Deploy as a Google Apps Script web app executed by the spreadsheet owner.
 */

const SPREADSHEET_ID = '1qFRhmbYunK4ouCYeaKJNHDU53Gq5uWxzx5j7UEFrGq8';
const STAFF_SHEET_NAME = 'JC Facets Responses';
const FAMILY_SHEET_NAME = 'Family Members';

const STAFF_HEADERS = [
  'Submission ID', 'Submitted At', 'Staff Category', 'Staff Name', 'Staff ID',
  'Department', 'Division', 'Designation', 'Self Enrolled', 'Self Facet/s',
  'Self Donor Code', 'Family Enrolled', 'Family Member Count'
];

const FAMILY_HEADERS = [
  'Submission ID', 'Submitted At', 'Staff ID', 'Staff Name',
  'Family Member Name', 'Relationship', 'Facet/s', 'Donor Code'
];

function doGet(e) {
  const action = e && e.parameter ? e.parameter.action : 'ping';

  if (action === 'status') {
    const submissionId = String(e.parameter.submissionId || '').trim();
    const spreadsheet = SpreadsheetApp.openById(SPREADSHEET_ID);
    const sheet = spreadsheet.getSheetByName(STAFF_SHEET_NAME);
    const saved = Boolean(
      submissionId && sheet && sheet.getLastRow() > 1 &&
      sheet.getRange(2, 1, sheet.getLastRow() - 1, 1)
        .createTextFinder(submissionId)
        .matchEntireCell(true)
        .findNext()
    );
    return jsonResponse_({ ok: true, saved: saved });
  }

  return jsonResponse_({ ok: true, service: 'JC Facets survey receiver' });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);

  try {
    if (!e || !e.postData || !e.postData.contents) {
      throw new Error('No survey response was received.');
    }

    const data = JSON.parse(e.postData.contents);
    validateResponse_(data);

    const spreadsheet = SpreadsheetApp.openById(SPREADSHEET_ID);
    const staffSheet = getOrCreateSheet_(spreadsheet, STAFF_SHEET_NAME, STAFF_HEADERS);
    const familySheet = getOrCreateSheet_(spreadsheet, FAMILY_SHEET_NAME, FAMILY_HEADERS);
    const familyMembers = Array.isArray(data.familyMembers) ? data.familyMembers : [];
    const submittedAt = new Date();

    staffSheet.appendRow([
      safeCell_(data.submissionId), submittedAt, safeCell_(data.staffCategory),
      safeCell_(data.staffName), safeCell_(data.staffId), safeCell_(data.department),
      safeCell_(data.division), safeCell_(data.designation), safeCell_(data.selfEnrolled),
      safeCell_(data.selfFacets), safeCell_(data.selfDonorCode),
      safeCell_(data.familyEnrolled), familyMembers.length
    ]);

    familyMembers.forEach(function (member) {
      familySheet.appendRow([
        safeCell_(data.submissionId), submittedAt, safeCell_(data.staffId),
        safeCell_(data.staffName), safeCell_(member.name),
        safeCell_(member.relationship), safeCell_(member.facets),
        safeCell_(member.donorCode)
      ]);
    });

    return jsonResponse_({ ok: true, submissionId: data.submissionId });
  } catch (error) {
    return jsonResponse_({ ok: false, error: String(error.message || error) });
  } finally {
    lock.releaseLock();
  }
}

function getOrCreateSheet_(spreadsheet, name, headers) {
  let sheet = spreadsheet.getSheetByName(name);
  if (!sheet) sheet = spreadsheet.insertSheet(name);
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheet.getRange(1, 1, 1, headers.length)
      .setFontWeight('bold')
      .setBackground('#10284e')
      .setFontColor('#ffffff');
    sheet.setFrozenRows(1);
    sheet.autoResizeColumns(1, headers.length);
  }
  return sheet;
}

function validateResponse_(data) {
  const mandatory = [
    'submissionId', 'staffCategory', 'staffName', 'staffId', 'department',
    'division', 'designation', 'selfEnrolled', 'familyEnrolled'
  ];
  mandatory.forEach(function (key) {
    if (!String(data[key] || '').trim()) throw new Error('Missing mandatory field: ' + key);
  });

  if (data.selfEnrolled === 'Yes' &&
      (!String(data.selfFacets || '').trim() || !String(data.selfDonorCode || '').trim())) {
    throw new Error('Self facet and donor code are required.');
  }

  if (data.familyEnrolled === 'Yes') {
    if (!Array.isArray(data.familyMembers) || data.familyMembers.length === 0) {
      throw new Error('At least one family member is required.');
    }
    data.familyMembers.forEach(function (member, index) {
      ['name', 'relationship', 'facets', 'donorCode'].forEach(function (key) {
        if (!String(member[key] || '').trim()) {
          throw new Error('Missing family member ' + (index + 1) + ' field: ' + key);
        }
      });
    });
  }
}

function safeCell_(value) {
  const text = String(value == null ? '' : value).trim();
  return /^[=+\-@]/.test(text) ? "'" + text : text;
}

function jsonResponse_(payload) {
  return ContentService
    .createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}
