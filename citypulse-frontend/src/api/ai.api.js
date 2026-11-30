import { aiClient } from "./aiClient.js";

export const aiApi = {
  async chat(message) {
    const { data } = await aiClient.post("/ai/chat", { message });
    return data.answer;
  },
};
