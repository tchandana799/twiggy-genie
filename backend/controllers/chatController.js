
const { generateResponse } = require("../services/aiService");

async function handleChat(req, res) {
  try {
    const { message } = req.body;

    if (!message || !message.trim()) {
      return res.status(400).json({
        error: "Please enter a message."
      });
    }

    const reply = await generateResponse(message);

    res.json({
      success: true,
      reply
    });

  } catch (error) {
    console.error("Chat error:", error);

    res.status(500).json({
      success: false,
      error: "Something went wrong. Please try again."
    });
  }
}

module.exports = { handleChat };
