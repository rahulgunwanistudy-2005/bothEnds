// Injected into the app before it loads, for the video only. Every facility seen in an API
// response gets a letter; its name shows as "Shipper A", "Receiver A" or "Facility A" and its
// EPA ID as "ID-A". Links keep their real targets, so the app works as usual underneath.
(() => {
  const letters = new Map();
  const swaps = new Map();
  const letterFor = (id) => {
    if (!letters.has(id)) {
      const i = letters.size;
      letters.set(id, String.fromCharCode(65 + (i % 26)) + (i >= 26 ? String(Math.floor(i / 26) + 1) : ""));
    }
    return letters.get(id);
  };
  const fields = [
    ["shipper_id", "shipper_name", "Shipper"],
    ["receiver_id", "receiver_name", "Receiver"],
    ["facility_id", "handler_name", "Facility"],
    ["handler_id", null, "Facility"],
  ];
  function learn(value) {
    if (Array.isArray(value)) return value.forEach(learn);
    if (!value || typeof value !== "object") return;
    for (const [idKey, nameKey, role] of fields) {
      const id = value[idKey];
      if (typeof id !== "string" || !id) continue;
      const letter = letterFor(id);
      swaps.set(id, `ID-${letter}`);
      const name = nameKey && value[nameKey];
      if (typeof name === "string" && name && !swaps.has(name)) swaps.set(name, `${role} ${letter}`);
    }
    if (typeof value.location_city === "string" && value.location_city) swaps.set(value.location_city, "City withheld");
    Object.values(value).forEach(learn);
  }
  let pattern = null;
  const rebuild = () => {
    const keys = [...swaps.keys()].filter((k) => k.length > 2).sort((a, b) => b.length - a.length);
    pattern = keys.length ? new RegExp(keys.map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|"), "g") : null;
  };
  const scrub = (text) => (pattern ? text.replace(pattern, (m) => swaps.get(m)) : text);
  function sweep(root) {
    if (!pattern || !root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const next = scrub(node.nodeValue);
      if (next !== node.nodeValue) node.nodeValue = next;
    }
    for (const field of document.querySelectorAll("textarea, input")) {
      const next = scrub(field.value);
      if (next !== field.value) field.value = next;
    }
  }
  const original = window.fetch;
  window.fetch = async (...args) => {
    const response = await original(...args);
    // Learn the names before the app sees the data, so no real name is ever painted.
    if ((response.headers.get("content-type") || "").includes("json")) {
      try { learn(await response.clone().json()); rebuild(); } catch {}
    }
    return response;
  };
  new MutationObserver(() => sweep(document.body)).observe(document, { subtree: true, childList: true, characterData: true });
  setInterval(() => sweep(document.body), 120);
})();
