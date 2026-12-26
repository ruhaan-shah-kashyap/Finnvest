/* Explicit account sync. No localStorage, no background collection. */
'use strict';
function setNoteStatus(ref, message) {
  ref.status = message;
  if (S.activeAssessmentRef === ref) {
    const label = document.getElementById('notes-status');
    if (label) label.textContent = message;
  }
}
function validSavedNote(data) {
  if(!data||typeof data.text!=='string'||!Number.isInteger(data.revision)||data.revision<0)throw Error('The notes response could not be verified. Your draft was preserved.');
  return data;
}
function applySavedNote(ref, data) {
  validSavedNote(data);
  ref.notes = data.text; ref.revision = data.revision; ref.dirty = false;
  if (S.activeAssessmentRef !== ref) return;
  const field = document.getElementById('assessment-notes');
  if (field) field.value = ref.notes;
  if (S.adultWorkbook?.id === ref.lessonId) {
    S.adultWorkbook.notes = ref.notes;
    const button = document.getElementById('adult-assess-start');
    if (button) button.disabled = !ref.notes.trim();
  }
}
async function loadAssessmentNotes() {
  const ref = S.activeAssessmentRef, token = S.token;
  if (!ref?.canSave || ref.busy) return;
  if (ref.dirty && !confirm('Replace this unsaved draft with the saved account notes?')) return;
  ref.busy = true;
  const original = ref.notes;
  setNoteStatus(ref,'Loading saved notes…');
  try {
    const data = validSavedNote(await api('/notes/'+ref.lessonId));
    if (S.token !== token || S.activeAssessmentRef !== ref || ref.notes !== original) {
      setNoteStatus(ref,'Your draft changed while loading. Load again to replace it.'); return;
    }
    applySavedNote(ref,data);
    setNoteStatus(ref,'Saved notes loaded.');
  } catch (e) { setNoteStatus(ref,e.message); }
  finally {ref.busy=false;}
}
async function saveAssessmentNotes(clear=false) {
  const ref = S.activeAssessmentRef, token = S.token;
  if (!ref?.canSave || ref.busy) return;
  if (clear && !confirm('Clear the saved lesson notes from your account?')) return;
  ref.busy = true;
  const original = ref.notes;
  const route = '/notes/'+ref.lessonId;
  setNoteStatus(ref,clear?'Clearing saved notes…':'Saving notes…');
  try {
    if (ref.revision === undefined) {
      const current = validSavedNote(await api(route));
      if (S.token !== token || S.activeAssessmentRef !== ref || ref.notes !== original) return;
      if (!clear && current.text && !confirm('Replace the notes already saved to this account?')) {
        setNoteStatus(ref,'Save cancelled. Your draft is unchanged.');return;
      }
      ref.revision = current.revision;
    }
    if (S.token !== token || S.activeAssessmentRef !== ref || ref.notes !== original) return;
    const saved = validSavedNote(await api(route,'PUT',{text:clear?'':original,revision:ref.revision}));
    if(S.token !== token)return;
    ref.revision = saved.revision;
    if (ref.notes === original) applySavedNote(ref,saved);
    else ref.dirty = true;
    setNoteStatus(ref,clear?(ref.dirty?'Saved notes cleared; your newer draft is unsaved.':'Saved notes cleared.'):ref.dirty?'Saved previous draft; newer edits are unsaved.':'Saved to your account.');
  } catch (e) { setNoteStatus(ref,e.message); }
  finally {ref.busy=false;}
}
function clearAssessmentNotes() { return saveAssessmentNotes(true); }
