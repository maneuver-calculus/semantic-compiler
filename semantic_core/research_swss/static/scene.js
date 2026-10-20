/* Pure reading projections. They never generate replacement prose. */
export function accountLabel(model, provider) {
  if(model?.data?.fixture_kind==='captured_question_area') return 'Separate captured question · source-bound candidate wording';
  if (model?.data?.fixture_kind) return 'Authored grounded candidate account · saved fixture';
  if (model?.data?.generation_id && provider?.kind === 'scripted_test_double') return 'Scripted test double · attributed excerpt assembly';
  if (model?.data?.generation_id) return 'Saved generated candidate account · inspect provider artifact';
  return 'Saved candidate account · source-qualified';
}
export function describeRoute(model, scene) {
  return scene?.data?.route?.length > 1 ? 'Whole picture / ' + model.data.title : 'Connected research / whole picture';
}
export function memberRecords(model, records) {
  const ids = new Set(model?.data?.members || []);
  return records.filter(r => ids.has(r.id));
}
export function taskChoice(choice, mode) {
  return {mode, selected: ['fixture:witness:read', choice === 'shared' ? 'fixture:witness:connect' : 'fixture:witness:separate-connect'],
          answer: 'same', ...(mode === 'hypothetical' ? {withdraw: ['fixture:witness:read']} : {})};
}
export function exactPresentation(record) {
  return {text: typeof record.data.text === 'string' ? record.data.text : JSON.stringify(record.data, null, 2),
          status: record.data.status || record.data.fixture_kind || record.type,
          revision: record.revision};
}
