/** Open the chat popup from anywhere (optionally pre-filling a question). */
export const OPEN_CHAT_EVENT = "vku:open-chat";

export function openChat(question?: string) {
  window.dispatchEvent(new CustomEvent(OPEN_CHAT_EVENT, { detail: { question } }));
}
