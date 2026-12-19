// Tiny DOM helpers. Text is always set as text, never as HTML.

export const $ = (selector) => document.querySelector(selector);

export function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) {
    if (value === false || value === null || value === undefined) continue;
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value === true ? '' : value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

// Replace the children only when they differ. Screens re-render every second, and swapping
// identical buttons would swallow a tap in progress and make screen readers repeat alarms.
export function patch(container, children) {
  const next = container.cloneNode(false);
  next.append(...children);
  if (next.innerHTML === container.innerHTML) return;
  container.replaceChildren(...next.childNodes);
}

export const SYMBOL = Object.freeze({ good: '✔', warn: '▲', bad: '✖', unknown: '?' });
