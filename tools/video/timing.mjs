// Where each segment and its narration sit. Shared by record.mjs and assemble.mjs.
export const LEAD = 0.5; // quiet before the narration starts
export const TAIL = 0.9; // and after it ends
export const length = (spokenSeconds) => LEAD + spokenSeconds + TAIL;
